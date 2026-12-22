import linecache
import tracemalloc
from html import escape
from inspect import getmodule
from pathlib import Path

from qtpy import PYSIDE_VERSION
from qtpy.compat import isalive
from qtstrap import *

if PYSIDE_VERSION:
    from qtpy.shiboken import createdByPython as _created_by_python
else:
    from qtpy.sip import ispycreated as _created_by_python


def construction_trace(obj):
    # Native children get a Python wrapper on first access. Its stack would
    # point into the inspector rather than the code that built the widget.
    while obj is not None and not _created_by_python(obj):
        obj = obj.parent()
    return obj, tracemalloc.get_object_traceback(obj) if obj is not None else None


def _source_frame(frame):
    path = Path(frame.filename)
    # Frozen apps can report paths relative to a build tree, not the cwd.
    if not path.is_absolute() or not path.is_file():
        return f'<p>{escape(frame.filename)}:{frame.lineno}</p>'
    label = escape(f'{path.name}:{frame.lineno}')
    url = QUrl('vscode://file')
    url.setPath(f'{QUrl.fromLocalFile(str(path)).path()}:{frame.lineno}')
    line = linecache.getline(frame.filename, frame.lineno).strip()
    return (f'<p><a href="{escape(url.toString(QUrl.FullyEncoded))}" title="{escape(str(path))}">{label}</a>'
            f'<br><code>{escape(line)}</code></p>')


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
            self.construction = QTextBrowser(openExternalLinks=True)
            tabs = QTabWidget()
            tabs.addTab(self.details, 'Details')
            tabs.addTab(self.construction, 'Construction')
            layout.add(tabs, 1)

    def _show_construction(self):
        if self.selected is None:
            self.construction.clear()
        elif not tracemalloc.is_tracing():
            self.construction.setPlainText(
                'Launch with python -X tracemalloc=16 or call tracemalloc.start(16) before building the UI.'
            )
        else:
            owner, trace = construction_trace(self.selected)
            if not trace:
                self.construction.setPlainText('No Python construction stack was recorded for this object.')
                return
            heading = '' if owner is self.selected else f'<b>Parent: {escape(type(owner).__name__)}</b>'
            self.construction.setHtml(heading + ''.join(_source_frame(frame) for frame in reversed(trace)))

    def inspect(self, item):
        if self.selected is not None and isalive(self.selected):
            self.selected.removeEventFilter(self)
        self.selected = item.obj if item is not None else None
        self._show_construction()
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
