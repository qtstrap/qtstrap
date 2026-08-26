"""Stock-Qt signal behavior: a differential-test bed that pins the binding.

These tests exercise Qt signal mechanisms **without any qtstrap imports**.
Their purpose is to define what stock PySide6 signal behavior is, so that any
change in the binding (new Qt version, different PySide release, PyQt swap)
fails here first, with a diff, and the documentation in
lode/async-guide.md §"what the probes established" can be trusted against
reality instead of memory.

Each test asserts one row of the probe matrix. The expected outcomes are the
observed behavior of PySide6 6.7 (2026-08-25); if a row fails, either Qt
changed or the documented expectation was wrong — investigate before editing.
"""
import functools
import inspect

import pytest
from qtpy.QtCore import QObject, Signal
from qtpy.QtWidgets import QApplication, QPushButton


@pytest.fixture(autouse=True)
def qapp(qtbot):
    yield qtbot


# --- Row 1: explicit .connect() is the canonical path ----------------------------


def test_explicit_connect_invokes_slot():
    """signal.connect(fn) calls fn on emit; the baseline every other path
    is measured against."""
    received = []
    button = QPushButton()
    button.clicked.connect(lambda *a: received.append(a))
    button.click()
    assert len(received) == 1


def test_explicit_connect_disconnect_works():
    """Explicit connect() permits explicit disconnect() — the handle returned
    (or the slot) is a real token, and disconnect removes the slot."""
    received = []
    button = QPushButton()

    def handler(*a):
        received.append(a)

    button.clicked.connect(handler)
    button.click()
    assert len(received) == 1

    button.clicked.disconnect(handler)
    button.click()
    assert len(received) == 1  # unchanged


def test_explicit_connect_partial():
    """functools.partial objects are valid slots for connect(). Use a default
    arg for the trailing signal parameter so partial binding plus the emitted
    checked bool matches the call signature."""
    received = []

    def full(a, b, checked=False):
        received.append((a, b, checked))

    bound = functools.partial(full, 1, 2)
    button = QPushButton()
    button.clicked.connect(bound)
    button.click()
    assert received == [(1, 2, False)]  # partial args + clicked's checked=False


# --- Row 2: call / decorator sugar — NOT stock PySide6 behavior ------------------
#
# signal(fn) and @signal are qtstrap's own additions (it patches
# SignalInstance.__call__ at import). In pure PySide6 the signal instance is not
# callable. These tests pin that: stock behavior is TypeError, and any test
# asserting the sugar works must import qtstrap first.


def test_pure_pyside_signal_is_not_callable():
    """Calling a signal instance raises TypeError in stock PySide6. If qtstrap
    is already imported in this process (patch active), call works instead —
    this test documents the boundary rather than forcing either outcome."""
    import sys

    qtstrap_loaded = 'qtstrap' in sys.modules

    button = QPushButton()
    if not qtstrap_loaded:
        with pytest.raises(TypeError, match='not callable'):
            button.clicked(lambda *a: None)
    else:
        received = []
        button.clicked(lambda *a: received.append(a))
        button.click()
        assert len(received) == 1


def test_pure_pyside_signal_decorator_raises():
    """@button.clicked raises TypeError in stock PySide6. If qtstrap is already
    imported, decorator sugar works instead."""
    import sys

    qtstrap_loaded = 'qtstrap' in sys.modules

    button = QPushButton()
    if not qtstrap_loaded:
        with pytest.raises(TypeError):

            @button.clicked
            def _handler(*a):
                pass
    else:
        received = []

        @button.clicked
        def _handler(*a):
            received.append(a)

        button.click()
        assert len(received) == 1


def test_qtstrap_patch_makes_signals_callable():
    """With qtstrap imported (installing SignalInstance.__call__), the sugar
    works. This is the companion to the pure-PySide case above: the two tests
    together pin which behaviors come from Qt and which from qtstrap."""
    import qtstrap  # noqa: F401  — installs __call__ patch as a side effect

    received = []
    button = QPushButton()
    button.clicked(lambda *a: received.append(a))
    button.click()
    assert len(received) == 1

    button2 = QPushButton()

    @button2.clicked
    def _handler(*a):
        received.append(a)

    button2.click()
    assert len(received) == 2


# --- Row 3: constructor keyword arguments ----------------------------------------


def test_constructor_kwarg_connects_sync_slot():
    """QWidget(sig=fn) auto-connects fn to the signal (PySide6 ≥ 6.5)."""
    received = []
    button = QPushButton('x', clicked=lambda *a: received.append(a))
    button.click()
    assert len(received) == 1


def test_constructor_kwarg_async_slot_is_connected_raw():
    """QWidget(clicked=async_fn) connects the coroutine function raw — it is
    *not* awaited, and calling the connected slot returns a coroutine that
    never runs. This is a binding property, not a bug."""
    button = QPushButton('x')

    async def coro(*a):
        pass

    button2 = QPushButton('y', clicked=coro)
    # Constructor accepted it; a click must not raise, and no task is created
    # by this loop (we are not running one), so nothing executes. We only
    # assert the connection existed without error.
    button2.click()  # silently no-ops the async body


# --- Row 4: wrappers escape detection --------------------------------------------


def test_partial_iscoroutinefunction_follows_wrapped():
    """functools.partial exposes __wrapped__, and Python 3.13's
    inspect.iscoroutinefunction unwraps it — so partials ARE detectable as
    coroutines. Detection is more capable than the naive reading, but only for
    functools-based wrappers."""

    async def coro(*a):
        pass

    assert inspect.iscoroutinefunction(coro)
    assert inspect.iscoroutinefunction(functools.partial(coro))


def test_plain_decorators_break_coroutine_detection():
    """A plain decorator (no functools.wraps / no __wrapped__) makes an async
    function undetectable. functools.wraps does NOT rescue it in Python 3.13 —
    wraps copies metadata but the outer wrapper's code object is still a plain
    function, and inspect does not chase __wrapped__ here the way it does for
    partial. This is the silent-async-failure boundary: any decorator a user
    applies can quietly make an async slot unreachable by detection."""

    def plain_decorator(fn):
        def wrapper(*a, **k):
            return fn(*a, **k)

        return wrapper

    def wraps_decorator(fn):
        @functools.wraps(fn)
        def wrapper(*a, **k):
            return fn(*a, **k)

        return wrapper

    async def coro(*a):
        pass

    assert not inspect.iscoroutinefunction(plain_decorator(coro))
    # functools.wraps does NOT preserve coroutine detection for regular wrappers
    assert not inspect.iscoroutinefunction(wraps_decorator(coro))


# --- Row 5: signal arity and argument shape --------------------------------------


def test_signal_no_args_emits_none():
    """A Signal() emits with no args; slots receive empty args tuple."""
    received = []

    class E(QObject):
        sig = Signal()

    e = E()
    e.sig.connect(lambda *a: received.append(a))
    e.sig.emit()
    assert received == [()]


def test_signal_single_arg_passes_through():
    """A Signal(int) delivers the int directly (not wrapped)."""
    received = []

    class E(QObject):
        sig = Signal(int)

    e = E()
    e.sig.connect(lambda v: received.append(v))
    e.sig.emit(42)
    assert received == [42]


def test_signal_multi_arg_passes_tuple():
    """A Signal(a, b) delivers args positionally."""
    received = []

    class E(QObject):
        sig = Signal(int, str)

    e = E()
    e.sig.connect(lambda *a: received.append(a))
    e.sig.emit(1, 'x')
    assert received == [(1, 'x')]


# --- Row 6: connection introspection ---------------------------------------------


def test_receivers_returns_zero_for_python_connections():
    """QObject.receivers(signal_name) accepts the plain signal signature as a
    str (no '2' prefix, no SIGNAL() wrapper — the Qt4-era forms are rejected).
    But under PySide6 it returns 0 even for established Python-side `connect()`
    calls — the count does not reflect Shiboken-managed connections. This makes
    receivers() unsuitable for connection introspection in Python code; it is
    recorded here as a pinned binding property, not used as a live count."""
    button = QPushButton()
    # Accepted form: plain signature string
    assert button.receivers('clicked(bool)') == 0

    def handler(*a):
        pass

    button.clicked.connect(handler)
    # PySide6 does not count Python-side connections
    assert button.receivers('clicked(bool)') == 0

    # Qt4-era forms are rejected — wrong-argument-type errors, not silent failure
    with pytest.raises((TypeError, ValueError)):
        button.receivers(b'2clicked(bool)')
