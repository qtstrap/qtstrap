---
type: domain
tags: [pyside, signals, reactive]
keywords: [QtQmlFeatures, auto_properties, computed, effect, notify, cache]
summary: Reactive property notification order in PySide 6.12.1.
---

# Binding traps

- On PySide 6.12.1, observe a cached `@computed` value via its generated `nameChanged` signal. An `@effect` on its **inputs** can read the previous value. With `delivered = forward - reflected` primed at 0, writes yielding 100, 96, 91 W displayed 0, 100, 96 W via the input effect and 100, 96, 91 W via `deliveredChanged`, both with and without Qtstrap. Recheck on upgrade: [QtQmlFeatures is a technology preview](https://doc.qt.io/qtforpython-6/PySide6/QtQmlFeatures/index.html).
