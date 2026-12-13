#!/usr/bin/env python3
"""Static and post-overlay acceptance checks for XACB-001."""
from pathlib import Path
import sys

project = Path(sys.argv[1] if len(sys.argv) > 1 else "mobile/XAT-Android")
main = project / "app/src/main/java/com/xat/mobile/MainActivity.kt"
bridge = project / "app/src/main/java/com/xat/mobile/XacbActivity.kt"
manifest = project / "app/src/main/AndroidManifest.xml"
gradle = project / "app/build.gradle.kts"

for path in (main, bridge, manifest, gradle):
    assert path.is_file(), f"missing required file: {path}"

m = manifest.read_text(encoding="utf-8")
b = bridge.read_text(encoding="utf-8")
a = main.read_text(encoding="utf-8")
g = gradle.read_text(encoding="utf-8")

assert 'android:name=".XacbActivity"' in m
assert 'android:name=".MainActivity" android:exported="true"' in m
assert 'android:name=".MainActivity" android:exported="true" android:launchMode="singleTop"' in m
assert 'android:name=".XacbActivity"' in m and 'android:exported="false"' in m
assert "seedResearchVault()" in a and "startActivity(bridge)" in a
assert "private fun routeXacbShare(" in a
assert "override fun onNewIntent(intent: Intent)" in a
assert "routeXacbShare(intent)" in a
assert 'android.intent.action.SEND' in m and 'text/plain' in m
assert "Open XACB control bridge" in a
assert 'versionName = "0.3.0"' in g and "versionCode = 3" in g
for command in ('"system.status"', '"memory.search"', '"evidence.search"', '"benchmark.list"', '"memory.add"', '"research.note.add"'):
    assert command in b, f"allowlisted command missing: {command}"
assert "xacb_audit" in b and "request_sha256" in b and "request_id" in b
assert "AlertDialog" in b and "Approve" in b and "Reject" in b
assert "MAX_INPUT = 16000" in b
assert "pendingRequestIds" in b and "executeAndRecord" in b
assert "db.beginTransaction()" in b and "db.setTransactionSuccessful()" in b
assert "Intent.ACTION_SEND" in b and "Intent.createChooser" in b
assert "shareResult()" in b and "unknown_field" in b and "unknown_argument" in b
assert (Path(__file__).resolve().parent / "XacbAcceptanceTest.kt").is_file()
assert (Path(__file__).resolve().parent / "XacbPersistenceTest.kt").is_file()
for forbidden in ("Runtime.getRuntime", "ProcessBuilder(", "DexClassLoader", "http://", "https://"):
    assert forbidden not in b, f"unexpected execution/network primitive: {forbidden}"
assert m.count("android.permission.INTERNET") == 1, "The base public-research feature must retain its single Internet permission."
print("PASS: XACB overlay structure, lifecycle-safe share routing, approval gate, audit and no-network boundary.")
