#!/usr/bin/env sh
set -eu
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cd "$ROOT"
if [ -z "${ANDROID_HOME:-}" ] && [ -z "${ANDROID_SDK_ROOT:-}" ]; then
  echo "Android SDK not found. Set ANDROID_HOME or ANDROID_SDK_ROOT to a local Android SDK installation." >&2
  exit 2
fi
if command -v gradle >/dev/null 2>&1; then
  exec gradle --no-daemon assembleDebug
fi
exec ./gradlew --no-daemon assembleDebug
