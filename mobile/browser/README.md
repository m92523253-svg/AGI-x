# XAT 0.4.0 — Browser and unified sidebar

This isolated Android build track adds a Browser entry to the existing left navigation and a Chromium-based Android WebView browser.

## Included browser functions

- Multi-tab browsing (up to 12 tabs), tab switching and closing.
- Address bar with URL navigation and DuckDuckGo search fallback.
- Back, forward, reload and home navigation.
- Bookmarks stored locally on the device.
- Browsing history with a clear-history action.
- Offline page snapshots saved as MHTML in the app's private storage.
- Downloads through Android DownloadManager into the public Downloads folder.
- Download list and Android downloads screen.
- Find-in-page, desktop user-agent toggle, text zoom, JavaScript and cookie controls.
- Clear cache and cookies.
- HTML file chooser support for sites that request file uploads.

## Privacy and access boundaries

The browser uses Android System WebView (Chromium-based), not a separately bundled full desktop Chromium distribution. Search and navigation reach publicly accessible websites. It does not bypass authentication, paywalls, access controls, network restrictions, or expose private/unindexed databases. Search-engine indexes are incomplete; no product can guarantee discovery of every public URL.

The app requests only the Android Internet permission for browser and public research access. Browser history, bookmarks and saved page snapshots remain local to the app; downloads are saved using Android's DownloadManager.

## Build

The APK workflow unpacks the preserved 0.2.0 source archive, applies guarded source changes, runs the existing vault tests and browser feature checks, builds version 0.4.0, verifies package identity and APK signature, and uploads a 30-day workflow artifact. This branch is not merged into main.
