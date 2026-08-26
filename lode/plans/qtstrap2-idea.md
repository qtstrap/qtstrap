---
type: note
tags: [idea, future-direction, bindings, shiboken, qt]
keywords: [qtstrap2, pyside, shiboken, binding, generated-API, editorial-rules, factory, audit-queue]
summary: A possible future project — a rule-driven overlay on top of PySide6 that turns Shiboken's generated surface into a hand-audited, behavior-tested Python API. Not a plan; dependent on qtstrap's rule set stabilizing.
---

# qtstrap2 (possible future direction)

A different project from qtstrap. qtstrap is a bootstrap framework for Qt
applications; qtstrap2 would be a *binding-layer* project that doesn't exist yet
and may never need to. This note exists so the idea doesn't have to be
re-invented from a half-remembered conversation.

## Origin

Surfaced during the async-work session (2026-08-25) while investigating why the
`SignalInstance.connect` monkeypatch couldn't be made reliable. The probe matrix
(see [async-guide.md](../async-guide.md) §"what the probes established") showed
three behaviors that are *not* qtstrap bugs but properties of the PySide6
binding itself:

- Constructor-kwarg connects (`QPushButton(clicked=fn)`) are handled inside
  Shiboken C++, invisible to Python-level patching.
- The `signal(fn)` / `@signal` decorator sugar is not Qt at all — pure PySide6
  raises `TypeError` on it; the sugar comes from qtstrap's `SignalInstance.__call__`
  patch installed at import. The idiom only exists when qtstrap is imported.
- Coroutine detection: `inspect.iscoroutinefunction` follows `functools.partial`
  (Python 3.13, because partial exposes `__wrapped__`) but not plain decorators
  — `functools.wraps` does not rescue detection for regular wrappers. Which
  wrappers are detectable is therefore a property of *how the wrapper was built*,
  invisible to the caller.

Each is individually small. Collectively they describe a binding that was
generated to be *faithful*, not *opinionated*: no decision taken where the C++
semantics were ambiguous, no guard rails where Python semantics were
incompatible. That is the correct job for Qt's binding generator. It is also the
wrong API to hand to a Python programmer as-is.

## The idea

Don't fork PySide6. Own a *shim layer* above it the way qtpy owns compatibility
shimming — but where qtpy normalizes across bindings, this layer normalizes
*within* PySide6, across the whole Qt API surface:

- Hand-craft a small number of high-value conversions (signals-awaitable,
  decorator connect, context-manager layouts, real constructors for common
  widgets) and **extract the editorial rule** each one expresses.
- Implement a factory that compiles those rules over the Qt API surface and
  emits the overlay module by module.
- The factory's primary output is **not the code**. It's an **audit queue**: a
  catalog of places where applying a rule provably changes (or cannot prove it
  preserves) observable Qt behavior, each entry carrying a differential probe
  result against stock PySide6. The human reviews the queue; the rules are only
  promoted once their edge cases are named.
- Differential tests are the regression harness. Same widget, same signal, same
  operation, run against stock PySide6 and against the overlay; identical
  observable behavior or a named, intentional divergence. The dangerous
  regressions are the silent ones (a slot that never fires, a kwarg that's
  silently ignored), so "no observable difference" is the invariant every test
  asserts.

## Why it's a separate project

- Different deliverable: qtstrap is a library you import; the overlay is a
  binding you substitute.
- Different lifecycle: qtstrap iterates on application-level patterns; the
  overlay iterates on binding-level transformations and is versioned against Qt
  releases, not against qtstrap releases.
- Different risk posture: a qtstrap bug breaks your app; an overlay bug breaks
  your app *and lies about what Qt does*, so the testing-and-audit burden is
  fundamentally higher.

## Preconditions and trigger

- **Precondition:** qtstrap's own rule set stabilizes. Every opinion in
  qtstrap (context layouts, `connect_async`, awaitable signals, chassis
  patterns) is a candidate editorial rule; you can't extract rules from an API
  that's still changing.
- **Trigger:** repeated Shiboken-wall collisions inside qtstrap — cases where
  the correct fix is impossible to express as user-level code because the
  binding doesn't expose the decision point. Today's session produced three in
  one afternoon; if that rate sustains, the overlay becomes necessary by
  accumulation rather than enthusiasm.

## Explicit non-goals

- Not a fork. The overlay imports and depends on PySide6; it never vendors the
  binding.
- Not a compatibility layer across PyQt/PySide. That remains qtpy's job.
- Not a reimplementation of Qt. No behavior Qt doesn't already have; only
  decisions Qt declined to make, made explicit and tested.
