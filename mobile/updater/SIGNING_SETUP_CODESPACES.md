# XAT permanent signing setup from a browser

This procedure uses GitHub Codespaces in a browser; Termux is not required. It creates the long-lived Android signing identity for XAT 0.3.1 and places the signing material in GitHub Actions encrypted secrets.

## Important safety rules

- Do not uninstall XAT, clear its storage, or install an ephemeral-debug APK.
- Export an XAT backup before the first stable-signed APK is installed.
- Keep the generated keystore private. Never commit it, upload it as a repository artifact, or paste it into a chat.
- Keep a separate offline copy of the keystore and its passwords. If the keystore is lost, Android updates signed with a replacement key will not update the installed app.
- The first stable-signed APK may require a one-time migration from the earlier ephemeral debug signature. Do not begin that migration until the backup has been checked.

## 1. Open a browser-based terminal

1. Open the AGI-X repository in GitHub.
2. Select the `xat/in-app-updater` branch.
3. Open **Code → Codespaces → Create codespace on xat/in-app-updater**.
4. Wait for the browser editor and terminal to load.
5. In the terminal, check that Java's key tool exists:

   ```bash
   keytool -help
   ```

If Codespaces is unavailable on the account, stop here; do not substitute a public online keystore generator.

## 2. Generate the permanent Android key

Run the following command in the Codespaces terminal. Choose a strong, unique keystore password and key password when prompted. Keep both in a password manager.

```bash
umask 077
mkdir -p /tmp/xat-signing
keytool -genkeypair -v \
  -keystore /tmp/xat-signing/xat-release.p12 \
  -storetype PKCS12 \
  -alias xat-release \
  -keyalg RSA -keysize 3072 \
  -validity 10000
```

Use a non-identifying certificate name if desired. The certificate's display name is not used as the Android package identity. Do not use a password already used for another account.

Verify that the key can be read:

```bash
keytool -list -v -keystore /tmp/xat-signing/xat-release.p12 -alias xat-release
```

Record the SHA-256 certificate fingerprint in your password manager. It is a public certificate identifier; the keystore and passwords are private.

## 3. Encode the keystore for the encrypted GitHub secret

Run:

```bash
base64 -w 0 /tmp/xat-signing/xat-release.p12 > /tmp/xat-signing/xat-release.p12.b64
wc -c /tmp/xat-signing/xat-release.p12.b64
```

Open the generated `/tmp/xat-signing/xat-release.p12.b64` file in the Codespaces file explorer and copy its complete one-line contents. Do not paste it into chat, an issue, a pull request, or a source file.

## 4. Add GitHub Actions secrets

In the repository, open **Settings → Secrets and variables → Actions → New repository secret**. Add these four secrets, using the exact names:

| Secret name | Value |
| --- | --- |
|---|---|
| `XAT_KEYSTORE_BASE64` | Complete one-line Base64 content copied in step 3 |
| `XAT_KEYSTORE_PASSWORD` | Keystore password chosen in step 2 |
| `XAT_KEY_ALIAS` | `xat-release` |
| `XAT_KEY_PASSWORD` | Key password chosen in step 2 |

GitHub encrypts repository Actions secrets. Never place these values in repository variables, files, workflow YAML, or commit history.

## 5. Clean up the browser workspace

After confirming that all four secrets have been saved, delete the temporary keystore and Base64 copy:

```bash
rm -rf /tmp/xat-signing
```

Keep your separate offline keystore backup and password-manager records. Do not delete the only copy of the keystore.

## 6. Build and verify — do not publish yet

A new commit to the updater branch will trigger the Android workflow. The workflow must report stable signing, build the release APK, and pass package identity, APK signature, and SHA-256 checks.

Before installing it, export and verify an XAT backup. The current installed app was previously built with an ephemeral debug key, so Android may reject an in-place update from the first permanent-key build. If that happens, stop and use the documented one-time backup/restore migration plan; do not clear data or uninstall without a verified backup.

Only after the stable-signed APK has been installed and the app's data and benchmark are confirmed intact should the updater release be approved and published. Future releases must use this exact same keystore.
