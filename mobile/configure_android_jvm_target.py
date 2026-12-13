from pathlib import Path

root = Path("mobile/XAT-Android")
build_file = root / "app/build.gradle.kts"
activity_file = root / "app/src/main/java/com/xat/mobile/MainActivity.kt"

if not build_file.is_file():
    raise SystemExit(f"Missing Android app build file: {build_file}")
if not activity_file.is_file():
    raise SystemExit(f"Missing Android activity source: {activity_file}")

# Keep Kotlin and Java bytecode targets aligned for the CI build.
build_text = build_file.read_text(encoding="utf-8")
jvm_marker = "// XAT CI compatibility override: align Kotlin bytecode with Android Java target."
if jvm_marker not in build_text:
    build_text += """

// XAT CI compatibility override: align Kotlin bytecode with Android Java target.
tasks.withType<org.jetbrains.kotlin.gradle.tasks.KotlinCompile>().configureEach {
    compilerOptions {
        jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_1_8)
    }
}
"""
    build_file.write_text(build_text, encoding="utf-8")

# Android TextView exposes setSingleLine(Boolean); "singleLine" is not a
# Kotlin synthetic property. Patch only the exact reviewed expression.
source = activity_file.read_text(encoding="utf-8")
broken = "singleLine = true"
fixed = "setSingleLine(true)"
count = source.count(broken)
if count == 1:
    source = source.replace(broken, fixed, 1)
    activity_file.write_text(source, encoding="utf-8")
elif count != 0:
    raise SystemExit(f"Expected one singleLine assignment, found {count}; refusing ambiguous patch")

if broken in source or source.count(fixed) < 1:
    raise SystemExit("Android single-line input compatibility patch did not verify")

print("PASS: Kotlin bytecode target configured to JVM 1.8.")
print("PASS: EditText uses the Android setSingleLine(true) API.")
