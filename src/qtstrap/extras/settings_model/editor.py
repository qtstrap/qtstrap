"""An embeddable editor for the scalar fields of SettingsModel instances."""
from typing import Literal, get_args, get_origin

from pydantic import ValidationError

from qtstrap import (
    QCheckBox, QComboBox, QFrame, QGroupBox, QHBoxLayout, QLabel, QLineEdit,
    QScrollArea, QSignalBlocker, QSpinBox, QStyle, Qt, QToolButton, QVBoxLayout,
    QWidget, action, action_for, install_actions,
)
from .settings_model import SettingsModel


def _reset_button(owner, text=None):
    install_actions(owner)
    item = action_for(owner.reset)
    button = QToolButton(owner)
    button.setDefaultAction(item)
    if text:
        button.setText(text)
        button.setToolButtonStyle(Qt.ToolButtonTextOnly)
    else:
        item.setIcon(owner.style().standardIcon(QStyle.SP_BrowserReload))
        button.setToolButtonStyle(Qt.ToolButtonIconOnly)
        button.setAutoRaise(True)
    return button


def _int_range(field):
    # Only use a spin box if the declared range fits its signed C++ int.
    low, high = float('-inf'), float('inf')
    for constraint in field.metadata:
        if hasattr(constraint, 'ge'):
            low = max(low, constraint.ge)
        if hasattr(constraint, 'gt'):
            low = max(low, constraint.gt + 1)
        if hasattr(constraint, 'le'):
            high = min(high, constraint.le)
        if hasattr(constraint, 'lt'):
            high = min(high, constraint.lt - 1)
    if -(2**31) <= low <= high < 2**31:
        return low, high


class _SettingRow(QWidget):
    def __init__(self, model, name, field, parent):
        super().__init__(parent)
        self.model, self.name, self.field = model, name, field
        title = field.title or name.replace('_', ' ').title()
        self.setObjectName(title)
        self.keywords = f'{title} {name} {field.description or ""}'.casefold()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        line = QHBoxLayout()
        layout.addLayout(line)
        label = QLabel(title)
        label.setTextFormat(Qt.PlainText)
        line.addWidget(label, 1)
        self.control = self._make_control(field)
        self.control.setObjectName(name)
        self.control.setAccessibleName(title)
        self.control.setMinimumWidth(110)
        label.setBuddy(self.control)
        self.setFocusProxy(self.control)
        line.addWidget(self.control, 1)
        button = _reset_button(self)
        if field.default_factory is None:
            action_for(self.reset).setText(f'Reset to Default ({field.default})')
        line.addWidget(button)
        if field.description:
            description = QLabel(field.description)
            description.setTextFormat(Qt.PlainText)
            description.setWordWrap(True)
            layout.addWidget(description)
        self.error = QLabel()
        self.error.setTextFormat(Qt.PlainText)
        self.error.setWordWrap(True)
        layout.addWidget(self.error)
        self.refresh()

    def _make_control(self, field):
        kind = field.annotation
        if kind is bool:
            box = QCheckBox()
            box.toggled.connect(self._commit)
            return box
        if get_origin(kind) is Literal:
            combo = QComboBox()
            for value in get_args(kind):
                combo.addItem(str(value), value)
            combo.currentIndexChanged.connect(lambda: self._commit(combo.currentData()))
            return combo
        if kind is int and (bounds := _int_range(field)):
            spin = QSpinBox()
            spin.setRange(*bounds)
            spin.setKeyboardTracking(False)
            spin.valueChanged.connect(self._commit)
            return spin
        if kind in (str, float, int):
            edit = QLineEdit()
            edit.editingFinished.connect(lambda: self._commit(edit.text()))
            return edit
        raise TypeError(f'No settings control for {self.name}: {kind!r}')

    def refresh(self):
        value = getattr(self.model, self.name)
        control = self.control
        with QSignalBlocker(control):
            if isinstance(control, QCheckBox):
                control.setChecked(value)
            elif isinstance(control, QComboBox):
                control.setCurrentIndex(control.findData(value))
            elif isinstance(control, QSpinBox):
                control.setValue(value)
            else:
                control.setText(str(value))
        self.error.hide()

    def _commit(self, value):
        try:
            setattr(self.model, self.name, value)
        except ValidationError as exc:
            self.refresh()
            self.error.setText(exc.errors()[0]['msg'])
            self.error.show()
        else:
            self.refresh()

    @action('Reset to Default')
    def reset(self):
        self._commit(self.field.get_default(call_default_factory=True))


class _Section(QGroupBox):
    def __init__(self, title, model, parent):
        super().__init__(title, parent)
        self.setObjectName(title)
        self.model = model
        self.rows = {}
        layout = QVBoxLayout(self)
        for name, field in type(model).model_fields.items():
            row = _SettingRow(model, name, field, self)
            self.rows[name] = row
            layout.addWidget(row)
        layout.addWidget(_reset_button(self, 'Reset section'), 0, Qt.AlignRight)

    @action('Reset Section to Defaults')
    def reset(self):
        for row in self.rows.values():
            row.reset()


class SettingsEditor(QWidget):
    """Add named sections backed by live models. Edits save on assignment.

    String and floating-point edits commit on Return or focus loss. Search
    hides unrelated rows, but section and editor resets include hidden fields.
    Use refresh() after changing a model outside the editor.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('Settings')
        self.sections = {}
        self.search = QLineEdit(placeholderText='Search settings…', clearButtonEnabled=True)
        self.search.textChanged.connect(self._filter)
        self.setFocusProxy(self.search)
        layout = QVBoxLayout(self)
        header = QHBoxLayout()
        header.addWidget(self.search)
        header.addWidget(_reset_button(self, 'Reset all'))
        layout.addLayout(header)
        scroll = QScrollArea(widgetResizable=True)
        scroll.setFrameShape(QFrame.NoFrame)
        layout.addWidget(scroll)
        self._body = QWidget()
        scroll.setWidget(self._body)
        sections = QVBoxLayout(self._body)
        sections.setContentsMargins(0, 0, 0, 0)
        sections.setAlignment(Qt.AlignTop)
        self._empty = QLabel('No matching settings')
        sections.addWidget(self._empty)

    def add(self, title: str, model: SettingsModel):
        if title in self.sections:
            raise ValueError(f'Duplicate settings section: {title}')
        section = _Section(title, model, self._body)
        self.sections[title] = section
        self._body.layout().addWidget(section)
        self._filter(self.search.text())
        return section

    def _filter(self, query):
        terms = query.casefold().split()
        found = False
        for title, section in self.sections.items():
            matches = False
            for row in section.rows.values():
                text = f'{title.casefold()} {row.keywords}'
                visible = all(term in text for term in terms)
                row.setVisible(visible)
                matches |= visible
            section.setVisible(matches)
            found |= matches
        self._empty.setVisible(not found)

    def refresh(self):
        for section in self.sections.values():
            for row in section.rows.values():
                row.refresh()

    @action('Reset All Settings')
    def reset(self):
        for section in self.sections.values():
            section.reset()
