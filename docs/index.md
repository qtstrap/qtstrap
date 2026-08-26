# Welcome to qtstrap's documentation

qtstrap is a framework that helps you skip over the boring and tedious parts of developing applications with PySide6/PyQt.

# Features

- `qtstrap` command line tool to bootstrap new projects
- `BaseApplication` — app bootstrap: org/app name, QSettings, portable mode, theme switching, optional async runtime
- Chassis — VSCode-style window primitives (`Panel`, `Sidebar`, `ActivityBar`, `TabPanel`, `StatusBar`)
- Context layouts — nested `with` blocks replace imperative `addWidget` chains
- Async runtime — vendored promisio + qasync event loop; signals and dialogs are awaitable
- Persistent widgets — widgets that save/restore their own state
- `SettingsModel` — dataclass-backed application settings with change signals
- `CMenu` — context-menu builder using the context-manager pattern
- Semantic theming — dark/light palettes, runtime theme switching
- Command palette — `Ctrl+Shift+P`-style command interface
- Cross-platform Makefile with useful development commands
- Preconfigured PyInstaller spec file
- Preconfigured InnoSetup setup compiler script

# Application chassis

VSCode-style window scaffolding from `qtstrap.chassis`:

- `Panel`, `Sidebar`
- `ActivityBar`
- `TabPanel` + `Page` base class (registration via `__init_subclass__`, built-in serialization)
- `StatusBar` with left/right zones, `StatusBarItem` auto-discovery, singleton support, `get_item()` lookup

# Context layouts

Define UIs as nested `with` blocks; the indentation is the structure.

- `CVBoxLayout`, `CHBoxLayout`
- `CGridLayout`, `CFormLayout`
- `CSplitter`, `PersistentCSplitter`
- `CScrollArea`, `PersistentCScrollArea`

# Custom widgets

- `LabelEdit`
- `HLine` and `VLine`
- `LinkLabel`
- `Toggle` / `AnimatedToggle` (and `Persistent*` versions)

## Buttons

- `StateButton`
- `IconToggleButton`
- `ConfirmToggleButton`
- `MenuButton`
- `ColorPickerButton`

## Menus

- `CMenu` — context menus via `with` blocks
- `AwaitableDialog` — dialogs you can `await`

## Persistent widgets (for rapid prototyping of saved data)

- `PersistentCheckableAction`
- `PersistentCheckBox`
- `PersistentComboBox`
- `PersistentLineEdit`
- `PersistentListWidget`
- `PersistentPlainTextEdit`
- `PersistentTabWidget`
- `PersistentTextEdit`
- `PersistentTreeWidget`
- `PersistentCSplitter`, `PersistentCScrollArea`

# Async runtime

- Promisio `Promise` layer (`promisify`, `Promise.all/any/race/all_settled`, `run`)
- qasync event loop, installed by `BaseApplication` when `ASYNC=True`
- `wait_for_signal` — await a Qt signal
- `owned_by` — cancel a promise when its owner `QObject` is destroyed
- `AwaitableDialog` — `dialog.exec_()` becomes `await dialog`

# Settings

- `SettingsModel` — dataclass-backed settings with change signals, auto-persisted to `QSettings`
- `PortableSettings` — redirect settings to a file in the app directory for fully portable builds

# Themes

- `extras.style.colors`, `extras.style.qcolors`
- `extras.style.darkPalette`
- `extras.style.apply_theme`
- `ThemeMenu` — prebuilt settings submenu for theme switching

# qtstrap.extras

- **Command palette** — VSCode/Sublime-style command palette with frecency ranking
- **Log monitor** — log to a local database + in-app viewer widgets
- **Code editor** — QPlainTextEdit-based editor with Python highlighting
- **Devtools** — in-app inspection and debugging aids

# Utility classes and functions

- `Adapter`
- `TimeStamp`
- `StringBuilder`
- `call_later()`

## Decorators

- `@accepts_file_drops`
- `@trace`
- `@singleton`

## Context managers

- `Defer`
- `SignalBlocker`
