import pytest
from qtpy.QtCore import QCoreApplication, QEvent, Qt
from qtpy.QtWidgets import QAction, QApplication, QLineEdit, QMainWindow, QToolButton, QWidget

from qtstrap import action, action_for, action_menu, install_actions
from qtstrap.chassis import Page, SplitCanvas


def test_install_on_plain_widget(qtbot):
    class Base(QWidget):
        @action
        def inherited(self):
            return 42

        @action
        def overridden(self):
            pass

    class Editor(Base):
        def overridden(self):
            pass

        @action('Save As...', shortcut='Ctrl+Shift+S')
        def save_as(self):
            self.saved = True

    editor = Editor()
    qtbot.addWidget(editor)
    install_actions(editor)
    install_actions(editor)
    assert editor.inherited() == 42
    assert [a.text() for a in editor.actions()] == ['Inherited', 'Save As...']
    item = action_for(editor.save_as)
    assert item.parent() is editor
    assert item.shortcut().toString() == 'Ctrl+Shift+S'
    item.trigger()
    assert editor.saved
    with pytest.raises(LookupError):
        action_for(editor.overridden)


def test_menu_mirrors_native_actions(qtbot):
    widget = QWidget()
    qtbot.addWidget(widget)
    last = QAction('Last', widget)
    widget.addAction(last)
    menu = action_menu(widget)
    assert menu is action_menu(widget) and menu.parent() is widget
    first = QAction('First', widget)
    widget.insertAction(last, first)
    assert menu.actions() == [first, last]
    first.setEnabled(False)
    assert not menu.actions()[0].isEnabled()
    widget.removeAction(first)
    assert menu.actions() == [last]
    widget.addAction(first)
    assert menu.actions() == [last, first]
    first.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    assert menu.actions() == widget.actions() == [last]


@pytest.fixture
def editor_type():
    class Editor(Page):
        page_type = 'test_action_editor'

        def __init__(self):
            super().__init__()
            self.field = QLineEdit(self)
            self.calls = []

        @action(shortcut='Ctrl+I', checkable=True)
        def inspect_selection(self, checked):
            self.calls.append(checked)

    yield Editor
    del Page._registry[Editor.page_type]


def test_live_menu_between_pages(qtbot, editor_type, monkeypatch):
    window = QMainWindow()
    qtbot.addWidget(window)
    canvas = SplitCanvas()
    monkeypatch.setattr(canvas, 'save', lambda: None)
    window.setCentralWidget(canvas)
    slot = window.menuBar().addAction('Page')
    canvas.activePageChanged.connect(lambda p: slot.setMenu(action_menu(p) if p is not None else None))
    a, b = editor_type(), editor_type()
    canvas.add(a)
    first = slot.menu()
    button = QToolButton(a)
    button.setDefaultAction(action_for(a.inspect_selection))
    canvas.add(b)
    second = slot.menu()
    assert first is not second and second.actions()[0] is not first.actions()[0]
    window.resize(800, 400)
    window.show()
    window.activateWindow()
    QApplication.processEvents()
    bar = canvas.root.tabBar()
    qtbot.mouseClick(bar, Qt.LeftButton, pos=bar.tabRect(0).center())
    assert slot.menu() is first and button.defaultAction() is first.actions()[0]
    qtbot.keyClick(QApplication.focusWidget(), Qt.Key_I, Qt.ControlModifier)
    assert a.calls == [True] and button.isChecked() and not b.calls
    changed = []
    canvas.activePageChanged.connect(changed.append)
    right = canvas.move_page(a, canvas.root, 'right')
    assert not changed and slot.menu() is first
    b.field.setFocus()
    assert slot.menu() is second
    qtbot.keyClick(b.field, Qt.Key_I, Qt.ControlModifier)
    assert a.calls == b.calls == [True]
    a.field.setFocus()
    assert slot.menu() is first and first.actions()[0].isChecked()
    slot.menu().actions()[0].trigger()
    assert a.calls == [True, False] and not button.isChecked()
    destroyed = []
    first.destroyed.connect(lambda: destroyed.append('menu'))
    button.defaultAction().destroyed.connect(lambda: destroyed.append('action'))
    right.close_tab(0)
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    assert sorted(destroyed) == ['action', 'menu']
    assert slot.menu() is second and canvas.active_page is b
    canvas.root.close_tab(0)
    assert slot.menu() is None and canvas.active_page is None
