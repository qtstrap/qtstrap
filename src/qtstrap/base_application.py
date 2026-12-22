import inspect
import signal
import socket
import sys
from pathlib import Path

import qtawesome as qta
from appdirs import AppDirs

from qtstrap import OPTIONS, BaseAppInfo
from qtstrap.extras.style import apply_theme

from .qt import *


class AppConfigError(Exception):
    """Error raised if the AppInfo hasn't been set"""

    def __init__(self):
        super().__init__("Configure your app's AppInfo")


class BaseApplication(QApplication):
    theme_changed = Signal()

    AppInfo: BaseAppInfo = None
    INSTALL_SIGNAL_HANDLERS = True
    DEFAULT_THEME = 'light'
    ASYNC: bool | str = False  # False | True (auto) | 'qasync'

    _shutdown_callbacks: list = None

    def __init__(self, app_info: BaseAppInfo = None) -> None:
        # Consume our switch before Qt and any downstream application parser.
        end = sys.argv.index('--') if '--' in sys.argv else len(sys.argv)
        if '--trace-widgets' in sys.argv[1:end]:
            import tracemalloc

            sys.argv[1:end] = [arg for arg in sys.argv[1:end] if arg != '--trace-widgets']
            if not tracemalloc.is_tracing():
                tracemalloc.start(16)

        super().__init__(sys.argv)

        if self.INSTALL_SIGNAL_HANDLERS:
            self._install_signal_handlers()

        if type(self) is not BaseApplication:
            OPTIONS.BASE_PATH = Path(inspect.getfile(type(self))).resolve().parent

        info = app_info or self.AppInfo
        if info is None:
            raise AppConfigError

        OPTIONS.app_info = info

        # set Qt app info
        self.setOrganizationName(info.PUBLISHER)
        self.setOrganizationDomain(info.PUBLISHER)
        self.setApplicationName(info.NAME)
        self.setApplicationVersion(info.VERSION)

        OPTIONS.ICON_PATH = (OPTIONS.BASE_PATH / info.ICON_PATH).as_posix()
        self.setWindowIcon(QIcon(OPTIONS.ICON_PATH))

        OPTIONS.dirs = AppDirs(info.NAME, info.PUBLISHER)
        self._resolve_config()

        theme = QSettings().value('theme', self.DEFAULT_THEME)
        self.change_theme(theme)

        self._shutdown_callbacks = []
        self.aboutToQuit.connect(self._run_shutdown)

    def _resolve_config(self) -> None:
        """Resolve config directory and install portable settings if needed.

        Extracted as a method so a future CLI flag entry point can call it
        during pre-init resolution.
        """
        OPTIONS.config_dir = Path(OPTIONS.dirs.user_config_dir)

        if OPTIONS.portable:
            if OPTIONS.PORTABLE_FLAG_PATH.is_dir():
                OPTIONS.config_dir = OPTIONS.PORTABLE_FLAG_PATH
            else:
                OPTIONS.config_dir = OPTIONS.PORTABLE_FLAG_PATH.parent

            from .settings import PortableSettings
            PortableSettings._install()

        Path(OPTIONS.config_dir).mkdir(parents=True, exist_ok=True)

    def _install_signal_handlers(self) -> None:
        """Make SIGINT (ctrl-c) and SIGTERM (logout, kill) quit gracefully.

        CPython only delivers Python-level signal handlers while bytecode is
        executing, and Qt's C event loop starves the interpreter. The C-level
        handler writes a byte to a socketpair; the QSocketNotifier wakes the
        Qt loop, and entering the Python callback is what lets the pending
        handler fire. No polling timer needed.

        Anything that installs its own handlers after this wins (last writer
        takes the signal) — e.g. QtAsyncio.run(handle_sigint=True) resets
        SIGINT to immediate death; pass handle_sigint=False.
        """
        self._signal_rsock, self._signal_wsock = socket.socketpair()
        self._signal_wsock.setblocking(False)
        signal.set_wakeup_fd(self._signal_wsock.fileno())

        self._signal_notifier = QSocketNotifier(self._signal_rsock.fileno(), QSocketNotifier.Type.Read, self)
        self._signal_notifier.activated.connect(lambda: self._signal_rsock.recv(512))

        def quit_on_signal(sig=None, frame=None):
            self.closeAllWindows()
            self.quit()

        signal.signal(signal.SIGINT, quit_on_signal)
        signal.signal(signal.SIGTERM, quit_on_signal)

    def change_theme(self, theme: str, force=False):
        if not force and theme == OPTIONS.theme:
            return

        OPTIONS.theme = theme
        QSettings().setValue('theme', theme)

        # TODO: find and redraw all icons
        qta.reset_cache()
        apply_theme(theme, self)

        self.theme_changed.emit()

    def on_shutdown(self, callback, priority: int = 0) -> None:
        """Register a callback to run on application shutdown.

        Callbacks run in priority order (lowest first). App callbacks
        should use priority 0; qtstrap's own teardown registers at
        priority 100 so it runs after app callbacks.
        """
        self._shutdown_callbacks.append((priority, callback))

    def _run_shutdown(self) -> None:
        """Flush shutdown callbacks in priority order."""
        for _, callback in sorted(self._shutdown_callbacks):
            try:
                callback()
            except Exception:
                pass  # Don't let one callback block the rest

    def run(self) -> int:
        """Start the event loop.

        With ASYNC=False (default), this is equivalent to exec_().
        With ASYNC=True or ASYNC='qasync', installs the qasync event loop
        and runs it, enabling await/async patterns.

        Existing apps calling exec_() directly keep working forever.
        """
        if not self.ASYNC:
            return self.exec_()

        import asyncio
        from qtstrap.extras._qasync import QEventLoop

        loop = QEventLoop(self)
        asyncio.set_event_loop(loop)
        self._install_async_exception_handler(loop)
        with loop:
            return loop.run_forever()

    def _install_async_exception_handler(self, loop) -> None:
        """Install an asyncio exception handler that logs instead of crashing."""
        import asyncio
        import logging

        def _handle_async_exception(loop, context):
            exc = context.get('exception')
            if isinstance(exc, asyncio.CancelledError):
                return  # lifecycle noise, not an error
            logging.getLogger('async.unhandled').error(
                context.get('message', 'unhandled async exception'),
                exc_info=exc,
            )

        loop.set_exception_handler(_handle_async_exception)
