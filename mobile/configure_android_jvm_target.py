from pathlib import Path

build_file = Path("mobile/XAT-Android/app/build.gradle.kts")
if not build_file.is_file():
    raise SystemExit(f"Missing Android app build file: {build_file}")

text = build_file.read_text(encoding="utf-8")
marker = "// XAT CI compatibility override: align Kotlin bytecode with Android Java target."
if marker not in text:
    text += """

// XAT CI compatibility override: align Kotlin bytecode with Android Java target.
tasks.withType<org.jetbrains.kotlin.gradle.tasks.KotlinCompile>().configureEach {
    compilerOptions {
        jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_1_8)
    }
}
"""
    build_file.write_text(text, encoding="utf-8")

print("Configured Kotlin bytecode target to JVM 1.8 to match Android Java compilation.")
