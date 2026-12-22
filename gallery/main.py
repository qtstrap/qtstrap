"""qtstrap Gallery — a living example app exercising the full framework.

This app showcases:
  - Application chassis: Panel, Sidebar, ActivityBar, StatusBar, SplitCanvas, Page
  - Context layouts: CVBoxLayout, CHBoxLayout, CFormLayout, CGridLayout
  - Persistent widgets: PersistentLineEdit, PersistentCheckBox, PersistentComboBox
  - SettingsModel: typed settings with QSettings persistence
  - Command palette: command mode + option picker mode
  - AwaitableDialog: the NiceGUI-style await pattern
  - Code editor (if available)
  - Log monitor (if available)
  - Async support: ASYNC=True with qasync + promisio
"""
from qtstrap import *
from qtstrap.widgets.context_menu import CMenu
from qtstrap.chassis import Panel, Sidebar, ActivityBar, StatusBar, StatusBarItem, Page, SplitCanvas
from qtstrap.extras.settings_model import SettingsEditor, SettingsModel
from qtstrap.extras.style import theme_family, theme_names
from qtstrap.extras.devtools import SceneTreeDockWidget
from qtstrap.extras.command_palette import CommandPalette, Command

from typing import Literal
from pydantic import ConfigDict, Field
import qtawesome as qta
import time
import asyncio


class AppInfo(BaseAppInfo):
    NAME = 'qtstrap Gallery'
    VERSION = '0.1.0'
    PUBLISHER = 'qtstrap'
    ICON_PATH = ''


# --- Settings Model ---


class GallerySettings(SettingsModel):
    host: str = 'localhost'
    port: str = '8080'
    auto_connect: bool = False
    theme: str = 'dark'

    model_config = ConfigDict(prefix='gallery/settings', validate_assignment=True)


settings = GallerySettings()


# --- Sidebar Panels ---


class ExplorerPanel(Panel):
    name = 'explorer'
    display_name = 'Explorer'
    icon_name = 'ph.folder-simple'

    def __init__(self, parent=None):
        super().__init__(parent=parent)

        tree = QTreeWidget()
        tree.setHeaderHidden(True)
        for section in ['Pages', 'Settings', 'Resources']:
            item = QTreeWidgetItem([section])
            tree.addTopLevelItem(item)

        with CVBoxLayout(self, margins=0) as layout:
            layout.add(tree)


class SearchPanel(Panel):
    name = 'search'
    display_name = 'Search'
    icon_name = 'ph.magnifying-glass'

    def __init__(self, parent=None):
        super().__init__(parent=parent)

        self.input = QLineEdit(placeholderText='Search...')
        self.results = QListWidget()

        self.input.textChanged.connect(self._search)

        with CVBoxLayout(self, margins=0) as layout:
            layout.add(self.input)
            layout.add(self.results)

    def _search(self, text):
        self.results.clear()
        if not text:
            return
        # Search registered pages and commands
        from qtstrap.chassis.tab_panel import Page
        from qtstrap.extras.command_palette import CommandRegistry
        for name in Page._registry:
            if text.lower() in name.lower():
                self.results.addItem(f'Page: {name}')
        for cmd in CommandRegistry().commands if hasattr(CommandRegistry, 'commands') else []:
            if text.lower() in cmd.text().lower():
                self.results.addItem(f'Command: {cmd.text()}')


# --- Tab Pages ---


class NetworkSettings(SettingsModel):
    model_config = ConfigDict(prefix='gallery/network')
    host: str = Field('localhost', min_length=1, description='Server hostname or IP address')
    port: int = Field(8080, ge=1, le=65535)
    auto_connect: bool = True
    protocol: Literal['TCP', 'UDP'] = 'TCP'


class AppearanceSettings(SettingsModel):
    model_config = ConfigDict(prefix='gallery/appearance')
    density: Literal['Compact', 'Comfortable', 'Spacious'] = 'Comfortable'
    show_labels: bool = True
    font_size: int = Field(10, ge=6, le=48, title='Font size (pt)')

    def __setattr__(self, name, value):
        super().__setattr__(name, value)
        if name == 'font_size':
            App().apply_font()


class SettingsPage(Page):
    page_type = 'settings'
    page_name = 'Settings'

    def __init__(self, parent=None):
        super().__init__(parent=parent)
        self.editor = SettingsEditor()
        self.editor.add('Network', NetworkSettings())
        self.editor.add('Appearance', App().appearance)
        self.theme = QComboBox()
        for key, label in theme_names().items():
            self.theme.addItem(label, key)
        self.theme.activated.connect(lambda index: App().change_theme(self.theme.itemData(index)))
        self.family = QFontComboBox()
        self.family.setEditable(False)
        self.family.activated.connect(lambda index: App().choose_font(self.family.itemText(index)))
        App().theme_changed.connect(self._sync_appearance)
        App().fontChanged.connect(self._sync_appearance)
        self._sync_appearance()
        with CVBoxLayout(self) as layout:
            layout.add(QLabel('Focus Port and search for “reset” with Ctrl+Shift+P.'))
            with layout.hbox() as row:
                row.add(QLabel('Theme'))
                row.add(self.theme, 1)
                row.add(QLabel('Font'))
                row.add(self.family, 1)
                row.add(QPushButton('Use defaults', clicked=App().reset_appearance))
            layout.add(self.editor)
        self.setFocusProxy(self.editor)

    def _sync_appearance(self):
        self.theme.setCurrentIndex(self.theme.findData(OPTIONS.theme))
        self.family.setCurrentFont(App().font())
        self.editor.sections['Appearance'].rows['font_size'].refresh()


class WelcomePage(Page):
    page_type = 'welcome'
    page_name = 'Welcome'

    def __init__(self, parent=None):
        super().__init__(parent=parent)

        title = QLabel('qtstrap Gallery')
        title.setStyleSheet('font-size: 24px; font-weight: bold;')

        desc = QLabel(
            'This app demonstrates the qtstrap framework features.\n'
            'Use the activity bar on the left to toggle panels.\n'
            'Press Ctrl+Shift+P inside a page to search its actions and gallery commands.\n'
            'Drag a tab to an edge to split, the center to join, or a tab strip to reorder.\n'
            'Right-click a tab to add pages. Esc cancels a drag.\n'
            'Open the Page menu, then switch tabs. Each page keeps its own actions.'
        )
        desc.setWordWrap(True)
        self.instructions = desc
        toggle = QToolButton()
        toggle.setToolButtonStyle(Qt.ToolButtonTextOnly)
        toggle.setDefaultAction(action_for(self.show_instructions))

        with CVBoxLayout(self) as layout:
            with layout.hbox(align='center'):
                layout.add(title)
            layout.add(HLine())
            layout.add(toggle)
            layout.add(desc)
            layout.addStretch()

    @action(checkable=True, checked=True, shortcut='Ctrl+I')
    def show_instructions(self, checked):
        self.instructions.setVisible(checked)

    @action
    def copy_instructions(self):
        App().clipboard().setText(self.instructions.text())


class WidgetsPage(Page):
    page_type = 'widgets'
    page_name = 'Widgets'

    def __init__(self, parent=None):
        super().__init__(parent=parent)

        with CVBoxLayout(self) as layout:
            layout.add(QLabel('<b>Persistent Widgets</b>'))

            with CFormLayout(layout.add(QWidget())) as form:
                name = PersistentLineEdit('gallery/name', placeholderText='your name')
                self.name_edit = name
                self.setFocusProxy(name)
                self._update_clear_action(name.text())
                name.textChanged.connect(self._update_clear_action)
                role = PersistentComboBox('gallery/role', items=['Operator', 'Engineer', 'Researcher'])
                remember = PersistentCheckBox('gallery/remember')
                remember.setText('remember me')
                form.addRow('Name:', name)
                form.addRow('Role:', role)
                form.addRow('', remember)

            layout.add(HLine())

            layout.add(QLabel('<b>Custom Widgets</b>'))

            with CGridLayout(layout.add(QWidget())) as grid:
                play_btn = StateButton(icons=[qta.icon('fa5s.play'), qta.icon('fa5s.pause')])
                auto_toggle = AnimatedToggle()

                grid.addWidget(QLabel('Playback:'), 0, 0)
                grid.addWidget(play_btn, 0, 1)
                grid.addWidget(QLabel('Auto-run:'), 1, 0)
                grid.addWidget(auto_toggle, 1, 1)

            layout.add(HLine())

            layout.add(QLabel('<b>Model-bound Widgets</b>'))

            with CFormLayout(layout.add(QWidget())) as form:
                host_input = PersistentLineEdit('host', model=settings)
                port_input = PersistentLineEdit('port', model=settings)
                auto_check = PersistentCheckBox('auto_connect', model=settings)
                form.addRow('Host:', host_input)
                form.addRow('Port:', port_input)
                form.addRow('Auto-connect:', auto_check)

            layout.addStretch()


    def _update_clear_action(self, text):
        action_for(self.clear_name).setEnabled(bool(text))

    @action('Edit Name', shortcut='Ctrl+I')
    def edit_name(self):
        self.name_edit.setFocus()
        self.name_edit.selectAll()

    @action
    def clear_name(self):
        self.name_edit.clear()


class LayoutsPage(Page):
    page_type = 'layouts'
    page_name = 'Layouts'

    def __init__(self, parent=None):
        super().__init__(parent=parent)

        with CVBoxLayout(self) as layout:
            layout.add(QLabel('<b>Context Layouts</b>'))

            with layout.hbox():
                layout.add(QLabel('HBox:'))
                layout.add(QPushButton('A'))
                layout.add(QPushButton('B'))
                layout.add(QPushButton('C'))

            with layout.vbox():
                layout.add(QLabel('VBox:'))
                layout.add(QPushButton('One'))
                layout.add(QPushButton('Two'))

            layout.add(HLine())

            layout.add(QLabel('<b>Splitter</b>'))
            with layout.split('gallery_splitter_demo') as splitter:
                self.splitter = splitter()
                splitter.add(QLabel('Left panel'))
                splitter.add(QLabel('Right panel'))

            layout.add(HLine())

            layout.add(QLabel('<b>Scroll Area</b>'))
            with layout.scroll('gallery_scroll_demo') as scroll:
                for i in range(20):
                    scroll.add(QLabel(f'Item {i}: This is a scrollable list item.'))

            layout.addStretch()


    @action
    def balance_splitter(self):
        self.splitter.setSizes([1000, 1000])

    @action('Vertical Split', checkable=True)
    def vertical_split(self, checked):
        self.splitter.setOrientation(Qt.Vertical if checked else Qt.Horizontal)


class AsyncPage(Page):
    page_type = 'async'
    page_name = 'Async Demo'

    def __init__(self, parent=None):
        super().__init__(parent=parent)

        self.label = QLabel('Ready')
        self.start_btn = QPushButton('Start async task')
        self.start_btn.clicked.connect(self._start)

        self.dialog_btn = QPushButton('Open awaitable dialog')
        self.dialog_btn.clicked.connect(self._open_dialog)

        with CVBoxLayout(self) as layout:
            with layout.hbox():
                layout.add(self.start_btn)
                layout.add(self.dialog_btn)
            layout.add(self.label)
            layout.addStretch()

    @action('Start Async Task')
    def _start(self):
        self.label.setText('Starting...')
        asyncio.create_task(self._run())

    async def _run(self):
        self.label.setText('Running...')
        await asyncio.sleep(2)
        self.label.setText('Done!')

    @action('Open Awaitable Dialog')
    def _open_dialog(self):
        asyncio.create_task(self._dialog_flow())

    async def _dialog_flow(self):
        from qtstrap.widgets.awaitable_dialog import AwaitableDialog
        dialog = AwaitableDialog(self)
        dialog.setWindowTitle('Confirm')
        dialog.resize(300, 150)

        from qtstrap import CVBoxLayout, QPushButton, QLabel
        result_label = QLabel('Do you want to proceed?')
        yes_btn = QPushButton('Yes')
        no_btn = QPushButton('No')

        yes_btn.clicked.connect(lambda: dialog.submit(True))
        no_btn.clicked.connect(lambda: dialog.submit(False))

        with CVBoxLayout(dialog) as layout:
            layout.add(result_label)
            with layout.hbox(align='center'):
                layout.add(yes_btn)
                layout.add(no_btn)

        result = await dialog
        self.label.setText(f'Dialog result: {result}')


# --- Status Bar Items ---


class ConnectionStatus(StatusBarItem):
    name = 'connection'

    def __init__(self, parent=None):
        super().__init__(parent=parent)
        self.label = QLabel('●')
        self.label.setStyleSheet('color: green; font-size: 16px;')

        self.text = QLabel('Connected')

        with CHBoxLayout(self, margins=0) as layout:
            layout.add(self.label)
            layout.add(self.text)

    def contextMenuEvent(self, event):
        with CMenu(self, event) as menu:
            menu.add('Reconnect', lambda: self.text.setText('Reconnecting...'))
            menu.add('Disconnect', lambda: self.text.setText('Disconnected'))
            with menu.submenu('Copy'):
                menu.add('Status', lambda: QApplication.clipboard().setText(self.text.text()))
                menu.add('Label', lambda: QApplication.clipboard().setText(self.label.text()))


class ClockStatus(StatusBarItem):
    name = 'clock'

    def __init__(self, parent=None):
        super().__init__(parent=parent)
        self.label = QLabel('--:--:--')

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(1000)
        self._tick()

        with CHBoxLayout(self, margins=0) as layout:
            layout.add(self.label)

    def contextMenuEvent(self, event):
        with CMenu(self, event) as menu:
            menu.add('Copy time', lambda: QApplication.clipboard().setText(self.label.text()))
            menu.sep()
            menu.add('Stop clock', self.timer.stop)
            menu.add('Start clock', self.timer.start)

    def _tick(self):
        self.label.setText(time.strftime('%H:%M:%S'))


class MemoryStatus(StatusBarItem):
    name = 'memory'
    side = 'right'

    def __init__(self, parent=None):
        super().__init__(parent=parent)
        self.label = QLabel('0 MB')

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(2000)
        self._tick()

        with CHBoxLayout(self, margins=0) as layout:
            layout.add(self.label)

    def contextMenuEvent(self, event):
        with CMenu(self, event) as menu:
            menu.add('Refresh', self._tick)
            menu.add('Copy', lambda: QApplication.clipboard().setText(self.label.text()))

    def _tick(self):
        try:
            with open('/proc/self/status') as status:
                mem = next((line.split(':')[1].strip() for line in status if line.startswith('VmRSS:')), '? MB')
        except OSError:
            self.timer.stop()
            mem = '? MB'
        self.label.setText(mem)

# --- Main Window ---


class GalleryWindow(BaseMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent=parent)

        self.setWindowTitle('qtstrap Gallery')

        # Chassis components
        self.sidebar = Sidebar(self, side='left')
        self.activity_bar = ActivityBar(self, self.sidebar, settings_icon='ph.gear-six', icon_scale=0.6)
        self.tabs = SplitCanvas(self)
        App().aboutToQuit.connect(self.tabs.save)
        self.status_bar = StatusBar(self)

        self.devtools = SceneTreeDockWidget(self)
        self.activity_bar.settings_menu.addAction(self.devtools.toggleViewAction())
        self.activity_bar.settings_menu.addSeparator()

        # Theme actions in settings menu
        for key, label in theme_names().items():
            self.activity_bar.add_settings_action(f'{label} Theme', lambda checked=False, name=key: App().change_theme(name))
        self.activity_bar.settings_menu.addSeparator()
        self.activity_bar.add_settings_action('Quit', self.close, 'Ctrl+Q')

        # Command palette
        self.command_palette = CommandPalette(self)
        self.addAction(self.command_palette.action)

        self.commands = [
            Command('Gallery: Add Welcome Page', triggered=lambda: self.tabs.create_page('welcome')),
            Command('Gallery: Add Widgets Page', triggered=lambda: self.tabs.create_page('widgets')),
            Command('Gallery: Add Layouts Page', triggered=lambda: self.tabs.create_page('layouts')),
            Command('Gallery: Add Settings Page', triggered=lambda: self.tabs.create_page('settings')),
            Command('Gallery: Add Async Page', triggered=lambda: self.tabs.create_page('async')),
            Command('Gallery: Toggle Theme', triggered=self._toggle_theme),
        ]

        for key, label in theme_names().items():
            self.commands.append(Command(f'Theme: {label}', triggered=lambda checked=False, name=key: App().change_theme(name)))

        self.page_menu = self.menuBar().addAction('&Page')
        self.page_menu.setEnabled(False)
        self.tabs.activePageChanged.connect(self._show_page_menu)

        # Load saved tabs
        self.tabs.load()

        # Start with something to drag on first launch.
        if self.tabs.count() == 0:
            self.tabs.create_page('welcome', 'Welcome')
            self.tabs.create_page('widgets', 'Widgets')
            self.tabs.create_page('layouts', 'Layouts')
            self.tabs.create_page('settings', 'Settings')
            self.tabs.active_panel.setCurrentIndex(0)

        # Layout: activity bar | sidebar | tabs
        with PersistentCSplitter('gallery/main_split', self, margins=0) as splitter:
            splitter.add(self.sidebar)
            splitter.add(self.tabs)

        self.setMinimumSize(800, 600)
        self.show()

    def _show_page_menu(self, page):
        self.page_menu.setMenu(action_menu(page) if page is not None else None)
        self.page_menu.setEnabled(page is not None)

    def _toggle_theme(self):
        current = theme_family(OPTIONS.theme)
        new_theme = 'dark' if current == 'light' else 'light'
        App().change_theme(new_theme)


# --- Application ---


class GalleryApplication(BaseApplication):
    ASYNC = True
    DEFAULT_THEME = 'dark-modern'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.appearance = AppearanceSettings()
        self.apply_font()

    def apply_font(self):
        installed = QFontDatabase.families() if qVersion().startswith('6.') else QFontDatabase().families()
        choices = (QSettings().value('gallery/appearance/font'), 'Berkeley Mono', 'Cascadia Mono')
        family = next((name for name in choices if name in installed), None)
        font = QFont(family) if family else QFontDatabase.systemFont(QFontDatabase.FixedFont)
        font.setPointSize(self.appearance.font_size)
        self.setFont(font)

    def choose_font(self, name):
        QSettings().setValue('gallery/appearance/font', name)
        self.apply_font()

    def reset_appearance(self):
        QSettings().remove('gallery/appearance/font')
        self.appearance.font_size = AppearanceSettings.model_fields['font_size'].default
        self.change_theme(self.DEFAULT_THEME)


def run():
    app = GalleryApplication(app_info=AppInfo)
    window = GalleryWindow()
    app.run()


if __name__ == '__main__':
    run()