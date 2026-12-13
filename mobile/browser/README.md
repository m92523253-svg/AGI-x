# XAT 0.6.0 — Mobile browser, Deep Discovery and offline media

XAT 0.6.0 upgrades the Android WebView browser while preserving the original XAT application shell and its research workspace. This release is built only on \`xat/android-apk-build\`; it is not merged into \`main\`.

## Browser and discovery

- Original XAT-branded dark homepage and native XAT search entry; no DuckDuckGo homepage or search fallback.
- Deep Discovery queries five independent public indexes in parallel: OpenAlex and Crossref (academic metadata), Internet Archive (archive catalog), GitHub (public repositories), and Wikipedia (encyclopedic references).
- Each result carries a source/provenance label and a link to its original page. Duplicate URLs are removed and provider failures are isolated and reported.
- Mobile WebView user agent is the default. Desktop user agent is an optional persistent setting and is off by default.
- Responsive, viewport-aware search and results pages designed for touch screens.
- Up to 12 tabs, tab switching/closing, history, bookmarks, downloads, find-in-page, text zoom, cache/cookie controls, and HTML file chooser.
- Persistent, draggable floating download control across tabs; it hands ordinary HTTP(S) URLs to Android Download Manager and supports download progress/notifications through Android.
- Offline media library indexes completed Android Download Manager audio/video downloads and plays the original downloaded file without transcoding or quality reduction.
- Foreground media playback service keeps downloaded media playing after XAT is minimised or the screen is locked, with a persistent notification, play/pause/stop controls, Android MediaSession integration and a wake lock.
- CI generates a temporary local audio fixture, creates the app-private test directory, and smoke-tests foreground playback, MediaSession registration and playback actions on the Android emulator.
- Built-in starter ad/tracker domain blocker, on by default, with a global toggle, per-site allowlisting, and session block-request count.

## Honest limitations and safety boundaries

The discovery providers are independent public indexes, not a complete index of the internet. Provider availability, rate limits, ranking and coverage vary. A failed provider does not prevent the others from returning results.

The blocker filters a maintained-in-source starter set of known third-party ad/tracker hosts at WebView request time. It is not a full EasyList/EasyPrivacy engine and cannot guarantee removal of every ad. First-party/server-side advertising (including some video-platform ads) may remain; aggressive filtering can also affect site functionality.

Downloads use Android Download Manager for ordinary HTTP(S) resources. Offline playback is limited to completed files that the source permits downloading; XAT preserves the downloaded file as-is and does not transcode it. The source page may offer multiple qualities; users must select the permitted quality there before downloading. XAT does not capture DRM-protected streams, bypass paywalls, evade authentication, defeat access controls, or unlock paid subscriptions. YouTube Premium-only offline/background playback is not unlocked. Download availability remains subject to site permissions and applicable rights.

XAT uses Android System WebView (Chromium-based), not a separately bundled full desktop Chromium distribution. Search and navigation reach publicly accessible websites only. History and bookmarks are stored locally in app preferences; page downloads use Android Download Manager.

## Build and acceptance

The GitHub Actions workflow unpacks the preserved source archive, applies guarded changes, runs the existing vault/source checks and XAT 0.5 browser acceptance checks, builds the debug APK, verifies package identity and signature, uploads the APK and build evidence as a 30-day artifact, then boots a direct Android AVD using KVM device permission repair on the ephemeral hosted runner, bounded ADB/boot waits, and emulator-log diagnostics before installing the APK, opening the exported app entry point, and navigating into the browser through its UI, locating the Browser navigation item from the accessibility hierarchy, then verifying the foreground activity through ADB shell.
