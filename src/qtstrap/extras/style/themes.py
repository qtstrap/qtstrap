from qtstrap import *

from . import vscode


def dark() -> QPalette:
    dark_palette = QPalette()

    # base
    dark_palette.setColor(QPalette.WindowText, QColor(180, 180, 180))
    dark_palette.setColor(QPalette.Button, QColor(53, 53, 53))
    dark_palette.setColor(QPalette.Light, QColor(180, 180, 180))
    dark_palette.setColor(QPalette.Midlight, QColor(90, 90, 90))
    dark_palette.setColor(QPalette.Dark, QColor(35, 35, 35))
    dark_palette.setColor(QPalette.Text, QColor(180, 180, 180))
    dark_palette.setColor(QPalette.BrightText, QColor(180, 180, 180))
    dark_palette.setColor(QPalette.ButtonText, QColor(180, 180, 180))
    dark_palette.setColor(QPalette.Base, QColor(42, 42, 42))
    dark_palette.setColor(QPalette.Window, QColor(53, 53, 53))
    dark_palette.setColor(QPalette.Shadow, QColor(20, 20, 20))
    dark_palette.setColor(QPalette.Highlight, QColor(42, 130, 218))
    dark_palette.setColor(QPalette.HighlightedText, QColor(180, 180, 180))
    dark_palette.setColor(QPalette.Link, QColor(56, 252, 196))
    dark_palette.setColor(QPalette.AlternateBase, QColor(66, 66, 66))
    dark_palette.setColor(QPalette.ToolTipBase, QColor(53, 53, 53))
    dark_palette.setColor(QPalette.ToolTipText, QColor(180, 180, 180))
    dark_palette.setColor(QPalette.LinkVisited, QColor(80, 80, 80))

    # disabled
    dark_palette.setColor(QPalette.Disabled, QPalette.WindowText, QColor(127, 127, 127))
    dark_palette.setColor(QPalette.Disabled, QPalette.Text, QColor(127, 127, 127))
    dark_palette.setColor(QPalette.Disabled, QPalette.ButtonText, QColor(127, 127, 127))
    dark_palette.setColor(QPalette.Disabled, QPalette.Highlight, QColor(80, 80, 80))
    dark_palette.setColor(QPalette.Disabled, QPalette.HighlightedText, QColor(127, 127, 127))

    return dark_palette


def light() -> QPalette:
    light_palette = QPalette()

    # base
    light_palette.setColor(QPalette.WindowText, QColor(0, 0, 0))
    light_palette.setColor(QPalette.Button, QColor(240, 240, 240))
    light_palette.setColor(QPalette.Light, QColor(180, 180, 180))
    light_palette.setColor(QPalette.Midlight, QColor(200, 200, 200))
    light_palette.setColor(QPalette.Dark, QColor(225, 225, 225))
    light_palette.setColor(QPalette.Text, QColor(0, 0, 0))
    light_palette.setColor(QPalette.BrightText, QColor(0, 0, 0))
    light_palette.setColor(QPalette.ButtonText, QColor(0, 0, 0))
    light_palette.setColor(QPalette.Base, QColor(237, 237, 237))
    light_palette.setColor(QPalette.Window, QColor(240, 240, 240))
    light_palette.setColor(QPalette.Shadow, QColor(20, 20, 20))
    light_palette.setColor(QPalette.Highlight, QColor(76, 163, 224))
    light_palette.setColor(QPalette.HighlightedText, QColor(0, 0, 0))
    light_palette.setColor(QPalette.Link, QColor(0, 162, 232))
    light_palette.setColor(QPalette.AlternateBase, QColor(225, 225, 225))
    light_palette.setColor(QPalette.ToolTipBase, QColor(240, 240, 240))
    light_palette.setColor(QPalette.ToolTipText, QColor(0, 0, 0))
    light_palette.setColor(QPalette.LinkVisited, QColor(222, 222, 222))

    # disabled
    light_palette.setColor(QPalette.Disabled, QPalette.WindowText, QColor(115, 115, 115))
    light_palette.setColor(QPalette.Disabled, QPalette.Text, QColor(115, 115, 115))
    light_palette.setColor(QPalette.Disabled, QPalette.ButtonText, QColor(115, 115, 115))
    light_palette.setColor(QPalette.Disabled, QPalette.Highlight, QColor(190, 190, 190))
    light_palette.setColor(QPalette.Disabled, QPalette.HighlightedText, QColor(115, 115, 115))

    return light_palette


_themes = {
    'light': dict(label='Light', palette=light, style='windowsvista'),
    'dark': dict(label='Dark', palette=dark, style='fusion'),
    'dark-modern': dict(label='Dark Modern', palette=dark, style='fusion', colors=vscode.DARK_MODERN),
    'dark-plus': dict(label='Dark+', palette=dark, style='fusion', colors=vscode.DARK_PLUS),
    'solarized-dark': dict(label='Solarized Dark', palette=dark, style='fusion', colors=vscode.SOLARIZED_DARK),
    'solarized-light': dict(label='Solarized Light', palette=light, style='fusion', colors=vscode.SOLARIZED_LIGHT),
    'darcula': dict(label='Darcula', palette=dark, style='fusion', colors=vscode.DARCULA),
    'light-modern': dict(label='Light Modern', palette=light, style='fusion', colors=vscode.LIGHT_MODERN),
}


def theme_names():
    return {name: entry['label'] for name, entry in _themes.items()}


def theme_family(name):
    return 'light' if _themes[name]['palette'] is light else 'dark'


def workbench_colors(name):
    return _themes[name].get('colors')


def apply_theme(theme, widget):
    entry = _themes[theme]
    colors = workbench_colors(theme)
    # Remove only our previous contribution. Keep any application QSS last.
    sheet = widget.styleSheet()
    previous = getattr(widget, '_qtstrap_theme_sheet', '')
    if previous:
        sheet = sheet.replace(previous, '', 1)
    widget.setStyle(entry['style'])
    base = 'input.background' if theme == 'dark-modern' else 'editor.background'
    widget.setPalette(vscode.palette(colors, base=base) if colors else entry['palette']())
    contribution = vscode.stylesheet(colors) if colors else ''
    widget._qtstrap_theme_sheet = contribution
    if previous or contribution:
        widget.setStyleSheet(contribution + sheet)
