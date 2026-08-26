from typing import Literal, Sequence, TypeAlias, TypeVar

from qtstrap.utils.call_later import call_later

from qtpy.QtCore import (
    QMargins,
    QSettings,
    QTimer,
    Qt,
)
from qtpy.QtWidgets import (
    QApplication,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QLayout,
    QMainWindow,
    QScrollArea,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

alignments = {
    'left': Qt.AlignmentFlag.AlignLeft,
    'l': Qt.AlignmentFlag.AlignLeft,
    'right': Qt.AlignmentFlag.AlignRight,
    'r': Qt.AlignmentFlag.AlignRight,
    'top': Qt.AlignmentFlag.AlignTop,
    't': Qt.AlignmentFlag.AlignTop,
    'bottom': Qt.AlignmentFlag.AlignBottom,
    'bot': Qt.AlignmentFlag.AlignBottom,
    'b': Qt.AlignmentFlag.AlignBottom,
    'center': Qt.AlignmentFlag.AlignCenter,
    'c': Qt.AlignmentFlag.AlignCenter,
}

AlignmentType: TypeAlias = (
    Literal[
        Qt.AlignmentFlag.AlignLeft,
        Qt.AlignmentFlag.AlignRight,
        Qt.AlignmentFlag.AlignTop,
        Qt.AlignmentFlag.AlignBottom,
        Qt.AlignmentFlag.AlignCenter,
        'left',
        'l',
        'right',
        'r',
        'top',
        't',
        'bottom',
        'bot',
        'b',
        'center',
        'c',
    ]
    | None
)

orientations = {
    'horizontal': Qt.Orientation.Horizontal,
    'h': Qt.Orientation.Horizontal,
    'vertical': Qt.Orientation.Vertical,
    'v': Qt.Orientation.Vertical,
}

OrientationType: TypeAlias = (
    Literal[
        Qt.Orientation.Horizontal,
        Qt.Orientation.Horizontal,
        Qt.Orientation.Vertical,
        Qt.Orientation.Vertical,
        'horizontal',
        'h',
        'vertical',
        'v',
    ]
    | None
)

MarginsType: TypeAlias = QMargins | tuple | int | None

WidgetType = TypeVar('WidgetType', bound=QWidget | QLayout | Sequence[QWidget | QLayout])


class ContextLayoutBase:
    def add(self, item: WidgetType, *args, **kwargs) -> WidgetType:
        return item

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass


class ContextLayout(ContextLayoutBase):
    def __init__(
        self,
        parent: QMainWindow | QSplitter | QWidget | ContextLayoutBase | None = None,
        stretch: int | None = None,
        margins: QMargins | tuple | int | None = None,
        align: AlignmentType = None,
        **kwargs,
    ):
        self._stack: list[ContextLayoutBase] = []
        self.next_layout: ContextLayoutBase | None = None

        if isinstance(parent, QMainWindow):
            # a layout can't be added directly to a QMainWindow, because it requires a "centralWidget"
            # we can use a throwaway QWidget as a shim
            widget = QWidget(parent=parent)
            parent.setCentralWidget(widget)
            super().__init__(widget, **kwargs)
        elif isinstance(parent, QSplitter):
            # a layout can't be added directly to a QSplitter, only a widget
            # we can use a throwaway QWidget as a shim
            widget = QWidget(parent=parent)
            parent.addWidget(widget)
            super().__init__(widget, **kwargs)
        elif parent is None or isinstance(parent, QWidget):
            super().__init__(parent, **kwargs)
        else:
            super().__init__(**kwargs)
            if stretch:
                parent.addLayout(self, stretch)
            else:
                parent.addLayout(self)

        if margins is not None:
            if isinstance(margins, tuple):
                self.setContentsMargins(*margins)
            elif isinstance(margins, int):
                self.setContentsMargins(margins, margins, margins, margins)

        if align in alignments:
            self.setAlignment(alignments[align])

    def __getattr__(self, name: str):
        if name in ('_stack', 'next_layout'):
            raise AttributeError(name)
        return getattr(self._layout, name)

    @property
    def _layout(self):
        layout = self
        if len(self._stack) > 0:
            layout = self._stack[len(self._stack) - 1]
        return layout

    def __call__(self):
        return self._layout

    def __add__(
        self,
        item: WidgetType,
    ) -> WidgetType:
        self.add(item)
        return item

    def __iadd__(
        self,
        item: WidgetType,
    ):
        self.add(item)
        return self

    def add(
        self,
        item: WidgetType,
        *args,
        **kwargs,
    ) -> WidgetType:
        if isinstance(item, QWidget):
            self._layout.addWidget(item, *args, **kwargs)
        elif isinstance(item, QLayout):
            self._layout.addLayout(item, *args, **kwargs)
        elif isinstance(item, Sequence):
            for i in item:
                self._layout.add(i, *args, **kwargs)

        return item

    def vbox(self, *args, **kwargs):
        self.next_layout = CVBoxLayout(self._layout, *args, **kwargs)
        return self

    def hbox(self, *args, **kwargs):
        self.next_layout = CHBoxLayout(self._layout, *args, **kwargs)
        return self

    def grid(self, *args, **kwargs):
        self.next_layout = CGridLayout(self._layout, *args, **kwargs)
        return self

    def form(self, *args, **kwargs):
        self.next_layout = CFormLayout(self._layout, *args, **kwargs)
        return self

    def split(self, name: str | None = None, **kwargs):
        if name:
            self.next_layout = PersistentCSplitter(name, self._layout, **kwargs)
        else:
            self.next_layout = CSplitter(self._layout, **kwargs)
        return self

    def scroll(self, name: str | None = None, **kwargs):
        if name:
            self.next_layout = PersistentCScrollArea(name, self._layout, **kwargs)
        else:
            self.next_layout = CScrollArea(self._layout, **kwargs)
        return self

    def __enter__(self):
        if self.next_layout is not None:
            self.next_layout.__enter__()
            self._stack.append(self.next_layout)
            self.next_layout = None
        return self

    def __exit__(self, *_):
        if len(self._stack) > 0:
            item = self._stack.pop()
            item.__exit__()


# *************************************************************************** #


class CVBoxLayout(ContextLayout, QVBoxLayout): ...


class CHBoxLayout(ContextLayout, QHBoxLayout): ...


class CGridLayout(ContextLayout, QGridLayout):
    ...

    def addWidget(
        self,
        item: QWidget,
        row: int,
        column: int,
        row_span: int = 1,  # positional only
        column_span: int = 1,  # positional only
        *,
        rowSpan: int = 1,  # named only
        columnSpan: int = 1,  # named only
        **kwargs,
    ) -> None:
        """Change the function signature to allow using the spans as named params"""
        rspan = rowSpan if rowSpan != 1 else row_span
        cspan = columnSpan if columnSpan != 1 else column_span
        super().addWidget(item, row, column, rspan, cspan, **kwargs)

    def addLayout(
        self,
        item: QLayout,
        row: int,
        column: int,
        row_span: int = 1,  # positional only
        column_span: int = 1,  # positional only
        *,
        rowSpan: int = 1,  # named only
        columnSpan: int = 1,  # named only
        **kwargs,
    ) -> None:
        """Change the function signature to allow using the spans as named params"""
        rspan = rowSpan if rowSpan != 1 else row_span
        cspan = columnSpan if columnSpan != 1 else column_span
        super().addLayout(item, row, column, rspan, cspan, **kwargs)


class CFormLayout(ContextLayout, QFormLayout):
    def __add__(
        self,
        item: tuple[str, QWidget | QLayout],
    ) -> QWidget | QLayout:
        self.add(item)
        return item[1]

    def __iadd__(
        self,
        item: tuple[str, QWidget | QLayout],
    ):
        self.add(item)
        return self

    def add(
        self,
        a: str
        | QWidget
        | QLayout
        | tuple[str, QWidget | QLayout]
        | Sequence[tuple[str, QWidget | QLayout]]
        | dict[str, QWidget | QLayout],
        b: QWidget = None,
    ):
        if b is not None:
            self._layout.addRow(a, b)
            return b

        if isinstance(a, str):
            raise TypeError(
                'CFormLayout.add() requires a (label, field) pair, a dict of pairs, or addRow(label, field) — '
                f'got a bare string {a!r}'
            )

        if isinstance(a, Sequence):
            if isinstance(a[0], (str, QWidget, QLayout)):
                self._layout.addRow(*a)
                return a[1]
            if isinstance(a[0], Sequence):
                for item in a:
                    self._layout.addRow(*item)
                return a
        if isinstance(a, dict):
            for name, obj in a.items():
                self._layout.addRow(name, obj)

        return b


# --------------------------------------------------------------------------- #


class CSplitter(QSplitter, ContextLayoutBase):
    def __init__(
        self,
        parent: QWidget | QLayout | ContextLayoutBase | None = None,
        margins: QMargins | tuple | int | None = None,
        orientation: OrientationType | None = None,
        **kwargs,
    ):
        if orientation in orientations:
            orientation = orientations[orientation]

        if isinstance(parent, QWidget):
            super().__init__(parent, orientation, **kwargs)
            CHBoxLayout(parent, margins=margins).add(self)
        elif isinstance(parent, ContextLayoutBase):
            super().__init__(orientation, **kwargs)
            parent.add(self)
        elif isinstance(parent, QLayout):
            super().__init__(orientation, **kwargs)
            self._layout_parent_holder = QWidget()
            parent.addWidget(self._layout_parent_holder)
            CHBoxLayout(self._layout_parent_holder, margins=0).add(self)
        elif parent is None:
            pass  # standalone construction
        else:
            raise TypeError(
                f'CSplitter parent must be QWidget, ContextLayoutBase, QLayout, or None, got {type(parent).__name__}'
            )

        if margins is not None:
            if isinstance(margins, tuple):
                self.setContentsMargins(*margins)
            elif isinstance(margins, int):
                self.setContentsMargins(margins, margins, margins, margins)

        if orientation:
            self.setOrientation(orientation)

    def __iadd__(
        self,
        item: WidgetType,
    ):
        self.add(item)
        return self

    def add(
        self,
        item: WidgetType,
        stretch: int | None = None,
    ) -> WidgetType:
        if isinstance(item, QWidget):
            self.addWidget(item)
            if stretch:
                self.setStretchFactor(self.count() - 1, stretch)
        elif isinstance(item, QLayout):
            self.addWidget(QWidget(self, layout=item))
            if stretch:
                self.setStretchFactor(self.count() - 1, stretch)
        elif isinstance(item, Sequence):
            for i in item:
                self.add(i)
        return item

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass


class PersistentCSplitter(CSplitter, ContextLayoutBase):
    def __init__(
        self,
        name: str,
        parent: QWidget | QLayout | ContextLayoutBase | None = None,
        **kwargs,
    ):
        super().__init__(parent, **kwargs)
        self.name: str = name

        # splitterMoved fires per-pixel during a drag; debounce so we don't
        # rewrite QSettings on every pixel. Save once shortly after the user
        # pauses, and once more at application quit to catch mid-drag closes.
        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(250)
        self._save_timer.timeout.connect(self._save_state)

        self.splitterMoved.connect(lambda *_: self._save_timer.start())
        if QApplication.instance() is not None:
            QApplication.instance().aboutToQuit.connect(self._save_state)

    def _save_state(self) -> None:
        self._save_timer.stop()
        QSettings().setValue(self.name, self.saveState())

    def restore_state(self):
        if state := QSettings().value(self.name, None):
            self.restoreState(state)

    def __exit__(self, *args):
        self.restore_state()


# --------------------------------------------------------------------------- #


class CScrollArea(QScrollArea, ContextLayoutBase):
    def __init__(
        self,
        parent: QWidget | QLayout | ContextLayoutBase | None = None,
        margins: QMargins | tuple | int | None = None,
        orientation: OrientationType = None,
        **kwargs,
    ):
        super().__init__(**kwargs)

        if isinstance(parent, QWidget):
            CVBoxLayout(parent).add(self)
        elif isinstance(parent, ContextLayoutBase):
            parent.add(self)
        elif isinstance(parent, QLayout):
            parent.addLayout(self)

        widget = QWidget()
        layout = CVBoxLayout(widget)
        layout.setAlignment(Qt.AlignTop)
        self.setWidget(widget)
        self.setWidgetResizable(True)

        if margins:
            self.setContentsMargins(*margins)

        if orientation:
            if orientation in orientations:
                orientation = orientations[orientation]
            self.setOrientation(orientation)

    def __iadd__(
        self,
        item: WidgetType,
    ):
        self.add(item)
        return self

    def add(
        self,
        item: WidgetType,
        stretch: int = None,
    ) -> WidgetType:
        if isinstance(item, QWidget):
            self.widget().layout().addWidget(item)
            if stretch:
                self.widget().layout().setStretchFactor(self.count() - 1, stretch)
        elif isinstance(item, QLayout):
            self.addWidget(QWidget(self, layout=item))
            if stretch:
                self.setStretchFactor(self.count() - 1, stretch)
        elif isinstance(item, Sequence):
            for i in item:
                self.add(i)
        return item

    def addWidget(self, *args, **kwargs):
        self.widget().layout().addWidget(*args, **kwargs)

    def addLayout(self, *args, **kwargs):
        self.widget().layout().addLayout(*args, **kwargs)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass


class PersistentCScrollArea(CScrollArea):
    def __init__(
        self,
        name: str,
        parent: QWidget | QLayout | ContextLayoutBase | None = None,
        **kwargs,
    ):
        super().__init__(parent, **kwargs)
        self.name = name
        self._restored = False
        self.verticalScrollBar().valueChanged.connect(self._save_state)

    def _save_state(self, value: int) -> None:
        if self._restored:
            QSettings().setValue(self.name, value)

    def restore_state(self) -> None:
        value = QSettings().value(self.name, None)
        if value is not None:
            try:
                self.verticalScrollBar().setValue(int(value))
            except (TypeError, ValueError):
                pass
        self._restored = True

    def showEvent(self, event):
        super().showEvent(event)
        if not self._restored:
            self.restore_state()

    def scroll_to(self, value: int):
        self.verticalScrollBar().setValue(value)

    def __exit__(self, *args):
        call_later(self.restore_state, 10)
