import asyncio
import re
import time
import typing
from weakref import ref

from qtpy.compat import isalive

from qtstrap import *
from qtstrap.chassis import Page
from qtstrap.extras.style import workbench_colors


class CommandRegistry(QObject):
    def __init__(self) -> None:
        super().__init__()
        self.registry = {}
        self.commands = []

    def register_command(self, command):
        self.registry[command.text()] = command
        self.commands.append(command)
        self.commands.sort(key=lambda x: x.text())

    def unregister_command(self, name, command=None):
        if command is None:
            command = self.registry.get(name)
        if command is None or command not in self.commands:
            return
        self.commands.remove(command)
        if self.registry.get(name) is command:
            del self.registry[name]
            for other in reversed(self.commands):
                if isalive(other) and other.text() == name:
                    self.registry[name] = other
                    break

    def execute(self, command_name):
        self.registry[command_name].trigger()


registry = CommandRegistry()


class Command(QAction):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        registry.register_command(self)

        # Load frecency data from QSettings
        self.usage_count = int(QSettings().value(f'command_palette/{self.text()}/count', 0))
        self.last_used = float(QSettings().value(f'command_palette/{self.text()}/last_used', 0))
        self.triggered.connect(self.used)

        # Auto-unregister when the command is destroyed
        text = self.text()
        command = ref(self)

        def unregister():
            item = command()
            if item is not None:
                registry.unregister_command(text, item)

        self.destroyed.connect(unregister)

    def used(self):
        self.usage_count += 1
        self.last_used = time.time()
        QSettings().setValue(f'command_palette/{self.text()}/count', self.usage_count)
        QSettings().setValue(f'command_palette/{self.text()}/last_used', self.last_used)


def _available(action):
    return (
        isalive(action) and action.isVisible() and action.isEnabled()
        and not action.isSeparator() and action.menu() is None and bool(action.text())
    )


class _ActionChoice:
    """Snapshot display data before focus moves; keep the actual target for Return."""

    def __init__(self, action, scope, distance):
        self.action = action
        self.distance = distance
        self.label = f'{scope}: {action.text()}' if scope else action.text()
        self.hint = action.shortcut().toString(QKeySequence.NativeText)
        if action.isChecked():
            self.hint = f'✓  {self.hint}'.rstrip()


def _action_choices(origin, launcher):
    seen = {launcher}
    distance = 0
    while origin is not None:
        for item in origin.actions():
            if item in seen or not _available(item):
                continue
            seen.add(item)
            owner = item.parent()
            if isinstance(owner, Page):
                scope = owner.get_name()
            else:
                scope = origin.windowTitle() or origin.objectName() or type(origin).__name__
            yield _ActionChoice(item, scope, distance)
        if origin.isWindow():
            break
        origin = origin.parentWidget()
        distance += 1

    for item in registry.commands:
        if item not in seen and _available(item):
            seen.add(item)
            yield _ActionChoice(item, '', distance + 1)


class PopupDelegate(QStyledItemDelegate):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.prefix = ''

    def get_colors(self):
        palette = QApplication.palette()
        
        colors = workbench_colors(OPTIONS.theme)
        if colors:
            self.normal = QPen(QColor(colors['foreground']))
            self.selected = QPen(palette.color(QPalette.HighlightedText))
            self.highlight = QPen(QColor(colors['list.highlightForeground']))
            self.background = QColor(colors['list.activeSelectionBackground'])
            return

        # Normal text color from palette
        self.normal = QPen(palette.color(QPalette.WindowText))
        
        # Selected item text
        self.selected = QPen(QColor('#FFFFFF'))
        
        # Text that matches search prefix - use same as normal
        self.contains = QPen(self.normal.color())
        
        # Highlighted match color (cyan stands out on muted background)
        self.highlight = QPen(QColor('#00d4ff'))
        
        # Selection background - desaturated to let cyan matches stand out
        if palette.color(QPalette.Window).lightness() < 128:
            self.background = QColor('#3d4f5f')  # Muted blue-gray for dark theme
        else:
            self.background = QColor('#b0c4d1')  # Muted blue-gray for light theme

    def set_prefix(self, prefix):
        self.prefix = prefix

    def paint(
        self,
        painter: QtGui.QPainter,
        option: QtWidgets.QStyleOptionViewItem,
        index: QtCore.QModelIndex,
    ):

        self.initStyleOption(option, index)
        prefix = self.prefix
        value = index.data(Qt.EditRole)
        shortcut = index.data(Qt.UserRole)
        selected = option.state & QStyle.State_Selected

        # adjust full drawing area
        option.rect.setX(option.rect.x() + 5)
        option.rect.setWidth(option.rect.width() - 10)

        painter.save()

        if selected:
            painter.fillRect(option.rect, self.background)

        if prefix == '':
            if selected:
                painter.setPen(self.selected)
            else:
                painter.setPen(self.normal)
            painter.drawText(option.rect, Qt.AlignLeft, value)
        else:
            if prefix.lower() in value.lower():
                parts = re.split(re.escape(prefix), value, flags=re.IGNORECASE)

                # the split is case insensitive, so use the lengths of the
                # parts to slice the original text out of the complete string
                sections = [parts[0]]
                length = len(parts[0])
                for part in parts[1:]:
                    sections.append(value[length : length + len(prefix)])
                    sections.append(part)
                    length += len(prefix) + len(part)

                prev = None
                rect = QRect(option.rect)
                for text in sections:
                    if text.lower() == prefix.lower():
                        painter.setPen(self.highlight)
                    else:
                        if selected:
                            painter.setPen(self.selected)
                        else:
                            painter.setPen(self.normal)

                    if prev:
                        rect = QRect(
                            prev.x() + prev.width(),
                            prev.y(),
                            option.rect.width(),
                            prev.height(),
                        )

                    prev = painter.drawText(rect, Qt.AlignLeft, text)
            else:
                if selected:
                    painter.setPen(self.selected)
                else:
                    painter.setPen(self.normal)
                painter.drawText(option.rect, Qt.AlignLeft, value)

        painter.setPen(self.normal)
        painter.drawText(option.rect, Qt.AlignRight, shortcut)

        painter.restore()


class CommandModel(QAbstractListModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.sorted_commands = []
        self._source = []

    def set_source(self, items):
        """Set the source list. Items can be QAction objects (command mode)
        or plain strings (option picker mode)."""
        self._source = items
        self.sort_commands('')

    def _frecency_score(self, item):
        """Score by frequency + recency. Higher = more relevant."""
        if isinstance(item, _ActionChoice):
            item = item.action
        count = getattr(item, 'usage_count', 0)
        last_used = getattr(item, 'last_used', 0)
        if count == 0:
            return 0
        # Recency decay: score halves every 24 hours
        age = time.time() - last_used
        recency = 1.0 / (1.0 + age / 86400.0)
        return count * recency

    def sort_commands(self, prefix):
        query = prefix.casefold()

        def priority(item):
            text = self._item_text(item).casefold()
            if query and query not in text:
                return (1,)  # Keep non-matches in source order.
            distance = item.distance if isinstance(item, _ActionChoice) else 0
            return (0, distance, -self._frecency_score(item), text)

        self.beginResetModel()
        self.sorted_commands = sorted(self._source, key=priority)
        self.endResetModel()
        return bool(self.sorted_commands)

    def _item_text(self, item):
        if isinstance(item, _ActionChoice):
            return item.label
        return item.text() if hasattr(item, 'text') else str(item)

    def rowCount(self, parent: QtCore.QModelIndex) -> int:
        return len(self.sorted_commands)

    def data(self, index: QtCore.QModelIndex, role: int) -> typing.Any:
        if not index.isValid() or not 0 <= index.row() < len(self.sorted_commands):
            return None

        item = self.sorted_commands[index.row()]

        if role in (Qt.EditRole, Qt.DisplayRole):
            return self._item_text(item)

        elif role == Qt.UserRole:
            if isinstance(item, _ActionChoice):
                return item.hint
            if hasattr(item, 'shortcut'):
                return item.shortcut().toString()
            return ''

    def index(self, row: int, column: int, parent: QtCore.QModelIndex) -> QtCore.QModelIndex:
        return self.createIndex(row, column)

class CommandCompleter(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.active = False
        self.delegate = PopupDelegate(self)

        self.list = QListView()
        self.list.setUniformItemSizes(True)
        self.list.setSelectionRectVisible(True)
        self.list.setSelectionMode(QAbstractItemView.SingleSelection)
        self.list.setResizeMode(QListView.Adjust)
        self.list.setItemDelegate(self.delegate)

        self.command_model = CommandModel(self)
        self.list.setModel(self.command_model)

        with CVBoxLayout(self, margins=0) as layout:
            layout.add(self.list)

    def reset(self):
        self.delegate.get_colors()

    def open(self, source=None):
        self.active = True
        if source is not None:
            self.command_model.set_source(source)
        else:
            self.command_model.set_source(registry.commands)
        self.update_prefix('')
        super().show()

    def close(self):
        self.active = False
        self.command_model.set_source([])
        super().hide()

    def update_prefix(self, prefix):
        self.delegate.set_prefix(prefix)
        if self.command_model.sort_commands(prefix):
            self.list.setCurrentIndex(self.command_model.index(0, 0, QModelIndex()))

    def move_selection_up(self):
        current = self.list.currentIndex()

        if current.row() > 0:
            new = self.list.model().index(current.row() - 1, 0, QModelIndex())
            self.list.setCurrentIndex(new)

    def move_selection_down(self):
        current = self.list.currentIndex()

        if current.row() < self.list.model().rowCount(QModelIndex()) - 1:
            new = self.list.model().index(current.row() + 1, 0, QModelIndex())
            self.list.setCurrentIndex(new)

    def get_selection(self):
        index = self.list.currentIndex()
        if not index.isValid() or index.row() >= len(self.command_model.sorted_commands):
            return None
        item = self.command_model.sorted_commands[index.row()]
        if isinstance(item, _ActionChoice):
            return item.action
        return index.data(Qt.EditRole)


@singleton
class CommandPalette(QDialog):
    def __init__(self, parent=None, shortcut='Ctrl+Shift+P'):
        super().__init__(parent)
        self.setObjectName('CommandPalette')
        self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setFocusPolicy(Qt.StrongFocus)

        set_font_options(self, {'setPointSize': 16})

        self.setMinimumWidth(700)

        self.shortcut = shortcut

        self.action = QAction('Command Palette', self)
        self.action.setShortcut(self.shortcut)
        self.action.triggered.connect(self.palette)

        self.line = QLineEdit()
        # self.line.setStyleSheet("""
        #     QLineEdit {
        #         font-size: 16pt;
        #         border: 1px solid #0074D9;
        #     }
        # """)
        self.command_completer = CommandCompleter(self)

        self.line.textChanged.connect(self.command_completer.update_prefix)
        self.line.returnPressed.connect(self.accept)
        self.command_completer.list.clicked.connect(self.accept)

        with CVBoxLayout(self, margins=(5, 5, 5, 5)) as layout:
            layout.add(self.line)
            layout.add(self.command_completer)

        self.command_completer.close()

        self.installEventFilter(self)
        self.line.installEventFilter(self)
        self.callback = None
        self._pending = None
        self.destroyed.connect(lambda: self._cancel_pending())

    def palette(self):
        window = QApplication.activeWindow() or self.parentWidget()
        origin = QApplication.focusWidget()
        if origin is None and window is not None:
            origin = window.focusWidget() or window
        self.open(cb=self._trigger, choices=list(_action_choices(origin, self.action)))

    @staticmethod
    def _trigger(action):
        # The owner can close or disable its actions while the picker is open.
        if _available(action):
            action.trigger()

    async def pick(self, choices, *, prompt=None, placeholder=None) -> str:
        """Return the selected label. Dismissal cancels the awaiting workflow."""
        return await self._ask(choices=list(choices), prompt=prompt, placeholder=placeholder)

    async def input(self, prompt=None, *, placeholder=None, completer=None, validator=None, mask=None) -> str:
        """Return accepted text, including an empty string. Dismissal raises CancelledError."""
        return await self._ask(prompt=prompt, placeholder=placeholder, completer=completer, validator=validator, mask=mask)

    async def _ask(self, **options):
        answer = asyncio.get_running_loop().create_future()
        try:
            self._open(pending=answer, **options)
            return await answer
        finally:
            # The next question may already own the singleton when this task resumes.
            if self._pending is answer:
                self.dismiss()

    def _cancel_pending(self):
        if self._pending is not None:
            self._pending.cancel()
            self._pending = None

    def _open(
        self,
        cb=None,
        prompt=None,
        placeholder=None,
        choices=None,
        completer=None,
        validator=None,
        mask=None,
        pending=None,
    ):
        self._cancel_pending()
        self._pending = pending
        self.callback = cb
        self.command_completer.reset()
        if choices is not None:
            self.command_completer.open(source=choices)
        else:
            self.command_completer.close()

        self.line.setPlaceholderText(placeholder or '')
        self.line.setCompleter(completer)
        self.line.setValidator(validator)
        self.line.setInputMask(mask or '')
        self.line.setText(prompt or '')
        self.center_on_parent()
        self.show()
        self.activateWindow()
        self.line.setFocus()

    def open(
        self,
        cb=None,
        prompt=None,
        placeholder=None,
        choices=None,
        completer=None,
        validator=None,
        mask=None,
    ):
        QTimer.singleShot(
            0,
            lambda: self._open(cb, prompt, placeholder, choices, completer, validator, mask),
        )

    def accept(self):
        if not self.isVisible() or not self.line.hasAcceptableInput():
            return
        if self.command_completer.active:
            result = self.command_completer.get_selection()
            if result is None:
                return
        else:
            result = self.line.text()

        callback = self.callback
        if self._pending is not None and not self._pending.done():
            self._pending.set_result(result)
        self.dismiss()
        if callback is not None:
            callback(result)

    def hideEvent(self, event):
        self._cancel_pending()
        super().hideEvent(event)

    def dismiss(self):
        self._cancel_pending()
        self.callback = None
        self.line.clear()
        self.line.setPlaceholderText('')
        self.line.setCompleter(None)
        self.line.setValidator(None)
        self.line.setInputMask('')
        self.hide()
        self.command_completer.close()

    def eventFilter(self, source, event):
        if event.type() == QEvent.KeyPress:
            if event.key() in (Qt.Key_Return, Qt.Key_Enter):
                self.accept()
                return True

            if source is not self:
                if self.command_completer.active:
                    if event.key() == Qt.Key_Up:
                        event.accept()
                        self.command_completer.move_selection_up()
                        return True

                    elif event.key() == Qt.Key_Down:
                        event.accept()
                        self.command_completer.move_selection_down()
                        return True

            if event.key() == QtCore.Qt.Key_Escape:
                self.dismiss()
                event.accept()
                return True

        if event.type() == QEvent.WindowDeactivate:
            self.dismiss()
            event.accept()
            return True

        return False

    def center_on_parent(self):
        parent = self.parent()
        if parent is not None:
            r = parent.frameGeometry()
        else:
            screen = QApplication.primaryScreen()
            if screen is None:
                return
            r = screen.availableGeometry()
        rect = QRect(r.x() - (self.width() / 2), r.y(), r.width(), 100)
        self.move(rect.center())
