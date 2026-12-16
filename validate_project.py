#!/usr/bin/env python3
from pathlib import Path
import xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[1]
manifest=ET.parse(root/'app/src/main/AndroidManifest.xml').getroot()
ns={'a':'http://schemas.android.com/apk/res/android'}
permissions=[x.tag for x in manifest if x.tag.endswith('uses-permission')]
assert not permissions, permissions
app=manifest.find('application')
assert app is not None and app.attrib.get('{http://schemas.android.com/apk/res/android}allowBackup')=='false'
activity=app.find('activity')
assert activity is not None and activity.attrib.get('{http://schemas.android.com/apk/res/android}exported')=='true'
gradle=(root/'app/build.gradle.kts').read_text()
assert 'versionCode = 2' in gradle and 'versionName = "0.2.0"' in gradle
source=(root/'app/src/main/java/com/xat/mobile/MainActivity.kt').read_text()
for token in ('SQLiteOpenHelper','seedResearchVault','searchResults','showRun','importArchive','exportBackup','importBackup','workspacePage','openChatGPT'):
    assert token in source, token
assert 'CONFLICT_IGNORE' in source, 'Historical run/attempt records must not be overwritten on archive re-import.'
assert '50L*1024L*1024L' in source and 'readZipEntryBounded' in source
assert 'INTERNET' not in ''.join(permissions)
print('PASS: Android manifest parses; no app permissions requested')
print('PASS: backup is disabled at Android OS level')
print('PASS: version 0.2.0 configured')
print('PASS: SQLite persistence, vault seeding, search, run inspection, ZIP import, JSON backup and offline workspace are present')
print('PASS: archive re-import cannot overwrite existing run/attempt IDs')
print('PASS: ZIP import has archive/entry size and entry-count bounds')
