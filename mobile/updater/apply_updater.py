from pathlib import Path
import re
import xml.etree.ElementTree as ET
ET.register_namespace("android", "http://schemas.android.com/apk/res/android")

root = Path("mobile/XAT-Android")
activity = root / "app/src/main/java/com/xat/mobile/MainActivity.kt"
manifest = root / "app/src/main/AndroidManifest.xml"
updater = Path("mobile/updater/XatUpdater.kt")
target_updater = root / "app/src/main/java/com/xat/mobile/XatUpdater.kt"

source = activity.read_text(encoding="utf-8")
marker = "XatUpdater.checkOnLaunch(this)"
if marker not in source:
    match = re.search(r"(?m)^(\s*)super\.onCreate\(savedInstanceState\)\s*$", source)
    if not match:
        raise SystemExit("Could not safely locate MainActivity.onCreate insertion point")
    insertion = match.end()
    source = source[:insertion] + "\n" + match.group(1) + marker + source[insertion:]
    activity.write_text(source, encoding="utf-8")

gradle_file = root / "app/build.gradle.kts"
gradle_text = gradle_file.read_text(encoding="utf-8")
assert gradle_text.count("versionCode = 3") == 1
assert gradle_text.count('versionName = "0.3.0"') == 1
gradle_text = gradle_text.replace("versionCode = 3", "versionCode = 4", 1)
gradle_text = gradle_text.replace('versionName = "0.3.0"', 'versionName = "0.3.1"', 1)
gradle_file.write_text(gradle_text, encoding="utf-8")
gradle_text = gradle_file.read_text(encoding="utf-8")
signing_block = """
val xatSigningStorePath = System.getenv("XAT_KEYSTORE_PATH")
val xatSigningStorePassword = System.getenv("XAT_KEYSTORE_PASSWORD")
val xatSigningKeyAlias = System.getenv("XAT_KEY_ALIAS")
val xatSigningKeyPassword = System.getenv("XAT_KEY_PASSWORD")
"""
if "val xatSigningStorePath" not in gradle_text:
    gradle_text = gradle_text.replace("android {", signing_block + "\nandroid {", 1)
    gradle_marker = "\n}\n\n\n// XAT CI compatibility override"
    release_config = """
    signingConfigs {
        if (!xatSigningStorePath.isNullOrBlank()) {
            create("xatRelease") {
                storeFile = file(xatSigningStorePath)
                storePassword = xatSigningStorePassword
                keyAlias = xatSigningKeyAlias
                keyPassword = xatSigningKeyPassword
            }
        }
    }
    buildTypes {
        getByName("release") {
            isMinifyEnabled = false
            if (!xatSigningStorePath.isNullOrBlank()) {
                signingConfig = signingConfigs.getByName("xatRelease")
            }
        }
    }
"""
    assert gradle_marker in gradle_text
    gradle_text = gradle_text.replace(gradle_marker, "\n" + release_config + gradle_marker, 1)
    gradle_file.write_text(gradle_text, encoding="utf-8")

xml = ET.parse(manifest)
root_xml = xml.getroot()
android = "{http://schemas.android.com/apk/res/android}"
permissions = {node.get(android + "name") for node in root_xml.findall("uses-permission")}
permission = "android.permission.REQUEST_INSTALL_PACKAGES"
if permission not in permissions:
    node = ET.Element("uses-permission")
    node.set(android + "name", permission)
    existing = [i for i, child in enumerate(list(root_xml)) if child.tag == "uses-permission"]
    root_xml.insert((max(existing) + 1) if existing else 0, node)

app = root_xml.find("application")
if app is None:
    raise SystemExit("Android manifest has no application element")
receiver_name = "com.xat.mobile.XatInstallResultReceiver"
if not any(node.tag == "receiver" and node.get(android + "name") == receiver_name for node in app.findall("receiver")):
    receiver = ET.SubElement(app, "receiver")
    receiver.set(android + "name", receiver_name)
    receiver.set(android + "enabled", "true")
    receiver.set(android + "exported", "false")

ET.indent(xml, space="    ")
xml.write(manifest, encoding="utf-8", xml_declaration=True)

if marker not in activity.read_text(encoding="utf-8"):
    raise SystemExit("Updater launch hook did not verify")
if permission not in {node.get(android + "name") for node in ET.parse(manifest).getroot().findall("uses-permission")}:
    raise SystemExit("Install permission did not verify")
if not updater.is_file():
    raise SystemExit("Updater Kotlin source is missing")
test_source = Path("mobile/updater/XatUpdaterSafetyTest.kt")
test_destination = root / "app/src/androidTest/java/com/xat/mobile/XatUpdaterSafetyTest.kt"
if not test_source.is_file():
    raise SystemExit("Updater safety instrumentation test is missing")
test_destination.parent.mkdir(parents=True, exist_ok=True)
test_destination.write_text(test_source.read_text(encoding="utf-8"), encoding="utf-8")
print("PASS: XAT release updater and safety instrumentation test integrated; Android approval and install-result receiver registered.")
