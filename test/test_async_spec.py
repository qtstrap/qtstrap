"""Tier-2: specification sketches for qtstrap's async mechanisms.

These tests *reimplement* the mechanism inline, from primitives, rather than
importing it. The production implementation lives elsewhere; the inline version
here is a specification of what the production code must agree to on observable
behavior.

Value of the split:
- If production fails and inline passes, production regressed.
- If production passes and inline fails, the binding changed underneath us.
- If both fail, the semantics themselves are wrong.

The inline sketch is deliberately small and self-contained — it is allowed to
be simpler than the production version, but not allowed to behave differently.
"""
import asyncio
import functools
import inspect

import pytest
from qtpy.QtCore import QObject, Signal, QTimer, Qt
from qtpy.QtWidgets import QApplication, QPushButton

from qtstrap.extras._qasync import QEventLoop
from qtstrap.extras.promise import Promise, promisify


def run_async(coro_factory, timeout_s=5.0):
    """Drive a coroutine on the merged qasync loop; return its result."""
    results = []

    async def runner():
        try:
            result = await coro_factory()
            results.append(('ok', result))
        except Exception as e:
            results.append(('err', e))
        QApplication.quit()

    loop = QEventLoop(QApplication.instance())
    asyncio.set_event_loop(loop)
    with loop:
        loop.run_until_complete(runner())

    if not results:
        raise TimeoutError('qasync loop did not complete')
    kind, value = results[0]
    if kind == 'err':
        raise value
    return value


@pytest.fixture(autouse=True)
def qapp(qtbot):
    yield qtbot


# --- connect_async specification ------------------------------------------------
#
# Spec, written as the smallest correct implementation. Must match the behavior
# of qtstrap.extras.promise.connect_async (once it exists) on these cases.


def _connect_async(signal, slot):
    """Spec: connect a slot to a signal, promisifying it if it is a coroutine
    function. Raise TypeError for anything that is neither callable nor a
    coroutine function we recognize."""
    if not callable(slot):
        raise TypeError(f'slot must be callable, got {type(slot).__name__}')
    if inspect.iscoroutinefunction(slot):
        slot = promisify(slot)
    signal.connect(slot)


def test_connect_async_spec_invokes_sync_slot():
    """Spec agrees with plain connect() for sync slots: no promisify, no loop
    required."""
    received = []
    button = QPushButton()
    _connect_async(button.clicked, lambda *a: received.append(a))
    button.click()
    assert len(received) == 1


def test_connect_async_spec_promisifies_coroutine():
    """Spec: a coroutine function slot is scheduled eagerly on connection —
    equivalent to promisify(slot) connected to the signal."""
    label = []

    async def on_click(*a):
        await asyncio.sleep(0.01)
        label.append('ran')

    button = QPushButton()

    async def main():
        _connect_async(button.clicked, on_click)
        button.click()
        await asyncio.sleep(0.1)

    run_async(main)
    assert label == ['ran']


def test_connect_async_spec_rejects_uncallable():
    """Spec: anything not callable fails with TypeError at connect time."""
    button = QPushButton()
    with pytest.raises(TypeError):
        _connect_async(button.clicked, 42)
    with pytest.raises(TypeError):
        _connect_async(button.clicked, 'handler')


def test_connect_async_spec_rejects_none_slot():
    """Spec: None is not a slot."""
    button = QPushButton()
    with pytest.raises(TypeError):
        _connect_async(button.clicked, None)


def test_connect_async_spec_partial_coroutine_is_detected():
    """Spec: functools.partial around a coroutine function IS detected and
    promisified (partial exposes __wrapped__, and Python 3.13's inspect unwraps
    it). The silent-failure boundary is plain decorators, not partials."""
    ran = []

    async def coro(*a):
        await asyncio.sleep(0.01)
        ran.append('coro')

    button = QPushButton()

    async def main():
        _connect_async(button.clicked, functools.partial(coro))
        button.click()
        await asyncio.sleep(0.1)

    run_async(main)
    assert ran == ['coro']


# --- Promise combinator agreement -------------------------------------------------


def test_promise_all_matches_spec():
    """Production Promise.all([]) resolves to [] — trivial, but this is the
    shape where inline and production agree by contract, not by accident."""

    async def run():
        return await Promise.all([])

    assert run_async(run) == []


def test_promisify_sync_passthrough():
    """promisify on a sync function returns an awaitable that resolves with
    the function's result. The promise must be created inside the loop
    (promisify captures a loop at creation; a promise made outside the
    run_async loop would schedule onto a loop that never runs)."""

    async def run():
        p = promisify(lambda: 7)()
        return await p

    assert run_async(run) == 7
