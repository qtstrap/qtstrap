from qtpy.QtCore import Qt, QPoint
from qtpy.QtWidgets import QHBoxLayout, QMainWindow, QPushButton, QVBoxLayout, QWidget
from qtstrap.extras.devtools.inspector import layout_details
from qtstrap.extras.devtools import SceneTreeDockWidget


def scene(qtbot):
    window = QMainWindow()
    qtbot.addWidget(window)
    button = QPushButton('Do not click')
    window.setCentralWidget(button)
    dock = SceneTreeDockWidget(window)
    window.setGeometry(20, 20, 600, 430)
    dock.show()
    window.show()
    qtbot.waitUntil(button.isVisible)
    return window, dock, button


def test_drag_inspects_without_clicking(qtbot):
    window, dock, button = scene(qtbot)
    picker = dock.scene_tree.picker
    inspector = dock.scene_tree.inspector
    clicks = []
    button.clicked.connect(lambda: clicks.append(True))
    pos = picker.mapFromGlobal(button.mapToGlobal(QPoint(12, 12)))
    qtbot.mousePress(picker, Qt.LeftButton)
    qtbot.mouseMove(picker, pos)
    qtbot.waitUntil(lambda: picker.overlay.isVisible())
    qtbot.mouseRelease(picker, Qt.LeftButton, pos=pos)
    assert not clicks and picker.overlay is None
    assert inspector.selected is button
    assert dock.scene_tree.tree.currentItem().obj is button
    cell = inspector.details.findItems('minimumWidth', Qt.MatchExactly)[0]
    inspector.details.item(cell.row(), 1).setText('125')
    assert button.minimumWidth() == 125
    assert dock.scene_tree.tree.inspect_widget(button.parentWidget())
    assert inspector.selected is window
    qtbot.mousePress(picker, Qt.LeftButton)
    qtbot.keyClick(picker, Qt.Key_Escape)
    qtbot.mouseRelease(picker, Qt.LeftButton, pos=pos)
    assert picker.overlay is None and inspector.selected is window


def test_inspector_reports_nested_layout(qtbot):
    parent = QWidget()
    qtbot.addWidget(parent)
    row = QHBoxLayout()
    QVBoxLayout(parent).addLayout(row)
    button = QPushButton()
    row.addWidget(button)
    assert dict(layout_details(button))['Placed by'] == 'QHBoxLayout'


def test_rescan_move_and_delete(qtbot):
    window, dock, button = scene(qtbot)
    tree = dock.scene_tree.tree
    tree.scan(window)
    assert tree.inspect_widget(button)
    assert dock not in tree.inverse
    parent = QWidget(button)
    child = QPushButton(button)
    qtbot.waitUntil(lambda: child in tree.inverse)
    child.setParent(parent)
    assert tree.inspect_widget(child)
    assert tree.currentItem().parent().obj is parent
    child.deleteLater()
    qtbot.waitUntil(lambda: child not in tree.inverse)
    assert dock.scene_tree.inspector.selected is None
    dock.hide()
    assert not tree.inverse
    dock.show()
    assert tree.inspect_widget(button)
