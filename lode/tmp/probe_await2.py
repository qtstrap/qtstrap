"""Await a Qt signal via __await__ + single-shot connect, on the merged qasync loop."""
import asyncio
import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from qtpy.QtCore import QObject
from qtpy.QtWidgets import QApplication, QPushButton
from qtstrap.extras._qasync import QEventLoop


class AwaitableSignal:
    """Wrap a Qt signal to make it awaitable; single-shot."""

    def __init__(self, signal):
        self._signal = signal

    def __await__(self):
        loop = asyncio.get_event_loop()
        future = loop.create_future()

        def _on(*args):
            self._signal.disconnect(_on)
            if not future.done():
                future.set_result(args[0] if len(args) == 1 else args if args else None)

        self._signal.connect(_on)
        return future.__await__()


app = QApplication([])
loop = QEventLoop(app)
asyncio.set_event_loop(loop)

results = {}


async def main():
    btn = QPushButton('x')
    btn.show()

    async def await_clicked():
        results['clicked'] = await AwaitableSignal(btn.clicked)

    async def clicker():
        await asyncio.sleep(0.05)
        btn.click()

    await asyncio.gather(await_clicked(), clicker())
    loop.call_soon(loop.stop)


loop.call_soon(asyncio.ensure_future, main())
loop.run_forever()
print('result:', results)
