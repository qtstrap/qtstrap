# QtStrap: Qt application bootstrapping framework


[![license](https://img.shields.io/pypi/l/qtstrap.svg)](./LICENSE)
[![pypi version](https://img.shields.io/pypi/v/qtstrap.svg)](https://pypi.org/project/qtstrap/)
[![PyPI status](https://img.shields.io/pypi/status/qtstrap.svg)](https://github.com/qtstrap/qtstrap)

![Dragging tabs into three panes and back into one with SplitCanvas in the Qtstrap gallery](https://raw.githubusercontent.com/qtstrap/qtstrap/master/docs/split-canvas.gif)

Qt is excellent, but it's also enormous. There's a lot of topics, and many of them have hidden gotchas. PySide and PyQt are also excellent, letting us leverage the powerful Qt libraries from up in the clouds in PythonLand, but this arrangement has its own gotchas.

The goal of qtstrap is to get your applications up and running quickly, so you can focus on your problem instead of on Qt's idiosyncracies.

# Features

More complete docs are available at [docs.qtstrap.dev](https://docs.qtstrap.dev).

* `qtstrap` command line tool to bootstrap new projects
* `BaseApplication` — one-shot app bootstrap: org/app name, QSettings scoping, portable mode, theme switching, optional async runtime (`ASYNC=True` installs a qasync event loop)
* `BaseMainWindow` — automatic window geometry/state save+restore
* **Chassis** — VSCode-style window primitives: `Panel`, `Sidebar`, `ActivityBar`, `TabPanel`, `StatusBar` with left/right zones and singleton-aware item discovery
* **Context layouts** — define UIs as nested `with` blocks (`CVBoxLayout`, `CHBoxLayout`, `CGridLayout`, `CFormLayout`, `CSplitter`, `CScrollArea`), with persistent variants that save splitter/scroll state
* **Async runtime** — vendored promisio promise layer (`Promise`, `promisify`, `run`) plus Qt-specific helpers (`wait_for_signal`, `owned_by`); signals are awaitable, dialogs can be `await`ed
* **Persistent widgets** — widgets that save/restore their own state via `QSettings`
* **Themes** — semantic palette derivation, light/dark palettes, runtime theme switching via `extras.style`
* `CMenu` — context-menu builder using the same `with`-block pattern as the layouts
* crossplatform Makefile with useful development commands
* preconfigured build system using PyInstaller and InnoSetup

# Quick start

```sh
$ mkdir test && cd test
$ python3 -m venv .venv
$ source .venv/bin/activate
$ python3 -m pip install qtstrap PySide6
$ qtstrap init
```

The init script will prompt for your application's name and publisher (probably you), then generate an application skeleton.

Test that everything installed properly:

```sh
$ python3 app/main.py
```

You should see a starter window:

![screenshot](docs/screenshot1.png)

# What's in the box

## Application chassis

VSCode-style window scaffolding, ready to use out of `qtstrap.chassis`.

- `Panel`, `Sidebar` — dockable containers
- `ActivityBar` — left-edge icon strip
- `TabPanel` — tab container with `Page` base class (`__init_subclass__` registration, serialization)
- `StatusBar` — with left/right zones, `StatusBarItem` auto-discovery (including singleton classes), and direct lookup via `get_item()`

## Context layouts

Define widget hierarchies as nested `with` blocks; indentation is the structure.

```python
from qtstrap import *

with CVBoxLayout(self) as layout:
    layout.add(QLabel('Hello'))
    with layout.scroll() as scroll:
        scroll.add(QLabel('Inside a scroll area'))
```

Available: `CVBoxLayout`, `CHBoxLayout`, `CGridLayout`, `CFormLayout`, `CSplitter`, `PersistentCSplitter`, `CScrollArea`, `PersistentCScrollArea`.

## Custom widgets

- `LabelEdit`
- `HLine` and `VLine`
- `LinkLabel`
- `Toggle` / `AnimatedToggle` (and `Persistent*` versions)
- Buttons: `StateButton`, `IconToggleButton`, `ConfirmToggleButton`, `MenuButton`, `ColorPickerButton`
- `BaseToolbar`, `BaseDockWidget`
- `CMenu` — context-menu builder
- `AwaitableDialog` — base class for dialogs you can `await`

## Persistent widgets

Save and restore their own state via `QSettings`. Rapid prototyping of saved user data without wiring up signals yourself.

- `PersistentCheckableAction`
- `PersistentCheckBox`, `PersistentToggle`, `PersistentAnimatedToggle`
- `PersistentComboBox`
- `PersistentLineEdit`, `PersistentTextEdit`, `PersistentPlainTextEdit`
- `PersistentListWidget`, `PersistentTreeWidget`
- `PersistentTabWidget`, `PersistentCSplitter`, `PersistentCScrollArea`

## SettingsModel

A dataclass-backed settings layer — declare fields, get attribute access plus change notifications, auto-persisted to `QSettings`. Replaces ad-hoc `QSettings().value(...)` calls scattered through the app.

## Async runtime

opt-in via `BaseApplication`:

```python
class App(BaseApplication):
    ASYNC = True          # or 'qasync'
```

- Installs a qasync `QEventLoop` under the hood
- Vendored promisio: `Promise`, `promisify`, `Promise.all/any/race/all_settled`, `run`
- Qt helpers in `qtstrap.extras.promise`: `wait_for_signal` (await a signal one-shot), `owned_by` (cancel a promise when its `QObject` is destroyed)
- `AwaitableDialog` for modal dialogs you `await` instead of `.exec_()`

## Themes

- `extras.style.colors`, `extras.style.qcolors`
- `extras.style.darkPalette`
- `extras.style.apply_theme` — runtime theme switching

## Command palette

`extras.command_palette.CommandPalette` — VSCode/Sublime-style `Ctrl+Shift+P` command palette with frecency-based ranking.

## Logging extras

`extras.log_monitor` — log to a local SQLite database, plus viewer widgets (`LogWidget`, `LogTableView`, `LogFilterControls`) for browsing captured logs in-app.

## Code editor

`extras.code_editor.CodeEditor` — `QPlainTextEdit`-based editor with line numbers and Python syntax highlighting.

## Developers extras

`extras.devtools` — in-app debugging aids (scene tree, inspection helpers).

## Utility classes and functions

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

# Dependencies

* Python 3.10+
* One of: PySide6, PySide2, PyQt6, PyQt5
* Make (optional, but recommended)

# Installation

```sh
pip install qtstrap
```

# Contributing

Contributions are always welcome. Feel free to [open an issue](https://github.com/qtstrap/qtstrap/issues/new)
or [start a discussion](https://github.com/qtstrap/qtstrap/discussions/new) on GitHub.
