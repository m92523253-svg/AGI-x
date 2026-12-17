# XAT Android browser module

This directory contains the browser activity, recovery tests, filter-list engine, and source-upgrade helper for this branch.

- `BrowserActivity.kt` — browser activity implementation.
- `BrowserRecoveryTest.kt` — recovery/instrumentation test source.
- `FilterListEngine.kt` — filter-list engine source.
- `apply_browser_upgrade.py` — browser source overlay helper.

Treat page content and imported filter data as untrusted. Do not claim complete ad/tracker blocking or universal site compatibility without measured false-positive, false-negative, performance, and compatibility tests. CI instrumentation does not replace physical-device testing.