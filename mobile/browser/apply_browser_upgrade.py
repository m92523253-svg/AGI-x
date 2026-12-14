from pathlib import Path
import re, shutil
root=Path("mobile/XAT-Android")
main=root/"app/src/main/java/com/xat/mobile/MainActivity.kt"
manifest=root/"app/src/main/AndroidManifest.xml"
gradle=root/"app/build.gradle.kts"
assert main.exists() and manifest.exists() and gradle.exists()
source = Path("mobile/browser/BrowserActivity.kt")
destination = root/"app/src/main/java/com/xat/mobile/BrowserActivity.kt"
engine_source = Path("mobile/browser/FilterListEngine.kt")
engine_destination = root/"app/src/main/java/com/xat/mobile/FilterListEngine.kt"
assert source.exists() and engine_source.exists(), "Browser source missing"
destination.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(source, destination)
shutil.copyfile(engine_source, engine_destination)
s=main.read_text()
nav='listOf("Home", "Research", "Evidence", "Memory", "Workspace", "Settings").forEach { name ->'
if '"Browser"' not in s:
    assert nav in s, "Unexpected XAT navigation; aborting"
    s=s.replace(nav,'listOf("Home", "Browser", "Research", "Evidence", "Memory", "Workspace", "Settings").forEach { name ->')
    old='setOnClickListener { page = name; searchQuery = ""; render() }'
    new='setOnClickListener { if (name == "Browser") startActivity(Intent(this@MainActivity, BrowserActivity::class.java)) else { page = name; searchQuery = ""; render() } }'
    assert old in s
    s=s.replace(old,new,1)
main.write_text(s)
m=manifest.read_text()
if 'android.permission.INTERNET' not in m:
    m=m.replace('<manifest xmlns:android="http://schemas.android.com/apk/res/android">','<manifest xmlns:android="http://schemas.android.com/apk/res/android">\n    <uses-permission android:name="android.permission.INTERNET" />\n    <uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />')
if 'android:name=".BrowserActivity"' not in m:
    m=m.replace('        <activity android:name=".MainActivity"','        <activity android:name=".BrowserActivity" android:exported="false" />\n        <activity android:name=".MainActivity"')
manifest.write_text(m)
g=gradle.read_text()
g=re.sub(r'versionCode\s*=\s*\d+','versionCode = 5',g)
g=re.sub(r'versionName\s*=\s*"[^"]+"','versionName = "0.5.0"',g)
gradle.write_text(g)
print("PASS: browser and filter-list engines copied into app source, registered, navigation extended, network permissions and version set.")
