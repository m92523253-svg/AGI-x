# XAT UI refresh source overlay

This directory stores the UI-refresh source artifact for this branch.

## Current contents

- `xat-ui.patch.zlib.b64` — compressed, Base64-encoded patch payload.

This is a source/patch artifact, not a compiled APK. Preserve the original bytes when copying between branches. Before replacing it, record a SHA-256 checksum, verify the encoding/compression, inspect the decoded patch, and review the resulting source diff.

Do not assume that a patch has been applied merely because the payload exists. Confirm the target files and inspect the build/test result after application. The root README and branch history are the authoritative context for this overlay.
