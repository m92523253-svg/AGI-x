from pathlib import Path
import shutil

ROOT = Path("mobile/XAT-Android")
MAIN = ROOT / "app/src/main/java/com/xat/mobile/MainActivity.kt"
MANIFEST = ROOT / "app/src/main/AndroidManifest.xml"
GRADLE = ROOT / "app/build.gradle.kts"
VALIDATOR = ROOT / "tools/validate_project.py"
BROWSER_SOURCE = Path("mobile/browser/BrowserActivity.kt")
SERVICE_SOURCE = Path("mobile/browser/OfflineMediaService.kt")

def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    return source.replace(old, new, 1)

main = MAIN.read_text(encoding="utf-8")
if "BrowserActivity" not in main:
    if "import android.content.Intent\n" not in main:
        main = replace_once(main, "package com.xat.mobile\n", "package com.xat.mobile\n\nimport android.content.Intent\n", "MainActivity Intent import")
    main = replace_once(main,
        'listOf("Home", "Evidence", "Memory", "Workspace", "Settings")',
        'listOf("Home", "Browser", "Evidence", "Memory", "Workspace", "Settings")',
        "sidebar Browser item")
    main = replace_once(main,
        '            "Home" -> home()\n            "Evidence" -> evidencePage()',
        '            "Home" -> home()\n            "Browser" -> startActivity(Intent(this, BrowserActivity::class.java))\n            "Evidence" -> evidencePage()',
        "Browser route")
MAIN.write_text(main, encoding="utf-8")

manifest = MANIFEST.read_text(encoding="utf-8")
if "android.permission.INTERNET" not in manifest:
    manifest = replace_once(manifest,
        '<manifest xmlns:android="http://schemas.android.com/apk/res/android">',
        '<manifest xmlns:android="http://schemas.android.com/apk/res/android">\n    <uses-permission android:name="android.permission.INTERNET" />',
        "Internet permission")
if "BrowserActivity" not in manifest:
    manifest = replace_once(manifest, "</application>",
        '        <activity android:name=".BrowserActivity" android:exported="false" android:configChanges="orientation|screenSize|keyboardHidden" />\n    </application>',
        "BrowserActivity manifest registration")
if "android.permission.FOREGROUND_SERVICE_MEDIA_PLAYBACK" not in manifest:
    manifest = replace_once(manifest,
        '    <uses-permission android:name="android.permission.INTERNET" />',
        '    <uses-permission android:name="android.permission.INTERNET" />\n    <uses-permission android:name="android.permission.FOREGROUND_SERVICE" />\n    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_MEDIA_PLAYBACK" />',
        "media foreground service permissions")
if "OfflineMediaService" not in manifest:
    manifest = replace_once(manifest, "</application>",
        '        <service android:name=".OfflineMediaService" android:exported="false" android:foregroundServiceType="mediaPlayback" />\n    </application>',
        "offline media service registration")
if "android.permission.WAKE_LOCK" not in manifest:
    manifest = replace_once(manifest,
        '    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_MEDIA_PLAYBACK" />',
        '    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_MEDIA_PLAYBACK" />\n    <uses-permission android:name="android.permission.WAKE_LOCK" />',
        "media playback wake lock permission")
MANIFEST.write_text(manifest, encoding="utf-8")

gradle = GRADLE.read_text(encoding="utf-8")
gradle = replace_once(gradle, "versionCode = 2", "versionCode = 6", "version code")
gradle = replace_once(gradle, 'versionName = "0.2.0"', 'versionName = "0.6.0"', "version name")
GRADLE.write_text(gradle, encoding="utf-8")

validator = VALIDATOR.read_text(encoding="utf-8")
validator = validator.replace(
    "permissions=[x.tag for x in manifest if x.tag.endswith('uses-permission')]",
    "permissions=[x.attrib.get('{http://schemas.android.com/apk/res/android}name') for x in manifest if x.tag.endswith('uses-permission')]")
validator = validator.replace("assert not permissions, permissions",
                              "assert permissions == ['android.permission.INTERNET', 'android.permission.FOREGROUND_SERVICE', 'android.permission.FOREGROUND_SERVICE_MEDIA_PLAYBACK', 'android.permission.WAKE_LOCK'], permissions")
validator = validator.replace("assert 'INTERNET' not in ''.join(permissions)",
                              "assert permissions == ['android.permission.INTERNET', 'android.permission.FOREGROUND_SERVICE', 'android.permission.FOREGROUND_SERVICE_MEDIA_PLAYBACK', 'android.permission.WAKE_LOCK']")
validator = validator.replace("versionCode = 2", "versionCode = 6")
validator = validator.replace('versionName = "0.2.0"', 'versionName = "0.6.0"')
validator = validator.replace("no app permissions requested",
                              "only Internet permission is requested for browser and public search")
if "android.permission.INTERNET" not in validator or "versionCode = 6" not in validator:
    raise SystemExit("Validator patch did not apply completely")
VALIDATOR.write_text(validator, encoding="utf-8")

destination = ROOT / "app/src/main/java/com/xat/mobile/BrowserActivity.kt"
destination.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(BROWSER_SOURCE, destination)
service_destination = ROOT / "app/src/main/java/com/xat/mobile/OfflineMediaService.kt"
shutil.copyfile(SERVICE_SOURCE, service_destination)

source = destination.read_text(encoding="utf-8")
required = ["api.openalex.org/works", "api.crossref.org/works", "archive.org/advancedsearch.php",
            "api.github.com/search/repositories", "wikipedia.org/w/api.php", "shouldInterceptRequest",
            "DownloadManager", "findAllAsync", "desktop_mode", "ad_block", "XAT Discovery", "downloadButton", "blockedCount", "ad_block_allowlist", "setOnLongClickListener", "OfflineMediaService", "showOfflineAudio", "Offline audio library"]
for token in required:
    if token not in source:
        raise SystemExit(f"Browser acceptance check missing: {token}")
if "duckduckgo" in source.lower():
    raise SystemExit("DuckDuckGo must not be used by XAT home or search")
assert "BrowserActivity" in MAIN.read_text(encoding="utf-8")
assert "android.permission.INTERNET" in MANIFEST.read_text(encoding="utf-8")
service = service_destination.read_text(encoding="utf-8")
for token in ["MediaPlayer", "MediaSession", "startForeground", "ACTION_TOGGLE", "ACTION_STOP"]:
    if token not in service:
        raise SystemExit(f"Offline media acceptance check missing: {token}")
if "OfflineMediaService" not in MANIFEST.read_text(encoding="utf-8"):
    raise SystemExit("Offline media service is not registered")
print("PASS: XAT 0.6.0 browser, offline media library and foreground playback service applied")
