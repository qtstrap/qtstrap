"""A tree of ordinary splitters and tab panels. Only the canvas handles drags."""
import json

from qtstrap import (
    QApplication, QEvent, QPoint, QRect, QRubberBand, QSettings, QSplitter,
    Qt, QVBoxLayout, QWidget, Signal,
)
from .tab_panel import TabPanel


class _Group(TabPanel):
    def __init__(self, canvas):
        super().__init__()
        self.canvas = canvas
        # One gesture handles both reordering and crossing a group boundary.
        self.setMovable(False)
        self.tabBar().installEventFilter(canvas)
        self.currentChanged.connect(canvas._sync_page)

    def mousePressEvent(self, event):
        # Clicking empty page space need not move keyboard focus by itself.
        if self.currentWidget() is not None:
            self.currentWidget().setFocus()
        super().mousePressEvent(event)

    def save(self):
        # TabPanel calls this after a context-menu edit or close.
        self.canvas._prune(self)
        self.canvas.save()


class SplitCanvas(QWidget):
    """Drag tabs onto a tab strip to insert, the middle to join, or an edge to split.

    add(page) and create_page(type, name) use the active panel. For explicit
    placement use move_page(page, target_panel, 'right') or the native panel
    API. save()/load() persist registered Pages using the TabPanel settings key.
    """

    activePageChanged = Signal(object)  # QWidget or None when the last page closes

    def __init__(self, parent=None, name='tabs'):
        super().__init__(parent)
        self._last_page = None
        self._moving = False
        self._key = f'{name}/state'
        self._pressed = None  # QSS can send tab bar events during layout insertion.
        self._active = _Group(self)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._active)
        self._preview = QRubberBand(QRubberBand.Rectangle, self)
        self._preview.setAttribute(Qt.WA_TransparentForMouseEvents)
        QApplication.instance().focusChanged.connect(self._focus_changed)

    @property
    def root(self):
        return self.layout().itemAt(0).widget()

    @property
    def panels(self):
        def leaves(node):
            if isinstance(node, TabPanel):
                yield node
            else:
                for i in range(node.count()):
                    yield from leaves(node.widget(i))
        return list(leaves(self.root))

    @property
    def active_panel(self):
        return self._active

    @property
    def active_page(self):
        return self._active.currentWidget()

    def _sync_page(self):
        if self._moving:
            return
        page = self.active_page
        if page is not self._last_page:
            self._last_page = page
            self.activePageChanged.emit(page)

    def _activate(self, panel):
        self._active = panel
        self._sync_page()

    def _focus_changed(self, old, new):
        if new is not None and self.isAncestorOf(new):
            for panel in self.panels:
                if panel is new or panel.isAncestorOf(new):
                    self._activate(panel)
                    break

    def count(self):
        return sum(panel.count() for panel in self.panels)

    def add(self, page):
        self._active.add(page)

    def create_page(self, page_type, page_name=None):
        return self._active.create_page(page_type, page_name)

    def _replace(self, old, new):
        parent = old.parentWidget()
        if parent is self:
            self.layout().replaceWidget(old, new)
            old.hide()
        else:
            # PySide can destroy the nested splitter after replaceWidget()
            # when its last Python reference goes away. insertWidget adopts it.
            sizes, index = parent.sizes(), parent.indexOf(old)
            old.setParent(None)
            parent.insertWidget(index, new)
            new.show()
            parent.setSizes(sizes)
            return
        new.show()

    def _split(self, panel, edge):
        orientation = Qt.Horizontal if edge in ('left', 'right') else Qt.Vertical
        split = QSplitter(orientation)
        split.setChildrenCollapsible(False)
        self._replace(panel, split)
        other = _Group(self)
        split.addWidget(panel)
        split.insertWidget(0 if edge in ('left', 'top') else 1, other)
        panel.show()
        other.show()
        split.setSizes([10000, 10000])
        return other

    def _prune(self, panel):
        if panel.count() or panel is self.root:
            return
        split = panel.parentWidget()
        sibling = split.widget(1 - split.indexOf(panel))
        sibling.setParent(None)
        self._replace(split, sibling)
        split.deleteLater()
        if self._active is panel:
            self._activate(self.panels[0])

    def move_page(self, page, target, edge='center', index=None):
        """Move a live widget. index is an insertion gap in the original strip."""
        panels = self.panels
        source = next((p for p in panels if p.indexOf(page) >= 0), None)
        if source is None or target not in panels:
            raise ValueError('Page and target must belong to this canvas')
        if edge not in ('center', 'left', 'right', 'top', 'bottom'):
            raise ValueError(f'Unknown drop edge: {edge}')
        # Removing the active tab temporarily selects its neighbour. Consumers
        # should see the result of the move, not that intermediate selection.
        self._moving = True
        try:
            return self._transfer(source, page, target, edge, index)
        finally:
            self._moving = False
            self._sync_page()

    def _transfer(self, source, page, target, edge, index):
        if edge != 'center':
            if source is target and source.count() == 1:
                return source
            target = self._split(target, edge)
        old = source.indexOf(page)
        gap = target.count() if index is None else max(0, min(index, target.count()))
        if source is target:
            source.tabBar().moveTab(old, gap - int(old < gap))
        else:
            bar = source.tabBar()
            text, icon = bar.tabText(old), bar.tabIcon(old)
            tip, data = bar.tabToolTip(old), bar.tabData(old)
            enabled = source.isTabEnabled(old)
            source.removeTab(old)  # Not close_tab: no removal hook or deletion.
            i = target.insertTab(gap, page, icon, text)
            target.setTabToolTip(i, tip)
            target.tabBar().setTabData(i, data)
            target.setTabEnabled(i, enabled)
            self._prune(source)
        self._active = target
        target.setCurrentWidget(page)
        page.setFocus()
        return target

    def _drop_at(self, point):
        for panel in self.panels:
            rect = QRect(panel.mapTo(self, QPoint()), panel.size())
            if not rect.contains(point):
                continue
            bar = panel.tabBar()
            origin = bar.mapTo(self, QPoint())
            if point.y() < origin.y() + bar.height():
                x = point.x() - origin.x()
                index = next((i for i in range(bar.count()) if x < bar.tabRect(i).center().x()), bar.count())
                marker = bar.tabRect(index).left() if index < bar.count() else bar.tabRect(index - 1).right()
                return panel, 'center', index, QRect(origin.x() + marker - 2, origin.y(), 4, bar.height())
            rect.setTop(origin.y() + bar.height())
            x = (point.x() - rect.left()) / rect.width()
            y = (point.y() - rect.top()) / rect.height()
            distance, edge = min((x, 'left'), (1 - x, 'right'), (y, 'top'), (1 - y, 'bottom'))
            if distance >= 0.25:
                edge = 'center'
            elif edge == 'left':
                rect.setRight(rect.center().x())
            elif edge == 'right':
                rect.setLeft(rect.center().x())
            elif edge == 'top':
                rect.setBottom(rect.center().y())
            else:
                rect.setTop(rect.center().y())
            return panel, edge, None, rect

    def eventFilter(self, bar, event):
        # Qt keeps delivering the gesture to the pressed tab bar, even over
        # child widgets that have their own drag/drop handlers.
        kind = event.type()
        if kind == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
            panel = bar.parentWidget()
            self._activate(panel)
            index = bar.tabAt(event.pos())
            if index >= 0 and panel.isTabEnabled(index):
                self._pressed = (panel.widget(index), bar.mapTo(self, event.pos()))
        elif self._pressed is not None:
            if kind in (QEvent.WindowDeactivate, QEvent.Hide, QEvent.UngrabMouse) or (
                kind == QEvent.KeyPress and event.key() == Qt.Key_Escape
            ):
                self._cancel()
            elif kind == QEvent.MouseMove and event.buttons() & Qt.LeftButton:
                page, start = self._pressed
                point = bar.mapTo(self, event.pos())
                if (point - start).manhattanLength() >= QApplication.startDragDistance():
                    bar.setFocus()
                    drop = self._drop_at(point)
                    if drop and not (drop[1] != 'center' and drop[0].count() == 1 and drop[0].widget(0) is page):
                        self._preview.setGeometry(drop[3])
                        self._preview.show()
                        self._preview.raise_()
                        return True
                self._preview.hide()
            elif kind == QEvent.MouseButtonRelease and event.button() == Qt.LeftButton:
                page, _ = self._pressed
                drop = self._drop_at(bar.mapTo(self, event.pos())) if self._preview.isVisible() else None
                self._cancel()
                if drop:
                    self.move_page(page, *drop[:3])
                    self.save()
                elif self.active_page is page and bar.rect().contains(event.pos()):
                    page.setFocus(Qt.MouseFocusReason)
        return False

    def _cancel(self):
        self._pressed = None
        self._preview.hide()

    def save(self):
        def snapshot(node):
            if isinstance(node, TabPanel):
                return dict(node._snapshot(), active=node is self._active)
            return {
                'split': 'horizontal' if node.orientation() == Qt.Horizontal else 'vertical',
                'sizes': node.sizes(),
                'children': [snapshot(node.widget(i)) for i in range(2)],
            }
        QSettings().setValue(self._key, json.dumps(snapshot(self.root)))

    def load(self):
        """Restore into an empty canvas. Missing page types leave no empty splits."""
        if self.count():
            raise ValueError('Load into an empty canvas')
        raw = QSettings().value(self._key)
        if not raw:
            return

        active = None

        def restore(node):
            nonlocal active
            if 'tabs' in node:
                panel = _Group(self)
                panel._restore(node)
                if not panel.count():
                    panel.deleteLater()
                    return None
                if node.get('active'):
                    active = panel
                return panel
            left, right = map(restore, node['children'])
            if left is None or right is None:
                return left or right
            split = QSplitter(Qt.Horizontal if node['split'] == 'horizontal' else Qt.Vertical)
            split.setChildrenCollapsible(False)
            split.addWidget(left)
            split.addWidget(right)
            split.setSizes(node['sizes'])
            return split

        try:
            root = restore(json.loads(raw))
        except (ValueError, TypeError, KeyError, AttributeError):
            self._active = self.root
            return
        if root is not None:
            old = self.root
            self._replace(old, root)
            old.deleteLater()
            self._activate(active if active is not None else self.panels[0])
            self._active.tabBar().setFocus()
