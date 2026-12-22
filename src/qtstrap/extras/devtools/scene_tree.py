import qtawesome as qta
from qtpy.compat import isalive

from qtstrap import *

from .inspector import Inspector

try:
    from qtstrap.extras.command_palette import Command, CommandPalette

    command_palette_available = True
except:
    command_palette_available = False


class SceneTreeWidgetItem(QTreeWidgetItem):
    def __init__(self, parent, node: 'TreeNode'):
        super().__init__(parent)

        self.node = node
        self.obj = node.obj

        obj = node.obj

        if name := obj.objectName():
            self.setText(0, name)
        else:
            self.setForeground(0, App().palette().brush(QPalette.PlaceholderText))
            self.setText(0, f'<{type(obj).__name__}>')

        self.update_visibility_icon()

    def update_visibility_icon(self):
        if isinstance(self.obj, QWidget):
            if self.obj.isVisible():
                self.setIcon(1, qta.icon('fa5.eye'))
            else:
                self.setIcon(1, qta.icon('fa5.eye-slash'))

    def toggle_visibility(self):
        if isinstance(self.obj, QWidget):
            if self.obj.isVisible():
                self.obj.hide()
            else:
                self.obj.show()

            self.update_visibility_icon()


class TreeNode(QObject):
    def __init__(self, obj: QObject = None, parent: QObject = None, item_parent: QObject = None):
        super().__init__(parent)
        self.obj = obj
        self.tree = item_parent if isinstance(item_parent, SceneTree) else parent.tree
        self.inverse = self.tree.inverse
        self._children: list[TreeNode] = []
        self.item = SceneTreeWidgetItem(item_parent, self)

        self.inverse[obj] = self

        self.obj.installEventFilter(self)

    def eventFilter(self, watched: QObject, event) -> bool:
        if not isalive(self.tree) or not isalive(self.obj) or self.inverse.get(self.obj) is not self:
            return False

        if isinstance(event, (QShowEvent, QHideEvent)) and not QApplication.closingDown():
            self.item.update_visibility_icon()

        # ChildAdded can arrive before the child's constructor has finished.
        if event.type() in (QEvent.ChildAdded, QEvent.ChildRemoved):
            self.tree.pending.add(self)
            self.tree.refresh_timer.start()

        return False

    def detach(self):
        if self.inverse.get(self.obj) is not self:
            return
        self.inverse.pop(self.obj)
        self.tree.pending.discard(self)
        if isalive(self.obj):
            self.obj.removeEventFilter(self)
        for node in self._children[:]:
            node.detach()
        if isinstance(self.parent(), TreeNode):
            self.parent()._children.remove(self)
        if isalive(self.tree):
            if self.tree.currentItem() is self.item:
                self.tree.setCurrentItem(None)
            (self.item.parent() or self.tree.invisibleRootItem()).removeChild(self.item)
        self.deleteLater()

    def scan(self):
        for child_obj in self.obj.children():
            if isinstance(child_obj, (SceneTreeDockWidget, SceneTreeWidget, _Highlight)):
                continue
            if child_obj not in self.inverse and isinstance(child_obj, (QWidget, QLayout)):
                node = TreeNode(obj=child_obj, parent=self, item_parent=self.item)
                self._children.append(node)
                node.scan()


class SceneTree(QTreeWidget):
    inspection_requested = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent=parent)

        self.inverse = {}
        self.pending = set()
        self.refresh_timer = QTimer(self, singleShot=True)
        self.refresh_timer.timeout.connect(self.refresh_children)
        self.setIndentation(10)
        self.setColumnCount(2)
        self.header().hide()
        self.header().setMinimumSectionSize(1)
        self.header().setStretchLastSection(False)
        self.header().setSectionResizeMode(0, QHeaderView.Stretch)

        for i in range(1, 2):
            self.setColumnWidth(i, 30)

        self.itemClicked.connect(self.click)
        self.currentItemChanged.connect(self.selection_changed)

    def click(self, item: SceneTreeWidgetItem, column: int):
        if column == 1:
            item.toggle_visibility()

    def selection_changed(self, current, previous):
        self.inspection_requested.emit(current)

    def refresh_children(self):
        # Remove before adding: a tab may move between parents in one event turn.
        pending, self.pending = self.pending, set()
        for node in pending:
            for child in node._children[:]:
                if not isalive(child.obj) or child.obj.parent() is not node.obj:
                    child.detach()
        for node in pending:
            if node.inverse.get(node.obj) is node and isalive(node.obj):
                node.scan()

    def inspect_widget(self, obj):
        self.refresh_children()
        node = self.inverse.get(obj)
        if node is None:
            return False
        item = node.item
        parent = item.parent()
        while parent:
            parent.setExpanded(True)
            parent = parent.parent()
        self.setCurrentItem(item)
        self.scrollToItem(item, QAbstractItemView.PositionAtCenter)
        return True

    def contextMenuEvent(self, event: QContextMenuEvent):
        pos = event.globalPos()
        item: SceneTreeWidgetItem = self.itemAt(self.viewport().mapFromGlobal(pos))
        if item is None:
            return
        menu = QMenu()

        if isinstance(item.obj, QWidget):
            if item.obj.isVisible():
                menu.addAction('Hide').triggered.connect(item.toggle_visibility)
            else:
                menu.addAction('Show').triggered.connect(item.toggle_visibility)

        menu.addAction('Open REPL').setEnabled(False)
        menu.addAction('Edit Style').setEnabled(False)

        menu.exec_(pos)

    def scan(self, obj):
        if self.inverse:
            self.root_node.detach()
        self.clear()
        self.root_node = TreeNode(obj=obj, parent=self, item_parent=self)
        self.root_node.scan()
        self.root_node.item.setExpanded(True)


class _Highlight(QWidget):
    """A child of the inspected window, never a mouse target."""
    def __init__(self, root):
        super().__init__(root)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.hide()

    def outline(self, widget):
        if widget is None:
            self.hide()
            return
        origin = self.parentWidget().mapFromGlobal(widget.mapToGlobal(QPoint()))
        self.setGeometry(QRect(origin, widget.size()))
        self.content = widget.contentsRect()
        if widget.layout() is not None:
            self.content = widget.layout().contentsRect()
        self.raise_()
        self.show()
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(243, 171, 66, 90))
        painter.fillRect(self.content, QColor(25, 149, 245, 115))
        painter.setPen(QColor('#49bfff'))
        painter.drawRect(self.rect().adjusted(0, 0, -1, -1))
        painter.end()


class _Picker(QToolButton):
    def __init__(self, tree):
        super().__init__()
        self.tree = tree
        self.setText('Drag to inspect')
        self.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.setCursor(Qt.CrossCursor)
        self.setIcon(qta.icon('ph.crosshair', color=self.palette().buttonText().color()))
        self.setFocusPolicy(Qt.StrongFocus)
        self.overlay = None

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.tree.inverse:
            self.setFocus()
            self.setDown(True)
            self.overlay = _Highlight(self.tree.root_node.obj)

    def target(self, event):
        pos = event.globalPosition().toPoint() if hasattr(event, 'globalPosition') else event.globalPos()
        widget = QApplication.widgetAt(pos)
        if widget in self.tree.inverse and widget.window() is self.tree.root_node.obj.window():
            return widget

    def mouseMoveEvent(self, event):
        if self.overlay is not None:
            self.overlay.outline(self.target(event))

    def mouseReleaseEvent(self, event):
        if self.overlay is not None and event.button() == Qt.LeftButton:
            target = self.target(event)
            self.cancel()
            if target is not None:
                self.tree.inspect_widget(target)

    def cancel(self):
        if self.overlay is not None:
            self.overlay.hide()
            self.overlay.deleteLater()
            self.overlay = None
            self.setDown(False)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.cancel()
        else:
            super().keyPressEvent(event)

    def hideEvent(self, event):
        self.cancel()
        super().hideEvent(event)


class SceneTreeWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent=parent)

        self.tree = SceneTree()
        self.inspector = Inspector()

        self.tree.inspection_requested.connect(self.inspector.inspect)

        self.picker = _Picker(self.tree)
        self.tree.setMinimumWidth(310)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.addWidget(self.picker)
        splitter = QSplitter(Qt.Vertical)
        splitter.addWidget(self.tree)
        splitter.addWidget(self.inspector)
        layout.addWidget(splitter)


class SceneTreeDockWidget(BaseDockWidget):
    _title = 'Scene Tree'
    _starting_area = Qt.LeftDockWidgetArea
    _shortcut = 'Ctrl+L'

    def __init__(self, parent=None):
        super().__init__(parent=parent)

        self.scene_tree = SceneTreeWidget(self)
        self.setWidget(self.scene_tree)

        if command_palette_available:
            self.commands = [
                Command('Scene Tree: Show scene tree', triggered=self.show),
                Command('Scene Tree: Hide scene tree', triggered=self.hide),
            ]

    def showEvent(self, event):
        super().showEvent(event)
        if hasattr(self, 'scene_tree') and not self.scene_tree.tree.inverse:
            self.scene_tree.tree.scan(self.parentWidget())

    def hideEvent(self, event):
        if hasattr(self, 'scene_tree') and self.scene_tree.tree.inverse:
            self.scene_tree.tree.root_node.detach()
        super().hideEvent(event)
