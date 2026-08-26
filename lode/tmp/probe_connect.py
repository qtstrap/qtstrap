"""Probe: which connection paths route through the qt.py smart-connect patch.

Run under offscreen platform. Prints a matrix of connect-path -> intercepted?
Expected paths:
  1. explicit .connect(coro)
  2. decorator sugar @signal (routes through __call__)
  3. call sugar signal(coro)
  4. constructor kwarg (not part of qtstrap/QPushButton API — negative control)
  5. functools.partial / wrapped coroutine — should NOT be intercepted
"""
import asyncio
import functools
import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from qtstrap import *
import qtpy

if qtpy.PYSIDE_VERSION:
    from qtpy.QtCore import SignalInstance as _SignalCls
else:
    from qtpy.QtCore import pyqtBoundSignal as _SignalCls

results = []


async def coro_handler(*args):
    pass


def sync_handler(*args):
    pass


def check(name, connect_fn):
    """connect_fn(signal) performs the connection; returns whether smart-patch ran."""
    marker = []

    # Spy: wrap promisify to observe interception
    import qtstrap.extras.promise as promise_mod

    orig_promisify = promise_mod.promisify

    def spy_promisify(f):
        marker.append(True)
        return orig_promisify(f)

    promise_mod.promisify = spy_promisify
    try:
        connect_fn()
    finally:
        promise_mod.promisify = orig_promisify

    results.append((name, bool(marker)))


obj = QObject()
_app = QApplication([])

# 1. explicit connect
check('explicit connect()', lambda: obj.destroyed.connect(coro_handler))

# 2. decorator sugar (__call__ on signal instance)
def via_decorator():
    @obj.destroyed
    def _h(*a):
        pass

    # decorator path is sync — just check routing with a coroutine
    @obj.destroyed
    async def _aha(*a):
        pass


check('decorator @signal', via_decorator)

# 3. call sugar
check('call sugar signal(coro)', lambda: obj.destroyed(coro_handler))

# 4. constructor kwarg — negative control (QPushButton has no clicked kwarg)
try:
    btn = QPushButton('x', clicked=sync_handler)
    results.append(('ctor kwarg clicked=', 'NO ERROR (unexpected)'))
except TypeError as e:
    results.append(('ctor kwarg clicked=', f'TypeError: {e}'))

# 5. partial-wrapped coroutine — wrapped, should escape detection
check('partial(coro)', lambda: obj.destroyed(functools.partial(coro_handler)))

# Is __call__ the patched connect or the original?
call_is_patched = _SignalCls.__call__ is _SignalCls.connect
results.append(('__call__ is connect', call_is_patched))

for name, hit in results:
    print(f'{name:28} -> {hit}')
