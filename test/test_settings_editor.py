from typing import Literal

import pytest
from pydantic import ConfigDict, Field, ValidationError, field_validator, model_validator
from qtpy.QtCore import QModelIndex, QSettings, Qt
from qtpy.QtWidgets import QCheckBox, QComboBox, QLineEdit, QSpinBox, QToolButton

from qtstrap.extras.command_palette import CommandPalette
from qtstrap.extras.settings_model import SettingsEditor, SettingsModel, settings_model


class Network(SettingsModel):
    model_config = ConfigDict(prefix='network')
    host: str = Field('localhost', description='Server hostname')
    port: int = Field(8080, gt=0, le=65535)
    auto_connect: bool = True
    protocol: Literal['TCP', 'UDP'] = 'TCP'

    @field_validator('host')
    @classmethod
    def normalize(cls, value):
        if ' ' in value:
            raise ValueError('Spaces not allowed')
        return value.lower()


class Appearance(SettingsModel):
    model_config = ConfigDict(prefix='appearance')
    density: Literal['Compact', 'Comfortable'] = 'Comfortable'
    scale: float = Field(1.0, gt=0, title='Zoom')


@pytest.fixture
def store(monkeypatch, tmp_path):
    ini = QSettings(str(tmp_path / 'test.ini'), QSettings.IniFormat)
    monkeypatch.setattr(settings_model, 'QSettings', lambda: ini)
    return ini


@pytest.fixture
def editor(qtbot, store):
    widget = SettingsEditor()
    qtbot.addWidget(widget)
    widget.add('Network', Network())
    widget.add('Appearance', Appearance())
    widget.show()
    return widget


def test_controls_and_persistence(editor, store, qtbot):
    network = editor.sections['Network']
    rows = network.rows
    host = rows['host'].control
    port = rows['port'].control
    auto = rows['auto_connect'].control
    protocol = rows['protocol'].control
    assert not store.allKeys()
    assert isinstance(host, QLineEdit)
    assert isinstance(port, QSpinBox) and (port.minimum(), port.maximum()) == (1, 65535)
    assert isinstance(auto, QCheckBox) and auto.isChecked()
    assert isinstance(protocol, QComboBox) and protocol.currentText() == 'TCP'
    host.setText('Bench')
    qtbot.keyClick(host, Qt.Key_Return)
    assert host.text() == network.model.host == store.value('network/host') == 'bench'
    host.setText('Bad Name')
    qtbot.keyClick(host, Qt.Key_Return)
    assert 'Spaces not allowed' in rows['host'].error.text()
    assert host.text() == network.model.host == store.value('network/host') == 'bench'
    port.setValue(12345)
    auto.click()
    protocol.setCurrentIndex(1)
    assert Network().model_dump() == dict(host='bench', port=12345, auto_connect=False, protocol='UDP')
    rows['port'].findChild(QToolButton).click()
    assert Network().port == port.value() == 8080
    scale = editor.sections['Appearance'].rows['scale'].control
    scale.setText('1.125')
    qtbot.keyClick(scale, Qt.Key_Return)
    assert Appearance().scale == 1.125
    network.model.host = 'Updated'
    editor.refresh()
    assert host.text() == 'updated'


def test_rejected_after_validator_does_not_leak(store):
    class Range(SettingsModel):
        model_config = ConfigDict(prefix='range')
        start: int = 1
        end: int = 8

        @model_validator(mode='after')
        def ordered(self):
            if self.start >= self.end:
                raise ValueError('Start must precede end')
            return self

    model = Range()
    model.start = 4
    with pytest.raises(ValidationError):
        model.start = 10
    assert model.start == Range().start == 4


def test_unbounded_int_is_not_truncated(editor, qtbot):
    class Counter(SettingsModel):
        model_config = ConfigDict(prefix='counter')
        count: int = 2**40

    field = editor.add('Large', Counter()).rows['count'].control
    assert field.text() == str(2**40)
    field.setText(str(2**41))
    qtbot.keyClick(field, Qt.Key_Return)
    assert Counter().count == 2**41


def test_filter_and_hidden_resets(editor):
    network = editor.sections['Network']
    appearance = editor.sections['Appearance']
    network.rows['port'].control.setValue(80)
    editor.search.setText('net SERVER')
    assert appearance.isHidden() and not network.isHidden()
    assert [name for name, row in network.rows.items() if not row.isHidden()] == ['host']
    network.reset()
    assert network.model.port == 8080
    editor.search.setText('zoom')
    assert network.isHidden() and not appearance.isHidden()
    editor.search.clear()
    assert not network.isHidden()


def test_three_reset_scopes_from_real_shortcut(editor, qtbot):
    palette = CommandPalette()
    editor.addAction(palette.action)
    network = editor.sections['Network']
    port = network.rows['port'].control
    port.setValue(1234)
    network.rows['auto_connect'].control.setChecked(False)
    appearance = editor.sections['Appearance']
    appearance.rows['density'].control.setCurrentIndex(0)

    for index in range(3):
        editor.activateWindow()
        port.setFocus()
        qtbot.waitUntil(port.hasFocus)
        qtbot.keyClick(port, Qt.Key_P, Qt.ControlModifier | Qt.ShiftModifier)
        qtbot.waitUntil(palette.isVisible)
        qtbot.keyClicks(palette.line, 'reset')
        model = palette.command_completer.command_model
        assert [model.index(i, 0, QModelIndex()).data() for i in range(3)] == [
            'Port: Reset to Default (8080)',
            'Network: Reset Section to Defaults',
            'Settings: Reset All Settings',
        ]
        for _ in range(index):
            qtbot.keyClick(palette.line, Qt.Key_Down)
        qtbot.keyClick(palette.line, Qt.Key_Return)
        assert Network().port == port.value() == 8080
        assert Network().auto_connect == (index >= 1)
        assert Appearance().density == ('Comfortable' if index == 2 else 'Compact')
