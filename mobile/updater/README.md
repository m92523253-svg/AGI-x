# XAT in-app updater

## Release contract

XAT checks only the GitHub repository's latest **published, non-draft, non-prerelease** release:

`https://api.github.com/repos/m92523253-svg/AGI-x/releases/latest`

Each update release must contain exactly one compatible APK asset and a matching checksum sidecar named:

- `XAT-<version>-Android.apk`
- `XAT-<version>-Android.apk.sha256`

The sidecar must contain the lowercase 64-character SHA-256 digest (optionally followed by the filename). XAT downloads both over HTTPS, checks the digest before opening an Android PackageInstaller session, and checks the installed version again on next launch.

## Android approval

The app requests `REQUEST_INSTALL_PACKAGES` only for this user-initiated update flow. Android's per-app “Allow from this source” setting and system install confirmation remain in force. XAT never silently installs, downgrades, or bypasses package-signature checks.

## Signing requirement — do not skip

Android accepts an in-place update only when the APK is signed with the same signing certificate as the installed app. The current CI debug build uses the runner's default debug key, which is not a durable release identity. **Do not publish a release for in-place updating until a stable XAT signing key has been configured in GitHub Actions and the first APK signed with that key has been installed on the device.** Subsequent releases must use that same key. Never commit a keystore or passwords to this repository.

The existing installed 0.3.0 debug APK may need one final manual replacement with the first stable-signed updater build. After that one-time signing migration, future compatible releases can be installed from inside XAT with Android's approval.

## Validation expectations

Before publishing a release:

1. Build and verify the APK package name, version, and APK signature.
2. Verify the SHA-256 sidecar against the exact APK bytes.
3. Confirm the package name remains `com.xat.mobile`.
4. Confirm the release APK uses the stable signing certificate already installed on the device.
5. Publish the GitHub Release only after approval. A draft release is ignored by the updater.
