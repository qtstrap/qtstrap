"""Can a signal be awaited via a thin wrapper, no monkeypatching?

Goal: prove `value = await AwaitableSignal(btn.clicked)` round-trips the signal
argument through a real event loop, without touching SignalInstance internals.
Runs offscreen; drives the loop manually since BaseApplication is not installed
here.
"""
import asyncio
import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from qtpy.QtCore import QObject, Signal
from qtpy.QtWidgets import QApplication, QPushButton

app = QApplication([])


class Emitter(QObject):
    payload = Signal(object)


class AwaitableSignal:
    """Wrap a Qt signal to make it awaitable; single-shot."""

    def __init__(self, signal):
        self._signal = signal

    def __await__(self):
        loop = asyncio.get_event_loop()
        future = loop.create_future()

        def _on(*args):
            future.set_result(args[0] if len(args) == 1 else args if args else None)

        self._signal.connect(_on)
        return future.__await__()


async def main():
    btn = QPushButton('x', clicked=None)  # ctor kwarg path irrelevant here
    emitter = Emitter()

    btn_task = asyncio.ensure_future(AwaitableSignal(btn.clicked))
    emitter_task = asyncio.ensure_future(AwaitableSignal(emitter.payload))

    # Emit after the awaits have registered
    btn.click()
    emitter.payload.emit({'n': 42})

    btn_val = await btn_task
    emitter_val = await emitter_task

    print('btn.clicked await ->', repr(btn_val))
    print('payload await ->', repr(emitter_val))


loop = asyncio.new_event_loop()
asyncio.set_event_loop(loop)
try:
    loop.run_until_complete(main())
finally:
    loop.close()
