"""Decorate ordinary methods; keep the resulting actions on the widget."""
from qtpy.QtCore import QEvent, Qt
from qtpy.QtWidgets import QAction, QMenu


def action(text=None, **properties):
    """Declare a widget action. Pass QAction properties, e.g. shortcut='Ctrl+S'.

    @action, @action(shortcut=...), and @action('Save As...', ...) all leave
    the method callable. Page installs automatically; on any other QWidget
    call install_actions(self) after super().__init__().
    """
    if callable(text):
        return action()(text)

    def decorate(method):
        label = text or method.__name__.strip('_').replace('_', ' ').title()
        method._qtstrap_action = (label, properties)
        return method

    return decorate


def install_actions(widget):
    """Install once per widget, in declaration order, respecting overrides."""
    installed = {getattr(a, '_qtstrap_method', None) for a in widget.actions()}
    for cls in reversed(type(widget).__mro__):
        for name, method in vars(cls).items():
            spec = getattr(method, '_qtstrap_action', None)
            if spec is None or method in installed or getattr(type(widget), name) is not method:
                continue
            label, properties = spec
            options = {'shortcutContext': Qt.WidgetWithChildrenShortcut, **properties}
            item = QAction(label, widget, **options)
            item._qtstrap_method = method
            item.triggered.connect(getattr(widget, name))
            widget.addAction(item)
            installed.add(method)


def action_for(method):
    """Return the widget's QAction for a bound method, e.g. action_for(self.save)."""
    for item in method.__self__.actions():
        if getattr(item, '_qtstrap_method', None) is method.__func__:
            return item
    raise LookupError(f'No action installed for {method.__qualname__}')


class _ActionMenu(QMenu):
    def __init__(self, widget):
        super().__init__(widget)
        self.addActions(widget.actions())
        widget.installEventFilter(self)

    def eventFilter(self, watched, event):
        if event.type() == QEvent.ActionAdded:
            self.insertAction(event.before(), event.action())
        elif event.type() == QEvent.ActionRemoved:
            self.removeAction(event.action())
        return super().eventFilter(watched, event)


def action_menu(widget):
    """Return one persistent QMenu mirroring widget.actions(), owned by widget."""
    if not hasattr(widget, '_qtstrap_action_menu'):
        widget._qtstrap_action_menu = _ActionMenu(widget)
    return widget._qtstrap_action_menu
