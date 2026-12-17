# XAT Android browser module

This directory contains the browser-facing Android source and related upgrade/recovery helpers for this branch.

## Files in this branch

- `BrowserActivity.kt` — browser activity implementation.
- `BrowserRecoveryTest.kt` — browser recovery/instrumentation test coverage.
- `FilterListEngine.kt` — filter-list engine source.
- `apply_browser_upgrade.py` — source overlay/upgrade helper.

Some files may be absent on earlier or narrower branch snapshots. Check the branch tree before assuming a component is present.

## Engineering boundaries

- Treat remote page content, downloaded filter lists, and imported browser data as untrusted input.
- Keep navigation, downloads, storage, permissions, and WebView behavior within explicit Android platform boundaries.
- Do not claim complete ad/tracker blocking or universal site compatibility without false-positive, false-negative, performance, and compatibility evidence.
- Browser recovery instrumentation is not a substitute for testing on representative physical devices.
- Preserve source overlays and test artifacts; do not overwrite the main app source with a patch without reviewing the diff.

See the repository root README and `docs/` for architecture and validation notes.
