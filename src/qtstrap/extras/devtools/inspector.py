from qtstrap import *
from inspect import getmodule
from qtpy.compat import isalive


def _size(size):
    return f'{size.width()} × {size.height()}'


def _policy(value):
    return getattr(value, 'name', str(value).split('.')[-1])


def _containing_layout(layout, widget):
    # QObject parentage skips nested layouts. Follow the layout items instead.
    for index in range(layout.count()):
        item = layout.itemAt(index)
        if item.widget() is widget:
            return layout
        if item.layout() is not None:
            found = _containing_layout(item.layout(), widget)
            if found is not None:
                return found


def layout_details(obj):
    rect = obj.geometry()
    yield 'Geometry', f'{_size(rect)} at {rect.x()}, {rect.y()}'
    margins = obj.contentsMargins()
    yield 'Margins', f'{margins.left()}, {margins.top()}, {margins.right()}, {margins.bottom()}'
    if isinstance(obj, QWidget):
        policy = obj.sizePolicy()
        yield 'Policy', f'{_policy(policy.horizontalPolicy())}, {_policy(policy.verticalPolicy())}'
        yield 'Size hint', _size(obj.sizeHint())
        parent = obj.parentWidget()
        if parent and parent.layout():
            layout = _containing_layout(parent.layout(), obj)
            if layout is not None:
                yield 'Placed by', type(layout).__name__
        if obj.layout():
            yield 'Layout', type(obj.layout()).__name__
        for action in obj.actions():
            keys = ', '.join(key.toString() for key in action.shortcuts())
            yield 'Action', f'{action.text()}  {keys}'.rstrip()
    elif isinstance(obj, QLayout):
        yield 'Spacing', str(obj.spacing())
        yield 'Items', str(obj.count())


class Inspector(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent=parent)

        self.obj_name = QLabel()
        self.obj_type = QLabel()
        self.base_type = QLabel()

        self.selected = None
        self.details = QTableWidget(0, 2)
        self.details.horizontalHeader().hide()
        self.details.horizontalHeader().setStretchLastSection(True)
        self.details.verticalHeader().hide()
        self.details.verticalHeader().setDefaultSectionSize(22)
        self.details.setColumnWidth(0, 125)
        self.details.itemChanged.connect(self._edit)
        self.refresh = QTimer(self, singleShot=True)
        self.refresh.timeout.connect(self._populate)

        with CVBoxLayout(self, margins=2) as layout:
            layout.add(QLabel('Inspector'))
            with layout.hbox(margins=0):
                layout.add(QLabel('Name:'))
                layout.add(self.obj_name)
            with layout.hbox(margins=0):
                layout.add(QLabel('Type:'))
                layout.add(self.obj_type)
            with layout.hbox(margins=0):
                layout.add(QLabel('Base Type:'))
                layout.add(self.base_type)
            layout.add(self.details, 1)

    def inspect(self, item):
        if self.selected is not None and isalive(self.selected):
            self.selected.removeEventFilter(self)
        self.selected = item.obj if item is not None else None
        self._populate()
        if item is None:
            self.obj_name.clear()
            self.obj_type.clear()
            self.base_type.clear()
            return
        self.selected.installEventFilter(self)
        for base in type(item.obj).__mro__:
            if 'QtWidgets' in getattr(getmodule(base), '__name__', ''):
                self.base_type.setText(base.__name__)
                break

        self.obj_name.setText(item.obj.objectName())
        self.obj_type.setText(type(item.obj).__name__)

    def eventFilter(self, obj, event):
        if event.type() in (QEvent.Move, QEvent.Resize, QEvent.LayoutRequest,
                            QEvent.ActionAdded, QEvent.ActionRemoved, QEvent.ActionChanged):
            self.refresh.start()
        return False

    def _populate(self):
        obj = self.selected
        with QSignalBlocker(self.details):
            self.details.setRowCount(0)
            if obj is None or not isalive(obj):
                return
            for name, value in layout_details(obj):
                self._row(name, value)
            if isinstance(obj, QWidget):
                for name in ('minimumWidth', 'minimumHeight', 'maximumWidth', 'maximumHeight'):
                    self._row(name, str(obj.property(name)), editable=True)

    def _row(self, name, value, editable=False):
        row = self.details.rowCount()
        self.details.insertRow(row)
        for col, text in enumerate((name, value)):
            cell = QTableWidgetItem(text)
            cell.setToolTip(text)
            if editable and col == 1:
                cell.setForeground(self.palette().link())
                cell.setToolTip('Double-click to change this constraint in pixels')
            else:
                cell.setFlags(cell.flags() & ~Qt.ItemIsEditable)
            self.details.setItem(row, col, cell)

    def _edit(self, cell):
        name = self.details.item(cell.row(), 0).text()
        try:
            value = int(cell.text())
        except ValueError:
            value = -1
        if 0 <= value <= 16777215:
            self.selected.setProperty(name, value)
        self.refresh.start()
