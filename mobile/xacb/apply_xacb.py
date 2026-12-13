#!/usr/bin/env python3
"""Apply the reviewed XACB-001 source overlay to the immutable XAT Android archive."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1] / "XAT-Android"
REPO = Path(__file__).resolve().parents[2]
MAIN = ROOT / "app/src/main/java/com/xat/mobile/MainActivity.kt"
MANIFEST = ROOT / "app/src/main/AndroidManifest.xml"
GRADLE = ROOT / "app/build.gradle.kts"
BRIDGE = Path(__file__).resolve().parent / "XacbActivity.kt"

def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"Refusing ambiguous patch for {label}: expected one anchor, found {count}")
    return text.replace(old, new, 1)

def main() -> None:
    for path in (MAIN, MANIFEST, GRADLE, BRIDGE):
        if not path.is_file():
            raise SystemExit(f"Required XACB input missing: {path}")
    destination = ROOT / "app/src/main/java/com/xat/mobile/XacbActivity.kt"
    if destination.exists():
        raise SystemExit("XACB destination already exists; refusing to overwrite an existing implementation.")
    shutil.copyfile(BRIDGE, destination)

    source = MAIN.read_text(encoding="utf-8")
    anchor = 'action("Open ChatGPT", false) { openChatGPT() }'
    if source.count(anchor) != 1:
        raise SystemExit(f"Refusing ambiguous Home patch: expected one Home ChatGPT action, found {source.count(anchor)}")
    source = source.replace(
        anchor,
        'action("Open XACB control bridge", true) { startActivity(Intent(this@MainActivity, XacbActivity::class.java)) }; ' + anchor,
        1,
    )
    source = source.replace("RESEARCH COMPANION  /  0.2", "RESEARCH COMPANION  /  0.3", 1)
    MAIN.write_text(source, encoding="utf-8")

    manifest = MANIFEST.read_text(encoding="utf-8")
    activity = """    <activity
            android:name=".XacbActivity"
            android:exported="true"
            android:launchMode="singleTop">
            <intent-filter>
                <action android:name="android.intent.action.SEND" />
                <category android:name="android.intent.category.DEFAULT" />
                <data android:mimeType="text/plain" />
            </intent-filter>
        </activity>
"""
    manifest = replace_once(manifest, "</application>", activity + "    </application>", "application manifest")
    MANIFEST.write_text(manifest, encoding="utf-8")

    gradle = GRADLE.read_text(encoding="utf-8")
    gradle = replace_once(gradle, 'versionCode = 2', 'versionCode = 3', "Android versionCode")
    gradle = replace_once(gradle, 'versionName = "0.2.0"', 'versionName = "0.3.0"', "Android versionName")
    GRADLE.write_text(gradle, encoding="utf-8")

    validator = ROOT / "tools/validate_project.py"
    validation_source = validator.read_text(encoding="utf-8")
    validation_source = replace_once(
        validation_source,
        """assert 'versionCode = 2' in gradle and 'versionName = "0.2.0"' in gradle""",
        """assert 'versionCode = 3' in gradle and 'versionName = "0.3.0"' in gradle""",
        "project validator version expectation",
    )
    validation_source = validation_source.replace(
        "PASS: version 0.2.0 configured", "PASS: version 0.3.0 configured", 1
    )
    validator.write_text(validation_source, encoding="utf-8")

    assert "XacbActivity" in MANIFEST.read_text(encoding="utf-8")
    assert "Open XACB control bridge" in MAIN.read_text(encoding="utf-8")
    assert destination.read_bytes() == BRIDGE.read_bytes()
    print("PASS: XACB overlay applied once; source archive itself remains unchanged.")

if __name__ == "__main__":
    main()
