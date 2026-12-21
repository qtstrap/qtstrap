"""Tests for the command palette — option picker, frecency, command mode."""
import asyncio
import time

import pytest
from qtpy.QtCore import QEvent, QModelIndex, QRegularExpression, Qt
from qtpy.QtGui import QKeySequence, QRegularExpressionValidator
from qtpy.QtWidgets import QAction, QApplication, QLineEdit, QMenu, QWidget

from qtstrap import action, action_for, install_actions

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


def test_picker_does_not_execute_command_of_same_name(qtbot, palette, local_commands):
    picked, executed = [], []
    Command('Quit', triggered=lambda: executed.append('Quit'))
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
def local_commands(monkeypatch):
    from qtstrap.extras.command_palette import command_palette

    isolated = CommandRegistry()
    monkeypatch.setattr(command_palette, 'registry', isolated)
    return isolated


def test_scoped_shortcut_dispatch(qtbot, palette, local_commands):
    class Editor(QWidget):
        @action('Find', checkable=True, shortcut='Ctrl+F')
        def find(self, checked):
            calls.append(('editor', checked))

    calls = []
    window = QWidget()
    qtbot.addWidget(window)
    window.setWindowTitle('Workbench')
    window.addAction(palette.action)
    outer = QAction('Find', window, triggered=lambda: calls.append('window'))
    window.addAction(outer)
    editor = Editor(window)
    editor.setObjectName('Editor')
    install_actions(editor)
    child = QLineEdit(editor)
    local = action_for(editor.find)
    window.addAction(local)  # Same object reached twice, not a second command.
    sibling = QWidget(window)
    sibling.addAction(QAction('Other editor', sibling))
    for prop in ({'enabled': False}, {'visible': False}, {'separator': True}):
        editor.addAction(QAction('Not available', editor, **prop))
    submenu = QAction('Submenu', editor)
    submenu.setMenu(QMenu(editor))
    editor.addAction(submenu)
    global_find = Command('Find', triggered=lambda: calls.append('global'))
    global_find.usage_count = 1000
    global_find.last_used = time.time()

    for row in range(3):
        window.show()
        window.activateWindow()
        child.setFocus()
        qtbot.waitUntil(child.hasFocus)
        qtbot.keyClick(child, Qt.Key_P, Qt.ControlModifier | Qt.ShiftModifier)
        qtbot.waitUntil(palette.isVisible)
        qtbot.keyClicks(palette.line, 'find')
        view = palette.command_completer.list
        model = view.model()
        assert [model.index(i, 0, QModelIndex()).data() for i in range(model.rowCount(None))] == [
            'Editor: Find', 'Workbench: Find', 'Find',
        ]
        hint = view.currentIndex().data(Qt.UserRole)
        assert local.shortcut().toString(QKeySequence.NativeText) in hint
        assert ('✓' in hint) == bool(row)
        if row == 1:
            rect = view.visualRect(model.index(row, 0, QModelIndex()))
            qtbot.mouseClick(view.viewport(), Qt.LeftButton, pos=rect.center())
        else:
            for _ in range(row):
                qtbot.keyClick(palette.line, Qt.Key_Down)
            qtbot.keyClick(palette.line, Qt.Key_Return)
    assert calls == [('editor', True), 'window', 'global']
    assert global_find.usage_count == 1001


@pytest.mark.parametrize('change', ['destroy', 'disable', 'hide'])
def test_selection_does_not_fall_through(qtbot, palette, local_commands, change):
    calls = []
    first = Command('Find', triggered=lambda: calls.append('first'))
    second = Command('Find', triggered=lambda: calls.append('second'))
    first.usage_count = second.usage_count = 0
    palette.palette()
    qtbot.waitUntil(palette.isVisible)
    assert palette.command_completer.get_selection() is first
    if change == 'destroy':
        first.deleteLater()
        qtbot.waitUntil(lambda: local_commands.commands == [second])
        assert local_commands.registry['Find'] is second
    elif change == 'disable':
        first.setEnabled(False)
    else:
        first.setVisible(False)
    qtbot.keyClicks(palette.line, 'find')
    qtbot.keyClick(palette.line, Qt.Key_Return)
    assert calls == []
    local_commands.execute('Find')
    assert calls == ['second']


def test_destroy_newer_duplicate_keeps_first(qtbot, local_commands):
    first, second = Command('Same'), Command('Same')
    second.deleteLater()
    qtbot.waitUntil(lambda: local_commands.commands == [first])
    assert local_commands.registry['Same'] is first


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