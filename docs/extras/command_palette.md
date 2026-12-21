# Command Palette


Like VSCode/Sublime Text, but in your application.


## Features:
- Discover the focused widget's actions and its ancestors' actions up to the window
- Register global `Command`s from anywhere in your application
- Supports qtstrap's global light/dark mode


## Contextual actions

Associate the launcher with the window: `self.addAction(self.command_palette.action)`.
Ctrl+Shift+P captures the focus path before the palette takes focus. No separate
palette registration is needed for `Page` methods marked `@action` or for ordinary
`QAction`s added with `widget.addAction(...)`.

Search includes the page or widget label. Among matches, the closest scope comes
first, then usage and name within that scope. Global commands follow the window.
The same action on two widgets appears once; two actions called Find remain separate.
Checked state and shortcuts are shown alongside the label. Hidden or disabled
actions, separators, submenus and the launcher are omitted. If the selected action
disappears or becomes disabled while the palette is open, accepting won't trigger
another command in its place. Qt still resolves keyboard shortcuts independently.

## As an input method
Call `CommandPalette.open()` to open the palette as a highly configurable input method.

It supports:
- prompt text
- placeholder text
- a list of options
- a completion model
- an input validator
- an input mask

`palette.open(cb=handler, ...)` calls `handler` once with the accepted text or selection. Dismissal doesn't call it.

With a running Qt-integrated asyncio loop, you can ask several questions in sequence:

```py
async def program_device(palette, processors, programmers, serial_validator):
    processor = await palette.pick(processors, placeholder='Processor')
    programmer = await palette.pick(programmers, placeholder='Programmer')
    serial = await palette.input(placeholder='Serial number', validator=serial_validator)
    return processor, programmer, serial
```

`pick` takes an iterable of labels and returns the selected label, not the search text. `input` accepts a Qt `validator`, `mask`, or native `completer`. Both accept `prompt` (initial text) and `placeholder` (hint). Invalid input stays open.

The palette handles one question at a time. Escape, closing the window, losing activation, or replacing an unanswered prompt cancels the await with `asyncio.CancelledError`, so the next step won't run. Cancelling the caller also dismisses its question. An accepted empty string is a valid answer, not cancellation.


Installing the `CommandPalette` and defining `Command`s:


```py
from qtstrap import *
from qtstrap.extras.command_palette import CommandPalette, Command


class MainWindow(BaseMainWindow):
    def __init__(self, parent=None) -> None:
        super().__init__(parent=parent)

        self.command_palette = CommandPalette(self)
        self.addAction(self.command_palette.action)
        
        self.commands = [
            Command('Quit Application', triggered=self.close, shortcut='Ctrl+Q'),
            Command('Theme: Set to Light Mode', triggered=lambda: App().change_theme('light')),
            Command('Theme: Set to Dark Mode', triggered=lambda: App().change_theme('dark')),
        ]
```