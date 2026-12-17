# GitHub Actions workflows — offline audio 0.6

This branch contains these automation workflows:

- `docs-quality.yml`
- `run-experiment-002.yml`
- `xat-android-apk.yml`

Use the workflow run and uploaded artifacts as the source of build/test evidence. APK compilation and signing do not prove physical-device installation, background playback behavior, media-session correctness, or offline recovery. Preserve checksums and explicitly report skipped or failed device tests.