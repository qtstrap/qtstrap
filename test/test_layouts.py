import pytest
from qtstrap import (
    CHBoxLayout,
    CVBoxLayout,
    CGridLayout,
    CFormLayout,
    get_children,
)
from qtpy.QtCore import (
    QMargins,
)
from qtpy.QtWidgets import (
    QLabel,
    QVBoxLayout,
    QWidget,
    QPushButton,
)


def test_context_layout():
    def get_hbox():
        with CHBoxLayout() as hbox:
            hbox.add(QLabel('H1'))
            hbox.add(QLabel('H2'))
        return hbox

    widget = QWidget()

    with CVBoxLayout(widget) as layout:
        layout.add(QLabel('test1'))
        layout += QLabel('test2')
        layout.add([QLabel('test3'), QLabel('test4')])
        layout += [QLabel('test5'), QLabel('test6')]
        layout.add(get_hbox())
        layout += get_hbox()
        test7 = layout + QLabel('test7')
        test8, test9 = layout + (QLabel('test8'), QLabel('test9'))

    assert len(get_children(widget)) == 16
    assert test7.text() == 'test7'


def test_nested_context_layout():
    widget = QWidget()

    with CVBoxLayout(widget) as layout:
        with layout.hbox() as layout:
            layout.add(QLabel('upper left'))
            layout.add(QLabel('upper right'))
        with layout.hbox() as layout:
            layout.add(QLabel('lower left'))
            layout.add(QLabel('lower right'))

    assert len(get_children(widget)) == 7


def test_form_layout():
    widget = QWidget()

    with CFormLayout(widget) as layout:
        # add() with two args
        layout.add('', QPushButton(''))
        # += tuple
        layout += ('', QPushButton(''))
        # += sequence of tuples
        layout += [('', QPushButton('')), ('', QPushButton(''))]
        # += dict
        layout += {'1': QPushButton(''), '2': QPushButton('')}

    assert len(get_children(widget)) == 9


def test_splitter(qtbot):
    from qtstrap import CSplitter, PersistentCSplitter
    from qtpy.QtWidgets import QLabel

    widget = QWidget()
    qtbot.addWidget(widget)

    with CVBoxLayout(widget) as layout:
        with layout.split() as splitter:
            splitter.add(QLabel('left'))
            splitter.add(QLabel('right'))
            assert splitter._layout.count() == 2

    # PersistentCSplitter should also work
    widget2 = QWidget()
    qtbot.addWidget(widget2)

    with CVBoxLayout(widget2) as layout:
        with layout.split('test_persistent_splitter') as splitter:
            splitter.add(QLabel('a'))
            splitter.add(QLabel('b'))
            assert splitter._layout.count() == 2


def test_scrollarea(qtbot):
    from qtstrap import CScrollArea, PersistentCScrollArea
    from qtpy.QtWidgets import QLabel

    # CScrollArea: children should land in the inner widget's layout
    widget = QWidget()
    qtbot.addWidget(widget)

    with CVBoxLayout(widget) as layout:
        with layout.scroll() as scroll:
            for i in range(50):
                scroll.add(QLabel(f'label {i}'))
            # scroll is a ContextLayout; scroll._layout is the CScrollArea on the stack
            inner_layout = scroll._layout.widget().layout()
            assert inner_layout.count() == 50

    # PersistentCScrollArea: should also accept children and persist scroll position
    widget2 = QWidget()
    qtbot.addWidget(widget2)

    with CVBoxLayout(widget2) as layout:
        with layout.scroll('test_persistent_scroll') as scroll:
            for i in range(10):
                scroll.add(QLabel(f'item {i}'))
            inner_layout = scroll._layout.widget().layout()
            assert inner_layout.count() == 10


def test_margins_formats():
    widget = QWidget()

    with CVBoxLayout(widget, margins=0) as layout:
        with layout.hbox(margins=(5, 5, 5, 5)) as layout:
            layout.add(QLabel('upper left'))
            layout.add(QLabel('upper right'))
        with layout.hbox(margins=QMargins(10, 10, 10, 10)) as layout:
            layout.add(QLabel('lower left'))
            layout.add(QLabel('lower right'))

    assert len(get_children(widget)) == 7


def test_cgridlayout_helper_params():
    with CVBoxLayout() as vbox:
        vbox.add(QLabel('1'))
        vbox.add(QLabel('2'))

    widget = QWidget()

    with CGridLayout(widget) as layout:
        layout.add(QLabel('old'), 0, 0, 1, 2)
        layout.add(QLabel('new'), 1, 0, rowSpan=1, columnSpan=2)

        layout.add(QLabel('duplicate'), 2, 0, 1, 2, rowSpan=1, columnSpan=2)
        layout.add(QLabel('only one'), 3, 0, rowSpan=2)
        layout.add(QLabel('one of each'), 4, 0, 1, columnSpan=2)

        layout.add(vbox, 5, 0, 1, 2)

    assert len(get_children(widget)) == 9


# --- P2-11 regression tests ----------------------------------------------------


def test_csplitter_qlayout_parent_hosts_via_shim(qtbot):
    """P2-11(a): CSplitter parented to a raw QLayout must be hosted through a
    throwaway QWidget shim, not silently leaked."""
    from qtstrap import CSplitter

    host = QWidget()
    raw_layout = QVBoxLayout(host)

    splitter = CSplitter(raw_layout, orientation='horizontal')
    splitter.add(QLabel('a'))
    splitter.add(QLabel('b'))

    holder = splitter._layout_parent_holder
    # shim widget lands in the raw layout
    assert raw_layout.indexOf(holder) != -1
    # shim widget carries the splitter in its own layout
    assert holder.layout() is not None
    assert holder.layout().count() == 1
    assert holder.layout().itemAt(0).widget() is splitter


def test_csplitter_rejects_unsupported_parent(qtbot):
    """P2-11(a): a parent of an unknown type fails loudly instead of
    silently producing a floating splitter."""
    from qtstrap import CSplitter

    with pytest.raises(TypeError):
        CSplitter(object(), orientation='horizontal')


def test_cformlayout_rejects_bare_string():
    """P2-11(b): add('hello') must raise TypeError (str is a Sequence and would
    otherwise fan out into addRow('h','e','l','l','o'))."""
    widget = QWidget()
    layout = CFormLayout(widget)
    with pytest.raises(TypeError):
        layout.add('hello')


def test_context_layout_getattr_guarded():
    """P2-11(c): accessing _stack/next_layout via __getattr__ before assignment
    must raise AttributeError, not recursively delegate."""
    layout = CVBoxLayout()
    with pytest.raises(AttributeError):
        layout.__getattr__('_stack')
    with pytest.raises(AttributeError):
        layout.__getattr__('next_layout')


def test_context_layout_init_assigns_stack_first():
    """P2-11(c): _stack and next_layout exist even before parent-handling runs,
    so the bootstrap order can't trigger recursion through __getattr__."""
    layout = CVBoxLayout()
    assert hasattr(layout, '_stack')
    assert layout._stack == []
    assert layout.next_layout is None
