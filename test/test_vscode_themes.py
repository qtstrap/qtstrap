from qtstrap import OPTIONS, QTabWidget, ThemeMenu, QWidget
from qtstrap.chassis import SplitCanvas, TabPanel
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
        for name, label, window, status in [
            ('dark-modern', 'Dark Modern', '#1f1f1f', '#181818'),
            ('dark-plus', 'Dark+', '#1e1e1e', '#007acc'),
            ('solarized-dark', 'Solarized Dark', '#002b36', '#00212b'),
            ('solarized-light', 'Solarized Light', '#fdf6e3', '#eee8d5'),
            ('darcula', 'Darcula', '#242424', '#3a3a3a'),
            ('light-modern', 'Light Modern', '#ffffff', '#f8f8f8'),
        ]:
            assert theme_names()[name] == label
            next(a for a in menu.actions() if a.text() == label).trigger()
            assert chosen[-1] == name
            monkeypatch.setattr(OPTIONS, 'theme', name)
            apply_theme(name, qapp)
            assert qapp.palette().window().color().name() == window
            base = '#313131' if name == 'dark-modern' else window
            assert qapp.palette().base().color().name() == base
            sheet = qapp.styleSheet()
            assert sheet.endswith(local)
            assert sheet.count('StatusBar {') == 1
            assert f'statusbar {{ background: {status}' in sheet.lower()
            # Layout insertion delivers tab bar events during construction with QSS.
            canvas = SplitCanvas()
            qtbot.addWidget(canvas)
            canvas.show()
            light = name in ('solarized-light', 'light-modern')
            assert theme_family(name) == ('light' if light else 'dark')
            assert get_style('keyword').foreground().color().name() == ('#0000ff' if light else '#569cd6')
            assert get_color('D')
        # A tab widget owned by a page must look like any other Fusion
        # tab widget, not acquire the outer editor group's padding and stripe.
        outer = TabPanel()
        nested = QTabWidget()
        standalone = QTabWidget()
        qtbot.addWidget(outer)
        qtbot.addWidget(standalone)
        outer.addTab(nested, 'Page')
        for tabs in (nested, standalone):
            tabs.addTab(QWidget(), 'One')
            tabs.addTab(QWidget(), 'Two')
        outer.show()
        standalone.show()
        assert nested.tabBar().sizeHint() == standalone.tabBar().sizeHint()
        apply_theme('dark', qapp)
        assert qapp.styleSheet() == local
    finally:
        qapp.setStyleSheet(original[0])
        qapp.setStyle(original[2])
        qapp.setPalette(original[1])
