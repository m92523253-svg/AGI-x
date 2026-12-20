# Owner-managed Android release signing

The CI workflow never creates or commits a signing key. A release APK is produced only when all four owner-managed GitHub Actions secrets are configured:

- `ANDROID_KEYSTORE_BASE64`
- `ANDROID_KEYSTORE_PASSWORD`
- `ANDROID_KEY_ALIAS`
- `ANDROID_KEY_PASSWORD`

Create a long-lived keystore locally and keep a secure offline backup. Example (replace the alias and identity details):

```bash
keytool -genkeypair -v -keystore agixat-release.jks -alias agixat-release -keyalg RSA -keysize 4096 -validity 10000
base64 -w 0 agixat-release.jks
```

Add the base64 output and passwords as repository Actions secrets. Never commit the keystore, base64 output, passwords or private key. Losing the key may prevent upgrades to installations signed with it.

After CI completes, verify the release APK certificate fingerprint against the locally retained keystore certificate before distributing it. The current CI pipeline verifies APK signature integrity; it does not independently attest that the signing identity belongs to the project owner.
