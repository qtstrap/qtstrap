from qtstrap import QSettings
from pydantic import BaseModel, ConfigDict, ValidationError


class SettingsModel(BaseModel):
    model_config = ConfigDict(validate_assignment=True)

    def __init__(self):
        super().__init__()
        self.load_settings()

    def load_settings(self):
        store = QSettings()
        for name, field in type(self).model_fields.items():
            key = f'{self.model_config["prefix"]}/{name}'
            value = store.value(key) if store.contains(key) else field.get_default(call_default_factory=True)
            # Validate loaded values without writing them straight back.
            super().__setattr__(name, value)

    def __setattr__(self, name, value):
        if name not in type(self).model_fields:
            return super().__setattr__(name, value)
        # An inherited field validator runs *before* subclass validators. Wait
        # for the whole assignment to succeed, then persist the normalized value.
        previous = self.__dict__.copy()
        try:
            super().__setattr__(name, value)
        except ValidationError:
            # An after-model validator may reject an already assigned value.
            object.__setattr__(self, '__dict__', previous)
            raise
        QSettings().setValue(f'{self.model_config["prefix"]}/{name}', getattr(self, name))
