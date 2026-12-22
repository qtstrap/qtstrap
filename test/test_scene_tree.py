import tracemalloc
from pathlib import Path
from types import SimpleNamespace

from qtpy.QtCore import Qt, QPoint, QUrl
from qtpy.QtWidgets import QHBoxLayout, QMainWindow, QPushButton, QVBoxLayout, QWidget
from qtpy.QtWidgets import QLineEdit, QSpinBox
from qtstrap.extras.devtools.inspector import Inspector, _source_frame, layout_details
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


def test_construction_stack(qtbot):
    inspector = Inspector()
    qtbot.addWidget(inspector)
    view = inspector.construction
    already_tracing = tracemalloc.is_tracing()
    if not already_tracing:
        inspector.inspect(SimpleNamespace(obj=inspector.details))
        assert '-X tracemalloc=16' in view.toPlainText()
        tracemalloc.start(4)
    try:
        spin = QSpinBox()
        qtbot.addWidget(spin)
        inspector.inspect(SimpleNamespace(obj=spin))
        site, source = view.toPlainText().splitlines()[:2]
        assert site.startswith('test_scene_tree.py:') and source == 'spin = QSpinBox()'
        url = QUrl(view.document().firstBlock().begin().fragment().charFormat().anchorHref())
        assert url.scheme() == 'vscode' and url.host() == 'file'
        assert url.path() == QUrl.fromLocalFile(str(Path(__file__).resolve())).path() + ':' + site.split(':')[-1]
        inspector.inspect(SimpleNamespace(obj=spin.findChild(QLineEdit)))
        assert view.toPlainText().splitlines()[:3] == ['Parent: QSpinBox', site, source]
        inspector.inspect(None)
        assert not view.toPlainText()
    finally:
        if not already_tracing:
            tracemalloc.stop()


def test_frozen_frame_does_not_link_to_unrelated_local_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'main.py').write_text('wrong file')
    assert _source_frame(SimpleNamespace(filename='main.py', lineno=6)) == '<p>main.py:6</p>'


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
