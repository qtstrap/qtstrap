from qtstrap import OPTIONS, ThemeMenu
from qtstrap.chassis import SplitCanvas
from qtstrap.extras.code_editor.highlighters.python import get_style
from qtstrap.extras.log_monitor.log_filter_controls import get_color
from qtstrap.extras.style import apply_theme, theme_family, theme_names


def test_workbench_themes(qapp, qtbot, monkeypatch):
    original = qapp.styleSheet(), qapp.palette(), qapp.style().objectName()
    local = 'QLabel#appOverride { color: #123456; }'
    chosen = []
    monkeypatch.setattr(qapp, 'change_theme', chosen.append, raising=False)
    menu = ThemeMenu()
    qtbot.addWidget(menu)
    try:
        qapp.setStyleSheet(local)
        for name, label, base, status in [
            ('dark-modern', 'Dark Modern', '#1f1f1f', '#181818'),
            ('dark-plus', 'Dark+', '#1e1e1e', '#007acc'),
        ]:
            assert theme_names()[name] == label
            next(a for a in menu.actions() if a.text() == label).trigger()
            assert chosen[-1] == name
            monkeypatch.setattr(OPTIONS, 'theme', name)
            apply_theme(name, qapp)
            assert qapp.palette().base().color().name() == base
            sheet = qapp.styleSheet()
            assert sheet.endswith(local)
            assert sheet.count('StatusBar {') == 1
            assert f'statusbar {{ background: {status}' in sheet.lower()
            # Layout insertion delivers tab bar events during construction with QSS.
            canvas = SplitCanvas()
            qtbot.addWidget(canvas)
            canvas.show()
            assert theme_family(name) == 'dark'
            assert get_style('keyword').foreground().color().name() == '#569cd6'
            assert get_color('D')
        apply_theme('dark', qapp)
        assert qapp.styleSheet() == local
    finally:
        qapp.setStyleSheet(original[0])
        qapp.setStyle(original[2])
        qapp.setPalette(original[1])
