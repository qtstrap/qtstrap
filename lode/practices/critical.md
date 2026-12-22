---
type: domain
tags: [pyside, signals, reactive]
keywords: [QtQmlFeatures, auto_properties, computed, effect, notify, cache]
summary: Reactive property notification order in PySide 6.12.1.
---

# Binding traps

- Check NumPy availability before trying `QRangeModel` on PySide 6.12.1. On Windows/Python 3.12, constructing a model without NumPy printed `ModuleNotFoundError` and exited with `0xC0000005` both for a list of strings and for `QRangeModel([['Kenwood', 100], ['Alpha', 96]])`. With NumPy 2.5.5 on the import path the same list gave a working 2×2 model. Qtstrap does not require NumPy.

- On PySide 6.12.1, observe a cached `@computed` value via its generated `nameChanged` signal. An `@effect` on its **inputs** can read the previous value. With `delivered = forward - reflected` primed at 0, writes yielding 100, 96, 91 W displayed 0, 100, 96 W via the input effect and 100, 96, 91 W via `deliveredChanged`, both with and without Qtstrap. Recheck on upgrade: [QtQmlFeatures is a technology preview](https://doc.qt.io/qtforpython-6/PySide6/QtQmlFeatures/index.html).
