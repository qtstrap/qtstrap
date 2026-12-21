import pytest
from qtpy.QtCore import QPoint, Qt
from qtpy.QtWidgets import QLabel, QSplitter
from qtstrap import QApplication, QSettings
from qtstrap.chassis import Page, SplitCanvas, TabPanel, split_canvas, tab_panel


@pytest.fixture
def canvas(qtbot, tmp_path, monkeypatch):
    settings = QSettings(str(tmp_path / 'canvas.ini'), QSettings.IniFormat)
    monkeypatch.setattr(tab_panel, 'QSettings', lambda: settings)
    monkeypatch.setattr(split_canvas, 'QSettings', lambda: settings)

    class Probe(Page):
        page_type = 'split_probe'
        removed = False
        value = 0

        def page_removed(self, page):
            self.removed = True

        def serialize(self):
            return {'value': self.value}

        def deserialize(self, data):
            self.value = data['value']

    name = 'canvas-test'
    c = SplitCanvas(name=name)
    qtbot.addWidget(c)
    c.resize(900, 600)
    for label in 'ABC':
        c.create_page('split_probe', label)
    c.show()
    QApplication.processEvents()
    yield c, name
    del Page._registry['split_probe']


def drag(qtbot, panel, index, target, point, cancel=False):
    bar = panel.tabBar()
    start = bar.tabRect(index).center()
    end = bar.mapFromGlobal(target.mapToGlobal(point))
    qtbot.mousePress(bar, Qt.LeftButton, pos=start)
    qtbot.mouseMove(bar, pos=end)
    if cancel:
        qtbot.keyClick(bar, Qt.Key_Escape)
    qtbot.mouseRelease(bar, Qt.LeftButton, pos=end)
    QApplication.processEvents()


@pytest.mark.parametrize('edge', ['left', 'right', 'top', 'bottom'])
def test_drag_out_and_back(qtbot, canvas, edge):
    c, _ = canvas
    group = c.root
    a, b, page = group.pages
    page.value = 17
    group.setTabToolTip(2, 'live')
    point = {'left': QPoint(5, 300), 'right': QPoint(890, 300),
             'top': QPoint(450, group.tabBar().height() + 8), 'bottom': QPoint(450, 590)}[edge]
    drag(qtbot, group, 2, group, point)
    assert isinstance(c.root, QSplitter)
    assert c.root.orientation() == (Qt.Horizontal if edge in ('left', 'right') else Qt.Vertical)
    other = c.panels[0 if edge in ('top', 'left') else 1]
    assert other.pages == [page] and other.tabToolTip(0) == 'live'
    assert page.isVisible() and group.isVisible() and other.width() > 100 and other.height() > 100
    drag(qtbot, other, 0, group, group.rect().center())
    assert c.root is group and group.pages == [a, b, page]
    assert not page.removed and page.value == 17 and page.isVisible()


def test_insert_and_reorder(qtbot, canvas):
    c, _ = canvas
    group = c.root
    a, b, d = group.pages
    drag(qtbot, group, 0, group.tabBar(), group.tabBar().tabRect(2).center() + QPoint(8, 0))
    assert group.pages == [b, d, a]
    right = c.move_page(a, group, 'right')
    QApplication.processEvents()
    drag(qtbot, right, 0, group.tabBar(), group.tabBar().tabRect(1).center() - QPoint(8, 0))
    assert c.root is group and group.pages == [b, a, d]


def test_cancel_and_outside(qtbot, canvas):
    c, _ = canvas
    group = c.root
    pages = group.pages
    drag(qtbot, group, 0, c, QPoint(5, 300), cancel=True)
    drag(qtbot, group, 0, c, QPoint(-20, 300))
    assert c.root is group and group.pages == pages


def test_repeated_splits_keep_nested_groups_alive(canvas):
    c, _ = canvas
    a, b, d = c.root.pages
    fourth = c.create_page('split_probe', 'D')
    c.move_page(d, c.root, 'bottom')
    c.move_page(b, c.panels[-1], 'top')
    c.move_page(fourth, c.panels[-1], 'top')
    QApplication.processEvents()
    assert [group.pages for group in c.panels] == [[a], [b], [fourth], [d]]
    assert all(group.isVisible() for group in c.panels)


def test_nested_restore_and_prune(qtbot, canvas):
    c, name = canvas
    a, b, d = c.root.pages
    b.value = 42
    right = c.move_page(b, c.root, 'right')
    lower = c.move_page(d, right, 'bottom')
    c.root.setSizes([600, 300])
    c.create_page('split_probe', 'D')
    lower.setCurrentIndex(0)
    c.save()
    restored = SplitCanvas(name=name)
    qtbot.addWidget(restored)
    restored.resize(c.size())
    restored.load()
    restored.show()
    QApplication.processEvents()
    left, right, bottom = restored.panels
    assert restored.root.orientation() == Qt.Horizontal
    assert right.parentWidget().orientation() == Qt.Vertical
    assert left.width() == pytest.approx(2 * right.width(), abs=5)
    assert right.widget(0).value == 42
    assert bottom.currentWidget().get_name() == 'C'
    assert restored.active_panel is bottom
    right.close_tab(0)
    assert restored.panels == [left, bottom]
    left.close_tab(0)
    assert restored.root is bottom
    bottom.close_tab(0)
    bottom.close_tab(0)
    assert restored.count() == 0 and restored.active_panel is bottom
    restored.create_page('split_probe')
    assert restored.count() == 1


def test_single_panel_order_and_plain_widgets(qtbot, canvas):
    _, name = canvas
    tabs = TabPanel(name=name)
    qtbot.addWidget(tabs)
    for label in 'ABC':
        tabs.create_page('split_probe', label)
    tabs.tabBar().moveTab(1, 2)
    tabs.save()
    c = SplitCanvas(name=name)
    qtbot.addWidget(c)
    c.load()
    assert [p.get_name() for p in c.root.pages] == ['A', 'C', 'B']
    label = QLabel('custom')
    c.root.addTab(label, 'label')
    other = c.move_page(label, c.root, 'right')
    assert c.move_page(label, other, 'bottom') is other
    assert c.count() == 4
    other.close_tab(0)
    assert len(c.panels) == 1
