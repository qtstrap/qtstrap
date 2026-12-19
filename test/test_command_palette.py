"""Tests for the command palette — option picker, frecency, command mode."""
import asyncio
import time

import pytest
from qtpy.QtCore import QEvent, QRegularExpression, Qt
from qtpy.QtGui import QRegularExpressionValidator
from qtpy.QtWidgets import QApplication

from qtstrap.extras._qasync import QEventLoop
from qtstrap.extras.command_palette import Command, CommandPalette, CommandRegistry, CommandModel


@pytest.fixture
def palette(qapp):
    widget = CommandPalette()
    yield widget
    widget.dismiss()


def test_palette_workflow(qapp, qtbot, palette):
    async def program_device():
        processor = await palette.pick(['18F24K42', '18F47K42'])
        programmer = await palette.pick({'PICkit4': {}, 'ICD-U80': {}})
        serial = await palette.input(placeholder='Serial', validator=QRegularExpressionValidator(QRegularExpression('[0-9]{4}')))
        return processor, programmer, serial

    async def drive():
        job = asyncio.create_task(program_device())
        await asyncio.sleep(0)
        qtbot.keyClicks(palette.line, '47')
        qtbot.keyClick(palette.line, Qt.Key_Return)
        await asyncio.sleep(0)
        qtbot.keyClick(palette.line, Qt.Key_Down)
        qtbot.keyClick(palette.line, Qt.Key_Return)
        await asyncio.sleep(0)
        assert palette.line.placeholderText() == 'Serial'
        qtbot.keyClicks(palette.line, '12')
        qtbot.keyClick(palette.line, Qt.Key_Return)
        assert palette.isVisible()
        qtbot.keyClicks(palette.line, '34')
        qtbot.keyClick(palette.line, Qt.Key_Enter)
        assert await job == ('18F47K42', 'PICkit4', '1234')
        assert not palette.isVisible()

    with QEventLoop(qapp) as loop:
        loop.run_until_complete(asyncio.wait_for(drive(), 3))


def test_palette_cancellation_and_reuse(qapp, qtbot, palette):
    async def drive():
        for cancel in ('escape', 'reject', 'deactivate', 'task'):
            job = asyncio.create_task(palette.input(mask='000;_'))
            await asyncio.sleep(0)
            assert palette.isVisible()
            if cancel == 'escape':
                qtbot.keyClick(palette.line, Qt.Key_Escape)
            elif cancel == 'reject':
                palette.reject()
            elif cancel == 'deactivate':
                QApplication.sendEvent(palette, QEvent(QEvent.WindowDeactivate))
            else:
                job.cancel()
            with pytest.raises(asyncio.CancelledError):
                await job
            assert not palette.isVisible()

        old = asyncio.create_task(palette.pick([]))
        await asyncio.sleep(0)
        qtbot.keyClick(palette.line, Qt.Key_Return)
        assert palette.isVisible()
        new = asyncio.create_task(palette.input())
        with pytest.raises(asyncio.CancelledError):
            await old
        assert palette.isVisible()
        qtbot.keyClick(palette.line, Qt.Key_Return)
        assert await new == ''

    with QEventLoop(qapp) as loop:
        loop.run_until_complete(asyncio.wait_for(drive(), 3))


def test_picker_does_not_execute_command_of_same_name(qtbot, palette, monkeypatch):
    from qtstrap.extras.command_palette.command_palette import registry

    picked, executed = [], []
    monkeypatch.setattr(registry, 'execute', executed.append)
    monkeypatch.setattr(registry, 'commands', ['Quit'])
    palette.open(cb=picked.append, choices=['Quit'])
    qtbot.waitUntil(palette.isVisible)
    view = palette.command_completer.list
    qtbot.mouseClick(view.viewport(), Qt.LeftButton, pos=view.visualRect(view.currentIndex()).center())
    assert picked == ['Quit']
    assert executed == []
    palette.palette()
    qtbot.waitUntil(palette.isVisible)
    qtbot.keyClick(palette.line, Qt.Key_Return)
    assert executed == ['Quit']


@pytest.fixture
def model():
    return CommandModel()


def test_command_registry_register_and_unregister(qtbot):
    """Commands should register on creation and unregister on destruction."""
    reg = CommandRegistry()
    cmd = Command('Test Action')
    reg.register_command(cmd)
    assert 'Test Action' in reg.registry
    assert cmd in reg.commands

    reg.unregister_command('Test Action')
    assert 'Test Action' not in reg.registry
    assert cmd not in reg.commands


def test_command_model_set_source_strings(qtbot, model):
    """CommandModel should accept plain strings as source (option picker mode)."""
    model.set_source(['banana', 'apple', 'cherry'])
    assert model.rowCount(None) == 3
    assert model.data(model.index(0, 0, None), Qt.EditRole) in ('banana', 'apple', 'cherry')


def test_command_model_fuzzy_filter(qtbot, model):
    """Prefix filtering should match case-insensitively."""
    model.set_source(['Banana', 'Apple', 'Cherry'])
    model.sort_commands('app')
    assert model.rowCount(None) == 3  # all items remain, matched first
    assert model.data(model.index(0, 0, None), Qt.EditRole) == 'Apple'


def test_command_model_frecency_sort(qtbot, model):
    """Items with higher frecency should sort first when no prefix."""
    from qtstrap.extras.command_palette.command_palette import Command

    cmd_a = Command('Action A')
    cmd_b = Command('Action B')

    # Give B more usage
    cmd_b.usage_count = 5
    cmd_b.last_used = time.time()

    cmd_a.usage_count = 1
    cmd_a.last_used = time.time() - 86400  # 1 day ago

    model.set_source([cmd_a, cmd_b])
    # B has higher frecency (5 uses, recent) so it should be first
    assert model.data(model.index(0, 0, None), Qt.EditRole) == 'Action B'


def test_command_persists_usage_count(qtbot, tmp_path, monkeypatch):
    """Use a real settings file even when pytest's QApplication has no organization."""
    from qtstrap import QSettings
    from qtstrap.extras.command_palette import command_palette

    def settings():
        return QSettings(str(tmp_path / 'palette.ini'), QSettings.IniFormat)

    monkeypatch.setattr(command_palette, 'QSettings', settings)
    settings().setValue('command_palette/Test Persist/count', 3)
    settings().setValue('command_palette/Test Persist/last_used', time.time())

    cmd = Command('Test Persist')
    assert cmd.usage_count == 3
    assert cmd.last_used > 0
    cmd.trigger()
    assert settings().value('command_palette/Test Persist/count') == 4