#!/usr/bin/env python3
"""Apply the reviewed XACB-001 source overlay to the immutable XAT Android archive."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1] / "XAT-Android"
MAIN = ROOT / "app/src/main/java/com/xat/mobile/MainActivity.kt"
MANIFEST = ROOT / "app/src/main/AndroidManifest.xml"
GRADLE = ROOT / "app/build.gradle.kts"
BRIDGE = Path(__file__).resolve().parent / "XacbActivity.kt"
ANDROID_TESTS = Path(__file__).resolve().parent
TEST_DEST = ROOT / "app/src/androidTest/java/com/xat/mobile"


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"Refusing ambiguous patch for {label}: expected one anchor, found {count}")
    return text.replace(old, new, 1)


def main() -> None:
    for path in (MAIN, MANIFEST, GRADLE, BRIDGE, ANDROID_TESTS / "XacbAcceptanceTest.kt", ANDROID_TESTS / "XacbPersistenceTest.kt"):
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

    # Route shares from both lifecycle entry points. Android may deliver a new
    # ACTION_SEND to an already-visible MainActivity instead of constructing
    # another instance; onCreate-only routing silently drops that handoff.
    seed_anchor = """        seedResearchVault()
        render()"""
    if source.count(seed_anchor) != 1:
        raise SystemExit("Refusing ambiguous share-routing patch in MainActivity.")
    source = source.replace(
        seed_anchor,
        """        seedResearchVault()
        render()
        routeXacbShare(intent)""",
        1,
    )
    if "private fun routeXacbShare(" in source or "override fun onNewIntent(" in source:
        raise SystemExit("MainActivity already contains XACB routing hooks; refusing duplicate lifecycle patch.")
    helper = """
    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        routeXacbShare(intent)
    }

    private fun routeXacbShare(source: Intent?) {
        val incoming = source ?: return
        if (incoming.action != Intent.ACTION_SEND || incoming.type != "text/plain") return
        val shared = incoming.getCharSequenceExtra(Intent.EXTRA_TEXT)?.toString().orEmpty()
        if (shared.isBlank()) return
        val bridge = Intent(this, XacbActivity::class.java).apply {
            action = Intent.ACTION_SEND
            type = "text/plain"
            putExtra(Intent.EXTRA_TEXT, shared)
        }
        startActivity(bridge)
    }
"""
    final_brace = source.rfind("}")
    if final_brace < 0:
        raise SystemExit("Could not locate MainActivity class terminator for lifecycle routing.")
    source = source[:final_brace] + helper + source[final_brace:]
    MAIN.write_text(source, encoding="utf-8")

    manifest = MANIFEST.read_text(encoding="utf-8")
    main_anchor = '<activity android:name=".MainActivity" android:exported="true">'
    main_replacement = main_anchor + """ 
            android:launchMode="singleTop">
            <intent-filter>
                <action android:name="android.intent.action.SEND" />
                <category android:name="android.intent.category.DEFAULT" />
                <data android:mimeType="text/plain" />
            </intent-filter>"""
    manifest = replace_once(manifest, main_anchor, main_replacement, "MainActivity share receiver")
    activity = """    <activity
            android:name=".XacbActivity"
            android:exported="false"
            android:launchMode="singleTop" />
"""
    manifest = replace_once(manifest, "</application>", activity + "    </application>", "application manifest")
    MANIFEST.write_text(manifest, encoding="utf-8")

    gradle = GRADLE.read_text(encoding="utf-8")
    if 'versionCode = 3' not in gradle or 'versionName = "0.3.0"' not in gradle:
        raise SystemExit("The public-research overlay must establish XAT 0.3.0 before XACB is applied.")
    if "testInstrumentationRunner" not in gradle:
        gradle = replace_once(
            gradle,
            '        versionName = "0.3.0"',
            '        versionName = "0.3.0"\\n        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"',
            "Android instrumentation runner",
        )
    if "androidTestImplementation" not in gradle:
        gradle += "\\n\\ndependencies {\\n    androidTestImplementation(\\\"androidx.test:runner:1.6.2\\\")\\n    androidTestImplementation(\\\"androidx.test.ext:junit:1.2.1\\\")\\n    androidTestImplementation(\\\"androidx.test.uiautomator:uiautomator:2.3.0\\\")\\n}\\n"
    GRADLE.write_text(gradle, encoding="utf-8")
    TEST_DEST.mkdir(parents=True, exist_ok=True)
    for name in ("XacbAcceptanceTest.kt", "XacbPersistenceTest.kt"):
        shutil.copyfile(ANDROID_TESTS / name, TEST_DEST / name)

    assert "XacbActivity" in MANIFEST.read_text(encoding="utf-8")
    assert "Open XACB control bridge" in MAIN.read_text(encoding="utf-8")
    assert "routeXacbShare(intent)" in MAIN.read_text(encoding="utf-8")
    assert "override fun onNewIntent(intent: Intent)" in MAIN.read_text(encoding="utf-8")
    assert 'android:launchMode="singleTop"' in MANIFEST.read_text(encoding="utf-8")
    assert destination.read_bytes() == BRIDGE.read_bytes()
    print("PASS: XACB overlay, lifecycle-safe share routing and Android end-to-end test suite applied; source archive itself remains unchanged.")


if __name__ == "__main__":
    main()
