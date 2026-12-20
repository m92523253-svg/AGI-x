#!/usr/bin/env python3
"""Generate the AGI-XAT 2.0 Android WebView wrapper project.

The APK itself is compiled by the repository's GitHub Actions Android toolchain.
This script writes the complete Gradle/Kotlin/manifest project deterministically.
"""
from __future__ import annotations
import argparse
from pathlib import Path

APP_ID = "com.agixresearch.agixat"
APP_URL = "https://agi-xat-20-research-console-b0ead549.base44.app"

FILES = {
    "settings.gradle.kts": """pluginManagement {
    repositories { google(); mavenCentral(); gradlePluginPortal() }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories { google(); mavenCentral() }
}
rootProject.name = "AGI-XAT-2.0"
include(":app")
""",
    "build.gradle.kts": """plugins {
    id("com.android.application") version "8.7.3" apply false
    id("org.jetbrains.kotlin.android") version "2.0.21" apply false
}
""",
    "gradle.properties": """org.gradle.jvmargs=-Xmx2048m -Dfile.encoding=UTF-8
android.useAndroidX=true
kotlin.code.style=official
""",
    "app/build.gradle.kts": """plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}
android {
    namespace = "com.agixresearch.agixat"
    compileSdk = 35
    defaultConfig {
        applicationId = "com.agixresearch.agixat"
        minSdk = 24
        targetSdk = 35
        versionCode = 1
        versionName = "2.0.0"
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
    buildTypes {
        debug { isMinifyEnabled = false }
        release {
            isMinifyEnabled = false
            // CI artifact is a sideloadable release build signed with the
            // standard debug key. Replace with an owner-managed key for Play.
            signingConfig = signingConfigs.getByName("debug")
        }
    }
}
""",
    "app/src/main/AndroidManifest.xml": """<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />
    <application
        android:allowBackup="false"
        android:label="AGI-XAT 2.0"
        android:theme="@android:style/Theme.Material.Light.NoActionBar"
        android:usesCleartextTraffic="false">
        <activity
            android:name=".MainActivity"
            android:configChanges="keyboard|keyboardHidden|orientation|screenSize"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
""",
    "app/src/main/java/com/agixresearch/agixat/MainActivity.kt": """package com.agixresearch.agixat

import android.annotation.SuppressLint
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.webkit.CookieManager
import android.webkit.SslErrorHandler
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import android.webkit.WebChromeClient
import android.widget.Toast
import androidx.activity.ComponentActivity
import android.webkit.SslError

private const val APP_URL = "https://agi-xat-20-research-console-b0ead549.base44.app"

class MainActivity : ComponentActivity() {
    private lateinit var webView: WebView

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        webView = WebView(this)
        webView.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            databaseEnabled = true
            allowFileAccess = false
            allowContentAccess = false
            javaScriptCanOpenWindowsAutomatically = false
            setSupportMultipleWindows(false)
            userAgentString = "$userAgentString AGIXATAndroid/2.0"
        }
        CookieManager.getInstance().apply {
            setAcceptCookie(true)
            setAcceptThirdPartyCookies(webView, true)
        }
        webView.webChromeClient = WebChromeClient()
        webView.webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                val uri = request.url
                val scheme = uri.scheme ?: return true
                if (scheme == "https" && (uri.host == "agi-xat-20-research-console-b0ead549.base44.app" ||
                    uri.host == "base44.app" || uri.host?.endsWith(".base44.app") == true)) {
                    return false
                }
                if (scheme == "http") return true
                return try {
                    startActivity(Intent(Intent.ACTION_VIEW, uri))
                    true
                } catch (_: Exception) { true }
            }

            override fun onReceivedSslError(view: WebView, handler: SslErrorHandler, error: SslError) {
                handler.cancel()
            }
        }
        setContentView(webView)
        if (savedInstanceState == null) webView.loadUrl(APP_URL)
        else webView.restoreState(savedInstanceState)
    }

    override fun onSaveInstanceState(outState: Bundle) {
        webView.saveState(outState)
        super.onSaveInstanceState(outState)
    }

    @Deprecated("Deprecated in Android API")
    override fun onBackPressed() {
        if (::webView.isInitialized && webView.canGoBack()) webView.goBack()
        else super.onBackPressed()
    }

    override fun onDestroy() {
        if (::webView.isInitialized) webView.destroy()
        super.onDestroy()
    }
}
""",
    "README.md": f"""# AGI-XAT 2.0 Android wrapper

This Android app opens the existing published AGI-XAT 2.0 Base44 application in a hardened WebView. It does not replace the Base44 backend or create a second database.

- App ID: `{APP_ID}`
- Start URL: `{APP_URL}`
- Android minimum: 7.0 (API 24)
- Compile/target SDK: 35
- Version: 2.0.0

The app requires an internet connection. It uses Android System WebView for rendering and the existing Base44 authentication/data services. HTTPS certificate errors are rejected; cleartext traffic and local file access are disabled.

GitHub Actions builds a sideloadable APK and publishes it as a workflow artifact. CI uses the standard debug signing key for test installation. This is not a Play Store signing configuration. A physical Android installation and login test remain necessary.
"""
}

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", default="android-build")
    args = parser.parse_args()
    root = Path(args.workspace)
    for rel, content in FILES.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    print(f"Generated {len(FILES)} Android project files at {root.resolve()}")
    print(f"Application ID: {APP_ID}")
    print(f"Start URL: {APP_URL}")

if __name__ == "__main__":
    main()
