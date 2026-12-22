"""Built-in workbench colors. No VS Code installation or extension host required."""
from qtstrap import QColor, QPalette


# Dark+ inherits Dark (Visual Studio). The extension supplies some colors;
# for omitted workbench roles we supply the classic dark UI defaults here.
DARK_PLUS = {
    'foreground': '#CCCCCC',
    'focusBorder': '#007FD4',
    'editor.background': '#1E1E1E',
    'editor.foreground': '#D4D4D4',
    'activityBar.background': '#333333',
    'activityBar.foreground': '#FFFFFF',
    'activityBar.activeBorder': '#FFFFFF',
    'sideBar.background': '#252526',
    'statusBar.background': '#007ACC',
    'statusBar.foreground': '#FFFFFF',
    'statusBar.border': '#007ACC',
    'titleBar.activeBackground': '#3C3C3C',
    'editorGroupHeader.tabsBackground': '#252526',
    'tab.activeBackground': '#1E1E1E',
    'tab.activeForeground': '#FFFFFF',
    'tab.activeBorderTop': '#1E1E1E',
    'tab.inactiveBackground': '#2D2D2D',
    'tab.inactiveForeground': '#AAAAAA',
    'tab.border': '#252526',
    'panel.border': '#454545',
    'input.background': '#3C3C3C',
    'input.foreground': '#CCCCCC',
    'input.border': '#3C3C3C',
    'input.placeholderForeground': '#A6A6A6',
    'button.background': '#0E639C',
    'button.hoverBackground': '#1177BB',
    'button.foreground': '#FFFFFF',
    'menu.background': '#252526',
    'menu.selectionBackground': '#0078D4',
    'list.activeSelectionBackground': '#04395E',
    'list.highlightForeground': '#2AAAFF',
    'quickInput.background': '#252526',
    'textLink.foreground': '#3794FF',
}

# Corresponding overrides from theme-defaults/themes/dark_modern.json.
DARK_MODERN = {
    **DARK_PLUS,
    'focusBorder': '#0078D4',
    'editor.background': '#1F1F1F',
    'editor.foreground': '#CCCCCC',
    'activityBar.background': '#181818',
    'activityBar.foreground': '#D7D7D7',
    'activityBar.activeBorder': '#0078D4',
    'sideBar.background': '#181818',
    'statusBar.background': '#181818',
    'statusBar.foreground': '#CCCCCC',
    'statusBar.border': '#2B2B2B',
    'titleBar.activeBackground': '#181818',
    'editorGroupHeader.tabsBackground': '#181818',
    'tab.activeBackground': '#1F1F1F',
    'tab.activeBorderTop': '#0078D4',
    'tab.inactiveBackground': '#181818',
    'tab.inactiveForeground': '#9D9D9D',
    'tab.border': '#2B2B2B',
    'panel.border': '#2B2B2B',
    'input.background': '#313131',
    'input.placeholderForeground': '#989898',
    'button.background': '#0078D4',
    'button.hoverBackground': '#026EC1',
    'menu.background': '#1F1F1F',
    'quickInput.background': '#222222',
    'textLink.foreground': '#4DAAFC',
}


def palette(colors):
    result = QPalette()
    roles = {
        QPalette.Window: 'editor.background', QPalette.WindowText: 'foreground',
        QPalette.Base: 'editor.background', QPalette.Text: 'editor.foreground',
        QPalette.AlternateBase: 'input.background', QPalette.PlaceholderText: 'input.placeholderForeground',
        QPalette.Button: 'input.background', QPalette.ButtonText: 'foreground',
        QPalette.Light: 'input.border', QPalette.Midlight: 'input.background',
        QPalette.Mid: 'panel.border', QPalette.Dark: 'sideBar.background',
        QPalette.Shadow: 'activityBar.background', QPalette.BrightText: 'button.foreground',
        QPalette.Highlight: 'list.activeSelectionBackground', QPalette.HighlightedText: 'button.foreground',
        QPalette.ToolTipBase: 'menu.background', QPalette.ToolTipText: 'foreground',
        QPalette.Link: 'textLink.foreground', QPalette.LinkVisited: 'textLink.foreground',
    }
    for role, key in roles.items():
        result.setColor(role, QColor(colors[key]))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText, QPalette.HighlightedText):
        result.setColor(QPalette.Disabled, role, QColor('#858585'))
    return result


def stylesheet(c):
    return f"""
    QMenuBar {{ background: {c['titleBar.activeBackground']}; }}
    QMenu {{ background: {c['menu.background']}; border: 1px solid {c['panel.border']}; }}
    QMenu::item:selected, QMenuBar::item:selected {{ background: {c['menu.selectionBackground']}; color: white; }}
    ActivityBar {{ background: {c['activityBar.background']}; border: none; }}
    ActivityBar QToolButton {{ border: none; border-left: 2px solid transparent; padding: 4px; }}
    ActivityBar QToolButton:checked {{ border-left-color: {c['activityBar.activeBorder']}; }}
    QToolButton:hover {{ background: {c['input.background']}; }}
    Sidebar, Sidebar QTreeView, Sidebar QListView {{ background: {c['sideBar.background']}; border: none; }}
    StatusBar {{ background: {c['statusBar.background']}; border-top: 1px solid {c['statusBar.border']}; }}
    StatusBar QLabel {{ color: {c['statusBar.foreground']}; }}
    TabPanel::pane {{ border: none; border-top: 1px solid {c['tab.border']}; }}
    TabPanel QTabBar {{ background: {c['editorGroupHeader.tabsBackground']}; }}
    TabPanel QTabBar::tab {{ background: {c['tab.inactiveBackground']}; color: {c['tab.inactiveForeground']};
        border-top: 2px solid transparent; border-right: 1px solid {c['tab.border']}; padding: 7px 12px; }}
    TabPanel QTabBar::tab:selected {{ background: {c['tab.activeBackground']}; color: {c['tab.activeForeground']};
        border-top-color: {c['tab.activeBorderTop']}; }}
    QLineEdit, QAbstractSpinBox, QComboBox {{ background: {c['input.background']}; color: {c['input.foreground']};
        border: 1px solid {c['input.border']}; padding: 3px; }}
    QLineEdit:focus, QAbstractSpinBox:focus, QComboBox:focus {{ border-color: {c['focusBorder']}; }}
    QPushButton:enabled {{ background: {c['button.background']}; color: {c['button.foreground']}; border: none; padding: 5px 12px; }}
    QPushButton:enabled:hover {{ background: {c['button.hoverBackground']}; }}
    QPushButton:enabled:pressed {{ background: {c['list.activeSelectionBackground']}; }}
    QGroupBox {{ border: 1px solid {c['panel.border']}; margin-top: 1.1em; padding-top: 5px; }}
    QGroupBox::title {{ subcontrol-origin: margin; left: 6px; }}
    #CommandPalette, #CommandPalette QListView {{ background: {c['quickInput.background']}; }}
    """
