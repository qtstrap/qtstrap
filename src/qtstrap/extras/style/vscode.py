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
    'list.activeSelectionForeground': '#FFFFFF',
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


# VS Code theme-solarized-dark and theme-solarized-light. Selection and
# match text are paired for contrast in the command palette.
SOLARIZED_DARK = {
    'foreground': '#93A1A1',
    'editor.background': '#002B36',
    'editor.foreground': '#839496',
    'activityBar.background': '#003847',
    'activityBar.foreground': '#D6DBDB',
    'activityBar.activeBorder': '#2AA198',
    'sideBar.background': '#00212B',
    'statusBar.background': '#00212B',
    'statusBar.foreground': '#93A1A1',
    'statusBar.border': '#00212B',
    'editorGroupHeader.tabsBackground': '#004052',
    'tab.activeBackground': '#002B37',
    'tab.activeForeground': '#D6DBDB',
    'tab.activeBorderTop': '#002B37',
    'tab.inactiveBackground': '#004052',
    'tab.inactiveForeground': '#93A1A1',
    'tab.border': '#003847',
    'panel.border': '#2B2B4A',
    'input.background': '#003847',
    'input.border': '#2B2B4A',
    'input.placeholderForeground': '#627A7D',
    'button.foreground': '#FFFFFF',
    'menu.background': '#00212B',
    'list.activeSelectionBackground': '#005A6F',
    'list.activeSelectionForeground': '#FFFFFF',
    'list.highlightForeground': '#69DBD4',
    'quickInput.background': '#00212B',
    'textLink.foreground': '#4CA7E8',
}

SOLARIZED_LIGHT = {
    'foreground': '#586E75',
    'editor.background': '#FDF6E3',
    'editor.foreground': '#657B83',
    'activityBar.background': '#DDD6C1',
    'activityBar.foreground': '#584C27',
    'activityBar.activeBorder': '#B49471',
    'sideBar.background': '#EEE8D5',
    'statusBar.background': '#EEE8D5',
    'statusBar.foreground': '#586E75',
    'statusBar.border': '#EEE8D5',
    'editorGroupHeader.tabsBackground': '#D9D2C2',
    'tab.activeBackground': '#FDF6E3',
    'tab.activeForeground': '#657B83',
    'tab.activeBorderTop': '#FDF6E3',
    'tab.inactiveBackground': '#D3CBB7',
    'tab.inactiveForeground': '#586E75',
    'tab.border': '#DDD6C1',
    'panel.border': '#DDD6C1',
    'input.background': '#DDD6C1',
    'input.border': '#DDD6C1',
    'input.placeholderForeground': '#8F9B9A',
    'button.foreground': '#FFFFFF',
    'menu.background': '#EEE8D5',
    'list.activeSelectionBackground': '#DFCA88',
    'list.activeSelectionForeground': '#383B37',
    'list.highlightForeground': '#705502',
    'quickInput.background': '#EEE8D5',
    'textLink.foreground': '#176695',
}

# rokoroku/vscode-theme-darcula 1.2.3. Its white overlays are composited
# over #242424 here, not handed to QColor as ARGB.
DARCULA = {
    'foreground': '#CCCCCC',
    'editor.background': '#242424',
    'editor.foreground': '#CCCCCC',
    'activityBar.background': '#3A3A3A',
    'activityBar.foreground': '#CCCCCC',
    'activityBar.activeBorder': '#0C7D9D',
    'sideBar.background': '#242424',
    'statusBar.background': '#3A3A3A',
    'statusBar.foreground': '#CCCCCC',
    'statusBar.border': '#3A3A3A',
    'editorGroupHeader.tabsBackground': '#242424',
    'tab.activeBackground': '#3A3A3A',
    'tab.activeForeground': '#CCCCCC',
    'tab.activeBorderTop': '#3A3A3A',
    'tab.inactiveBackground': '#2D2D2D',
    'tab.inactiveForeground': '#AAAAAA',
    'tab.border': '#313335',
    'panel.border': '#414345',
    'input.background': '#3C3F41',
    'input.border': '#525557',
    'input.placeholderForeground': '#999999',
    'button.foreground': '#FFFFFF',
    'menu.background': '#242424',
    'list.activeSelectionBackground': '#213B6F',
    'list.activeSelectionForeground': '#FFFFFF',
    'list.highlightForeground': '#FFB477',
    'quickInput.background': '#303030',
    'textLink.foreground': '#589DF6',
}

# VS Code theme-defaults/themes/light_modern.json.
LIGHT_MODERN = {
    'foreground': '#3B3B3B',
    'editor.background': '#FFFFFF',
    'editor.foreground': '#3B3B3B',
    'activityBar.background': '#F8F8F8',
    'activityBar.foreground': '#1F1F1F',
    'activityBar.activeBorder': '#005FB8',
    'sideBar.background': '#F8F8F8',
    'statusBar.background': '#F8F8F8',
    'statusBar.foreground': '#3B3B3B',
    'statusBar.border': '#E5E5E5',
    'editorGroupHeader.tabsBackground': '#F8F8F8',
    'tab.activeBackground': '#FFFFFF',
    'tab.activeForeground': '#3B3B3B',
    'tab.activeBorderTop': '#005FB8',
    'tab.inactiveBackground': '#F8F8F8',
    'tab.inactiveForeground': '#616161',
    'tab.border': '#E5E5E5',
    'panel.border': '#E5E5E5',
    'input.background': '#FFFFFF',
    'input.border': '#CECECE',
    'input.placeholderForeground': '#767676',
    'button.foreground': '#FFFFFF',
    'menu.background': '#F8F8F8',
    'list.activeSelectionBackground': '#E8E8E8',
    'list.activeSelectionForeground': '#000000',
    'list.highlightForeground': '#005FB8',
    'quickInput.background': '#F8F8F8',
    'textLink.foreground': '#005FB8',
}


def palette(colors, *, base='editor.background'):
    result = QPalette()
    roles = {
        QPalette.Window: 'editor.background', QPalette.WindowText: 'foreground',
        QPalette.Base: base, QPalette.Text: 'editor.foreground',
        QPalette.AlternateBase: 'input.background', QPalette.PlaceholderText: 'input.placeholderForeground',
        QPalette.Button: 'input.background', QPalette.ButtonText: 'foreground',
        QPalette.Light: 'input.border', QPalette.Midlight: 'input.background',
        QPalette.Mid: 'panel.border', QPalette.Dark: 'sideBar.background',
        QPalette.Shadow: 'activityBar.background', QPalette.BrightText: 'button.foreground',
        QPalette.Highlight: 'list.activeSelectionBackground', QPalette.HighlightedText: 'list.activeSelectionForeground',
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
    ActivityBar {{ background: {c['activityBar.background']}; border: none; }}
    ActivityBar > QToolButton {{ border: none; border-left: 2px solid transparent; padding: 4px; }}
    ActivityBar > QToolButton:checked {{ border-left-color: {c['activityBar.activeBorder']}; }}
    ActivityBar > QToolButton:hover {{ background: {c['input.background']}; }}
    Sidebar {{ background: {c['sideBar.background']}; border: none; }}
    StatusBar {{ background: {c['statusBar.background']}; border-top: 1px solid {c['statusBar.border']}; }}
    StatusBar QLabel {{ color: {c['statusBar.foreground']}; }}
    TabPanel::pane {{ border: none; border-top: 1px solid {c['tab.border']}; }}
    TabPanel > QTabBar {{ background: {c['editorGroupHeader.tabsBackground']}; }}
    TabPanel > QTabBar::tab {{ background: {c['tab.inactiveBackground']}; color: {c['tab.inactiveForeground']};
        border-top: 2px solid transparent; border-right: 1px solid {c['tab.border']}; padding: 7px 12px; }}
    TabPanel > QTabBar::tab:selected {{ background: {c['tab.activeBackground']}; color: {c['tab.activeForeground']};
        border-top-color: {c['tab.activeBorderTop']}; }}
    #CommandPalette, #CommandPalette QListView {{ background: {c['quickInput.background']}; }}
    """
