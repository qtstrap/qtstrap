---
type: practice
tags: [testing, practices, spec-tests, scratch-files]
keywords: [spec-test, characterization-test, differential-test, scratch-file, failure-modes]
summary: When a scratch/prototype version of a mechanism is worth keeping as an inline spec test, and when it isn't.
---

# Keeping scratch versions as spec tests

The default prototype workflow is: build the mechanism small and from scratch in
a scratch file, prove it, finalize it into the library, throw the scratch away.
That default is correct for most things.

The exception is **when the failure mode is silence**. If the wrong behavior
produces no stack trace and no visible symptom — just "the thing quietly doesn't
happen" — the scratch version is worth keeping as a spec test inside the test
suite. Two pieces of code agreeing or disagreeing across a boundary, each too
simple to be wrong alone, is exactly where silent drift accumulates. The scratch
version, left in the test, is an oracle.

Mechanisms that qualify so far: signal-connect async behavior (see
`test/test_async_spec.py` — `connect_async` as an inline spec). Mechanisms that
don't: layouts, chassis widgets, persistent widgets — their failures are local
and loud.

## Operating rule

When finalizing a mechanism from a scratch prototype, ask: **does this fail
loudly when it's wrong?**

- Yes — delete the scratch version. Regressions get caught by normal tests.
- No — move the scratch into `test_<thing>_spec.py` as the inline spec,
  asserting observable behavior, not implementation details.

Related: the stock-Qt characterization suite in `test/test_stock_qt_signals.py`
exists for the same reason — it's there because the binding's behavior is not
discoverable by reading production code, and pinning it is cheaper than
rediscovering it.
