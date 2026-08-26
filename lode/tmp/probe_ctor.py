"""Does QPushButton(clicked=fn) actually connect, and is an async fn wrapped?"""
import asyncio
import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import qtstrap  # applies the smart-connect patch before anything else

from qtpy.QtWidgets import QApplication, QPushButton

app = QApplication([])

called = []


def sync_handler(*args):
    called.append(('sync', args))


coro_seen = []


async def coro_handler(*args):
    coro_seen.append(('coro', args))


btn = QPushButton('x', clicked=sync_handler)
btn.click()
print('sync handler called:', called)

btn2 = QPushButton('y', clicked=coro_handler)
btn2.click()

# Give the event loop a chance if a task was scheduled
try:
    loop = asyncio.get_event_loop()
except RuntimeError:
    loop = None

import warnings
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter('always')
    if loop and loop.is_running():
        loop.run_until_complete(asyncio.sleep(0.1))
    print('coro handler ran:', coro_seen)
    print(
        'unawaited-coroutine warnings:',
        [str(x.message) for x in w if 'never awaited' in str(x.message)],
    )
