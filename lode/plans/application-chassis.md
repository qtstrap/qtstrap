---
type: plan
status: active
tags: [plan, application-chassis, panels, sidebar, tabs, statusbar, extraction]
keywords: [application chassis, panel, sidebar, activity bar, tab system, status bar, settings menu, stagehand extraction, vscode layout]
summary: Extract Stagehand's working window chassis — activity bar, sidebar, tab system, status bar, settings menu — into qtstrap primitives so every app doesn't rebuild them.
---

# Plan: Application Chassis

## Context

Every Qt desktop app needs the same window infrastructure: a panel/dock
management system, a sidebar with activity bar, a tab system, a status bar,
a settings menu, and a command palette registration point. Qt gives you
`QMainWindow` and says good luck.

Stagehand has a working first implementation of all of these, built on top
of qtstrap's `BaseMainWindow` and `BaseDockWidget`. The pieces are tested in
production use but entangled with Stagehand-specific concerns (OBS plugins,
device controls, uinput). This plan extracts the reusable chassis into
qtstrap.

Related: [devtools.md](devtools.md) (devtools docks use the same chassis),
[new-utilities.md](new-utilities.md) §1 (`run_on_main` — chassis registration
may need main-thread guards for plugin loading).

---

## 1. What Stagehand has

### Activity bar + sidebar (`components.py`, `main_window.py`)

- `StagehandSidebar` — base class with `name`, `display_name`, `icon_name`.
  Discovery via `__subclasses__()`.
- `SidebarContainer` — `QStackedWidget` that auto-discovers and instantiates
  all sidebar subclasses. Toggle visibility, switch panels by name.
- `create_activity_bar()` — left-side `BaseToolbar` with one icon button per
  discovered panel, toggles the sidebar on click.

### Tab system (`tabs.py`)

- `MainTabWidget` — persistent tabs with drag reorder (`TabBar` subclass),
  context menu (rename, remove, add), save/load to JSON, page registration via
  subclass discovery (`StagehandPage.get_subclasses()`).
- `StagehandPage` — base class with `get_name()`, `label` (LabelEdit for
  rename), serialization hooks (`serialize()` / `deserialize()`).

### Status bar (`main_window.py`)

- `create_statusbar()` — `BaseToolbar` at the bottom with a gear button,
  settings menu, and status bar items.
- `init_statusbar_items()` — registers app-specific status widgets.

### Settings menu (`main_window.py`)

- `init_settings_menu()` — adds standard items (theme, font, about, exit)
  plus app-specific items.

### Dock management (`main_window.py`)

- `BaseDockWidget` subclasses for log monitor, (commented out) devtools,
  device controls. Each declares `_title`, `_starting_area`, `_shortcut`.

### System tray (`main_window.py`)

- Tray icon, minimize-to-tray action, update notifications.

---

## 2. Extraction targets

### `Panel` base class

```python
class Panel(QWidget):
    """Base class for sidebar panels. Subclasses define:
        name: unique identifier (used for lookup)
        display_name: human-readable name (shown in tooltip)
        icon_name: qtawesome icon name (shown in activity bar)
    Registration is automatic via __init_subclass__ — subclassing Panel is
    the registration. No decorator, no manifest, no __subclasses__() walk.
    """
    _registry: dict[str, type['Panel']] = {}

    name = ''
    display_name = ''
    icon_name = ''

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if not getattr(cls, 'name', ''):
            raise TypeError(f'{cls.__name__} must define a name')
        if cls.name in Panel._registry:
            raise TypeError(f'{cls.__name__} duplicates panel name {cls.name!r}')
        Panel._registry[cls.name] = cls
```

Replaces `StagehandSidebar`. Registration is automatic, validated, and
deduplicated at class definition time. Import errors (missing `name`,
duplicate names) surface immediately instead of at runtime when the sidebar
tries to instantiate a panel and gets a confusing failure.

### `Sidebar` container

```python
class Sidebar(QWidget):
    """Manages all sidebar panels in a QStackedWidget.
    Reads from Panel._registry. Toggle via activity bar.
    Persists which panel is visible and whether sidebar is shown.
    """
    def __init__(self, parent=None): ...
    def show_panel(self, name: str): ...
    def toggle_panel(self, name: str) -> bool: ...
    def register_panel(self, panel: type[Panel]): ...  # explicit registration
```

Replaces `SidebarContainer`. Reads from `Panel._registry` instead of
`__subclasses__()`. Explicit `register_panel()` available for apps that
need dynamic registration (e.g. plugin loading at runtime).

### Sidebar: custom, not QDockWidget

Sidebars are custom `QStackedWidget` containers, not `QDockWidget`s. VSCode
sidebars are fixed to their side — not draggable, floatable, or relocatable.
Locking down a `QDockWidget` with `NoDockWidgetFeatures` would just rebuild
a plain widget with extra steps. The custom sidebar gives exact behavior
with less code and full QSS styling control.

`QDockWidget` stays for peripheral docks (log monitor, devtools, scene tree)
which *should* be draggable and floatable. Three mechanisms for three roles:

- **Sidebar** (left/right) — custom `QStackedWidget`, toggled by activity bar
- **Docks** (peripheral) — `QDockWidget`, auto-discovered via `DockRegistry`
- **TabPanel** (main content) — `QTabWidget`, pages auto-discovered

A secondary sidebar (right side) uses the same `Sidebar` class mirrored.

### Settings as a widget

Settings are presented as a widget that can be a dock, a tab, or an overlay
— same pattern as the log monitor (`LogMonitorWidget` can be a dock or an
overlay). The content is the contribution; the presentation is the app's
choice.

Implemented: `SettingsEditor` in `qtstrap.extras.settings_model` is a plain
widget. Call `editor.add('Network', model)` per section. Fields with defaults
produce text controls (str, float, unbounded int), bounded integer spin boxes,
checkboxes or Literal choices. Search includes titles, names and descriptions.
`@action` on the row, group and editor gives scoped reset via the ordinary
palette; group/all resets include filtered-out rows. Edits validate and save
on assignment. Call `editor.refresh()` after external changes to the model.
See the gallery Settings page and `test/test_settings_editor.py`. Activity bar
popup/tab routing is still up to the app.

One proposed follow-up for automatic synchronization is making `SettingsModel` a `QObject` with a `changed = Signal(str,
object)` (field name, new value) so widgets can react to live setting
changes. This is a separate task with its own edge cases (init ordering,
signal suppression during load, pydantic + QObject MRO) — not part of the
initial chassis implementation.

### `ActivityBar`

```python
class ActivityBar(BaseToolbar):
    """Left-side icon strip. Auto-populates from Sidebar's registered panels.
    Click toggles the corresponding sidebar panel.
    """
    def __init__(self, parent, sidebar: Sidebar): ...
```

Replaces `create_activity_bar()`. No more manual button creation in
`MainWindow.__init__`.

### `TabBar` / `TabSystem`

```python
class Page(QWidget):
    """Base class for tab pages with serialization.
    Registration is automatic via __init_subclass__.
    """
    _registry: dict[str, type['Page']] = {}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if not getattr(cls, 'page_type', ''):
            raise TypeError(f'{cls.__name__} must define a page_type')
        if cls.page_type in Page._registry:
            raise TypeError(f'{cls.__name__} duplicates page type {cls.page_type!r}')
        Page._registry[cls.page_type] = cls

    page_type = ''
    def get_name(self) -> str: ...
    def serialize(self) -> dict: ...
    def deserialize(self, data: dict): ...

class TabSystem(QTabWidget):
    """Persistent tabs with drag reorder, context menu, save/load.
    Reads from Page._registry.
    """
    def create_page(self, page_type: str = None): ...
    def add(self, page: Page): ...
    def save(self): ...
    def load(self): ...
```

Replaces `MainTabWidget` + `TabBar` + `StagehandPage`. The drag/reorder,
context menu, and save/load logic is Stagehand-agnostic — it operates on
the `Page` interface, not on Stagehand's action system.

### SplitCanvas — implemented, opt-in

`from qtstrap.chassis import SplitCanvas` for a single-window split editor.
`TabPanel` remains the standalone one-strip primitive. The split canvas owns
only gestures starting on its tab bars; content widgets keep their own drag
handlers. No floating windows, cross-canvas transfer or arbitrary docking.

The live Qt tree is the layout: binary QSplitters with TabPanel leaves.
Drag to a strip to insert, center to append, edge to split; Escape cancels.
Moving reparents the same widget without calling its removal hook. Closing
or moving the last tab out of a group promotes its sibling; one empty root
stays usable. `add` and `create_page` use `active_panel`; for explicit
placement call `move_page(page, target_panel, 'right')`. `panels` returns
leaves in layout order. `TabPanel.pages` is a snapshot of Qt's order.

Call `load()` on an empty canvas and `save()` on shutdown to capture final
splitter sizes and selection. Use a distinct `name` per workspace. A single
leaf reads existing TabPanel JSON. Only registered Pages persist; ordinary
widgets can move but have no restore factory. See `gallery/main.py` and
`test/test_split_canvas.py` for real tab gestures and round trips.

### Page actions — implemented independently of command palette registration

`@action`, `@action(shortcut='Ctrl+I')`, or `@action('Edit Name', ...)`
marks an ordinary method. `Page` installs during `super().__init__()`;
other QWidgets can call `install_actions(self)`. `action_for(self.edit_name)`
returns the native QAction. Qt owns dispatch (`WidgetWithChildrenShortcut`
by default); overlapping ancestor shortcuts still have Qt's ambiguity rules.
No keymap or global registration is required.

`action_menu(widget)` lazily creates one widget-owned QMenu and mirrors native
`actions()` via ActionAdded/ActionRemoved. `SplitCanvas.activePageChanged`
emits the active widget or None. The gallery's permanent Page entry switches
with `setMenu`, preserving per-instance state. See `widgets/actions.py` and
`test/test_actions.py` for inheritance, live membership and destruction.

### `StatusBar` — IMPLEMENTED

```python
class StatusBar(BaseToolbar):
    """Status bar with left and right zones.
    Left zone: status items (connection, sync, etc.)
    Right zone: actions (notifications, etc.)
    """
    def __init__(self, parent, name='status_bar'): ...
    def add_item(self, widget: QWidget, side='left'): ...
    def add_action(self, text: str, callback, side='right'): ...
    def get_item(self, name: str) -> QWidget: ...
```

Replaces `create_statusbar()` + `init_statusbar_items()`. The settings
button does NOT live here — it's in the activity bar. The status bar is
purely status items (left) and actions (right), separated by a spacer.

Left/right zones use inner `QHBoxLayout` containers with zero margins
and 4px spacing, not positional insertion into `QToolBar`. This avoids
`QToolBar.insertWidget`'s `(QAction, QWidget)` signature and gives free
add/remove without index math.

### `StatusBarItem` — two registration patterns

**Auto-discovered singleton** (subsystem-owned, global status):
Subclass `StatusBarItem` + decorate with `@singleton`. The subsystem
owns the instance and updates it directly. The status bar auto-discovers
the class, finds the singleton wrapper via `cls._singleton_wrapper`, and
`addWidget` re-parents the existing instance for display. The subsystem
never needs a framework handle — it already has the reference.

**Manual non-singleton** (window-specific status):
Don't subclass `StatusBarItem`. Create the widget with context
(`SelectionStatus(file_list)`), call `bar.add_item(widget, side='left')`,
hold your own reference. Two windows get two independent instances.

`StatusBarItem` class attributes:
- `name` — unique identifier (required, enforced by `__init_subclass__`)
- `side` — `'left'` (default) or `'right'`; auto-discovery respects it

`StatusBar.get_item(name)` recovers an auto-discovered item by name.

The singleton pattern is proven in Stagehand (`ObsStatusWidget`,
`GodotStatusWidget`, `HttpServerStatusWidget` are all `@singleton`).
It breaks multi-window (two status bars fight over one instance), but
singleton items are inherently global — the multi-window case is for
window-specific items, which use manual `add_item()` instead.

### `SettingsMenu`

The settings menu is accessed via the activity bar's settings button, not
the status bar. Standard items (theme, font, about, exit) are built in;
app-specific items are additive via `add_action()`.

### Notification / toast system

A lightweight, app-agnostic toast/notification queue. Notifications stack
in a corner (above the status bar's right zone or top-right), auto-dismiss
after a timeout, and are clickable. Registered via a simple API:

```python
NotificationCenter.notify(title, message, timeout=5000, callback=None)
```

App-agnostic — the notification system doesn't know or care what the
notifications are about. Just a queue of `(title, message, timeout, callback)`
tuples rendered as floating widgets.

### Injection: every component is replaceable

Every chassis component is injectable. An app developer can pass their own
implementation to the window without subclassing the chassis:

```python
class MainWindow(BaseMainWindow):
    def __init__(self):
        self.sidebar = MyCustomSidebar(self)      # duck-conforming replacement
        self.activity_bar = ActivityBar(self, self.sidebar)
        self.tabs = MyTabSystem(self)
        self.status_bar = MyStatusBar(self)
```

The containers don't check `isinstance(widget, Sidebar)` — they check for
the interface they need. `ActivityBar` needs something with
`toggle_panel(name)` and `show_panel(name)`. `TabSystem` needs something
with `add(page)` and `create_page(type)`. Duck typing, not inheritance.

An app can build a completely custom sidebar that doesn't inherit from
`Sidebar` at all — as long as it has `show_panel` and `toggle_panel`, the
activity bar works with it. Same for every other component. This is the
same "interfaces, not inheritance" rule from the continuous granularity
principle, applied at the container level.

### `DockRegistry`

```python
class DockRegistry:
    """Central registry for dock widgets.
    Docks register via __init_subclass__ on BaseDockWidget or explicit registration.
    MainWindow can auto-instantiate all registered docks.
    """
    def register(self, dock: type[BaseDockWidget]): ...
    def instantiate_all(self, parent: QMainWindow) -> dict[str, BaseDockWidget]: ...
```

Replaces manual `self.log_monitor = LogMonitorDockWidget(self)` in
`MainWindow.__init__`. Docks that need deferred instantiation or conditional
visibility can be registered with a factory.

### `CommandRegistry`

```python
class CommandRegistry:
    """Central registry for command palette commands.
    Any object can register commands. The command palette reads from here.
    """
    def register(self, command: Command): ...
    def register_all(self, obj: QObject): ...  # reads obj.commands attribute
    def get_commands(self) -> list[Command]: ...
```

Replaces the scattered `self.commands = [Command(...)]` pattern. Each chassis
component (panels, docks, pages) can register its own commands via
`register_all(self)` and they all appear in the command palette automatically.

### `SystemTray`

```python
class SystemTray(QObject):
    """System tray icon with minimize-to-tray and notification support.
    """
    def __init__(self, parent, icon=None): ...
    def set_menu(self, actions: list): ...
    def notify(self, title: str, message: str): ...
    def set_minimize_to_tray(self, enabled: bool): ...
```

Replaces the hand-rolled tray setup in `MainWindow.__init__`. The minimize-to-
tray behavior uses a `PersistentCheckableAction` for its toggle.

### `ShortcutManager`

```python
class ShortcutManager:
    """Registers and manages QShortcuts on a widget.
    Shortcuts can be registered by name and looked up later.
    """
    def register(self, name: str, sequence: str, callback, widget=None): ...
    def get(self, name: str) -> QShortcut: ...
    def register_tab_shortcuts(self, tab_system, count=10): ...
```

Replaces the manual `for i in range(10): QShortcut(...)` loop. Standard
shortcut sets (tab switching, panel toggling) are built-in helpers.

## 3. Composition

The goal: a `MainWindow` that assembles the chassis from primitives instead
of building each piece by hand.

### Before (Stagehand today)

```python
class MainWindow(BaseMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent=parent)
        self.font_menu = FontSizeMenu(self)
        self.theme_menu = ThemeMenu(self)
        self.log_monitor = LogMonitorDockWidget(self)
        self.command_palette = CommandPalette(self)
        self.tabs = MainTabWidget()
        self.sidebar = SidebarContainer(self)
        self.create_activity_bar()
        self.create_statusbar()
        self.init_statusbar_items()
        self.init_settings_menu()
        self.init_tray_stuff()
        # ... 60 more lines of wiring
```

### After (with chassis primitives)

```python
class MainWindow(BaseMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent=parent)
        
        self.sidebar = Sidebar(self)
        self.activity_bar = ActivityBar(self, self.sidebar)
        self.tabs = TabSystem(self)
        self.status_bar = StatusBar(self)
        self.settings_menu = self.status_bar.settings_menu
        
        self.log_monitor = LogMonitorDockWidget(self)
        self.command_palette = CommandPalette(self)
        
        # Register custom items
        self.status_bar.add_item(MyStatusWidget())
        self.settings_menu.add_action('Check for Updates', self.check_updates)
```

The chassis handles discovery, wiring, persistence, and standard items.
The app code declares what it needs, not how to build it.

---

## 4. What stays app-specific

- **Panel contents** — each panel's widgets and logic are the app's business
- **Page types** — `ActionsPage`, `GodotPage`, etc. are Stagehand-specific
- **Dock contents** — `LogMonitorDockWidget` is qtstrap; `DeviceControlsDockWidget`
  is Stagehand
- **Status bar items** — OBS status, Godot status, etc. are Stagehand-specific
- **Settings menu items** — uinput setup, app updater are Stagehand-specific
- **Tray behavior** — minimize-to-tray policy is app-specific
- **Command palette commands** — app-specific registrations

The chassis provides the *slots*. The app fills them.

### The contribution IS the widget

Inspired by Stagehand's `StagehandStatusBarItem(QWidget): pass` — the only
requirement for contributing a status bar item is "be a QWidget subclass of
the marker class." No JSON manifest, no callback registration, no data
structure the framework interprets. You write a QWidget, it shows up.

Every chassis component follows this principle:
- **StatusBar** — subclass the marker, your widget appears in the status bar
- **Panel** — subclass `Panel`, your widget appears in the sidebar
- **Page** — subclass `Page`, your widget appears in the tab system
- **Dock** — subclass `BaseDockWidget`, your widget appears as a dock

This is a deliberate rebellion against the VSCode extension API, where the
framework owns the entire presentation layer and contributions are data
structures or narrow callback handlers. qtstrap chassis is the opposite: the
widget is the contribution, the framework provides the slot.

### Required vs. optional

Required attributes are enforced at class definition time via
`__init_subclass__` (missing `name`, missing `page_type`, duplicates). These
are the minimal requirements for the chassis to do its job — a panel needs
a name so the sidebar can address it, a page needs a type so the tab system
can save/load it.

Everything else is optional and degrades gracefully:
- `icon_name` missing → Panel shows with a default icon
- `display_name` missing → Panel uses `name` as display name
- `serialize()` missing → Page can't be persisted, works for the session
- `_shortcut` missing → Dock has no keyboard shortcut
- No `Panel` subclasses → Sidebar is empty, no error
- No `StatusBarItem` subclasses → StatusBar has just the standard items
- No `Page` subclasses → TabSystem starts with no tabs

The rule: helper features MUST be optional and degrade gracefully. A missing
attribute or method never crashes the chassis — it just means that feature
isn't available for that contribution.
---

## 5. Implementation order

1. ✅ **`Panel` + `Sidebar`** — `__init_subclass__` registration, validated.
2. ✅ **`ActivityBar`** — auto-populates from Sidebar.
3. ✅ **`StatusBar`** — inner-container left/right zones, `StatusBarItem`
   auto-discovery with `side` attribute, `get_item()`, singleton-aware.
4. ✅ **`Page` + `TabPanel`** — `__init_subclass__` registration, save/load.
5. ☐ **`DockRegistry`** — central dock registration, auto-instantiation.
6. ☐ **`CommandRegistry`** — central command registration, auto-collection
   from chassis components.
7. ☐ **`SystemTray`** — tray icon, minimize-to-tray, notifications.
8. ☐ **`ShortcutManager`** — shortcut registration, standard shortcut sets.
9. ✅ **Integration test** — `test/test_chassis.py` (21 tests). Gallery app
   (`gallery/main.py`) exercises all implemented chassis primitives.
10. ☐ **Migrate Stagehand** — replace `SidebarContainer`,
    `create_activity_bar()`, `MainTabWidget`, `create_statusbar()`, manual
    dock wiring, manual shortcut loops, `self.commands` lists.
11. ✅ **Documentation** — gallery app is the living example.