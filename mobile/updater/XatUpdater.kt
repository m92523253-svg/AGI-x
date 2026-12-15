package com.xat.mobile

import android.app.Activity
import android.app.AlertDialog
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageInstaller
import android.net.Uri
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.provider.Settings
import android.widget.Toast
import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest
import java.util.concurrent.Executors

/**
 * Release-based self-updater. It only installs APKs published in GitHub Releases,
 * verifies the published SHA-256, and delegates the actual install to Android.
 */
object XatUpdater {
    private const val OWNER = "m92523253-svg"
    private const val REPO = "AGI-x"
    private const val PREFS = "xat_updater"
    private const val PENDING_VERSION = "pending_version"
    private val worker = Executors.newSingleThreadExecutor()

    fun checkOnLaunch(activity: Activity) {
        // Debug APKs are ephemeral-signed and cannot safely update to the stable
        // release certificate. Keep automatic release checks out of debug/test
        // sessions; pure validation helpers remain covered by instrumentation.
        if ((activity.applicationInfo.flags and android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE) != 0) {
            android.util.Log.d("XATUpdater", "Skipping release check in debug-signed build")
            return
        }
        verifyPreviousInstall(activity)
        Handler(Looper.getMainLooper()).postDelayed({
            if (!activity.isFinishing && !activity.isDestroyed) checkForRelease(activity)
        }, 2200L)
    }

    private fun verifyPreviousInstall(activity: Activity) {
        val prefs = activity.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val expected = prefs.getString(PENDING_VERSION, null) ?: return
        val installed = installedVersion(activity)
        if (compareVersions(installed, expected) >= 0) {
            prefs.edit().remove(PENDING_VERSION).apply()
            Toast.makeText(activity, "XAT update verified: $installed", Toast.LENGTH_LONG).show()
        }
    }

    private fun checkForRelease(activity: Activity) {
        worker.execute {
            try {
                val json = JSONObject(readUrl("https://api.github.com/repos/$OWNER/$REPO/releases/latest"))
                if (json.optBoolean("draft") || json.optBoolean("prerelease")) return@execute
                val tag = json.optString("tag_name").removePrefix("v").removePrefix("V")
                if (tag.isBlank() || compareVersions(tag, installedVersion(activity)) <= 0) return@execute

                val assets = json.optJSONArray("assets") ?: return@execute
                var apkUrl: String? = null
                var checksumUrl: String? = null
                for (i in 0 until assets.length()) {
                    val asset = assets.getJSONObject(i)
                    val name = asset.optString("name")
                    val url = asset.optString("browser_download_url")
                    if (name.endsWith(".apk", ignoreCase = true) && url.startsWith("https://")) {
                        val checksum = assets.optJSONObject(i)?.let { _ ->
                            (0 until assets.length()).asSequence()
                                .map { assets.getJSONObject(it) }
                                .firstOrNull { it.optString("name") == "$name.sha256" }
                        }
                        if (checksum != null) {
                            apkUrl = url
                            checksumUrl = checksum.optString("browser_download_url")
                            break
                        }
                    }
                }
                val resolvedApkUrl = apkUrl ?: return@execute
                val resolvedChecksumUrl = checksumUrl ?: return@execute
                if (!resolvedApkUrl.startsWith("https://") || !resolvedChecksumUrl.startsWith("https://")) return@execute
                val releaseName = json.optString("name").ifBlank { "XAT $tag" }
                Handler(Looper.getMainLooper()).post {
                    if (activity.isFinishing || activity.isDestroyed) return@post
                    AlertDialog.Builder(activity)
                        .setTitle("XAT update available")
                        .setMessage("$releaseName is available. XAT will download the APK and verify its SHA-256 before asking Android to install it.")
                        .setNegativeButton("Not now", null)
                        .setPositiveButton("Update") { _, _ ->
                            downloadVerifyAndInstall(activity, tag, resolvedApkUrl, resolvedChecksumUrl)
                        }
                        .show()
                }
            } catch (_: Exception) {
                // Offline, API unavailable, or no valid signed-off release: keep current app usable.
            }
        }
    }

    private fun downloadVerifyAndInstall(
        activity: Activity,
        version: String,
        apkUrl: String,
        checksumUrl: String
    ) {
        worker.execute {
            try {
                val expected = parseSha256Sidecar(readUrl(checksumUrl))

                val apk = File(activity.cacheDir, "xat-update-$version.apk")
                download(apkUrl, apk)
                val actual = sha256(apk)
                require(actual == expected) { "APK SHA-256 verification failed" }

                Handler(Looper.getMainLooper()).post {
                    if (activity.isFinishing || activity.isDestroyed) return@post
                    if (Build.VERSION.SDK_INT >= 26 &&
                        !activity.packageManager.canRequestPackageInstalls()) {
                        AlertDialog.Builder(activity)
                            .setTitle("Allow XAT updates")
                            .setMessage("Android requires your approval to let XAT request app updates. Enable “Allow from this source”, return to XAT, and tap Update again.")
                            .setPositiveButton("Open Android settings") { _, _ ->
                                activity.startActivity(
                                    Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                                        Uri.parse("package:" + activity.packageName))
                                )
                            }
                            .setNegativeButton("Cancel", null)
                            .show()
                    } else {
                        try {
                            installWithAndroid(activity, apk, version)
                        } catch (e: Exception) {
                            Toast.makeText(activity, "Could not start Android installer: ${e.message}", Toast.LENGTH_LONG).show()
                        }
                    }
                }
            } catch (e: Exception) {
                Handler(Looper.getMainLooper()).post {
                    Toast.makeText(activity, "XAT update rejected: ${e.message}", Toast.LENGTH_LONG).show()
                }
            }
        }
    }

    private fun installWithAndroid(activity: Activity, apk: File, version: String) {
        val installer = activity.packageManager.packageInstaller
        val params = PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL)
        params.setAppPackageName(activity.packageName)
        params.setSize(apk.length())
        val sessionId = installer.createSession(params)
        installer.openSession(sessionId).use { session ->
            apk.inputStream().use { input ->
                session.openWrite("xat-update.apk", 0, apk.length()).use { output ->
                    input.copyTo(output)
                    session.fsync(output)
                }
            }
            activity.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
                .edit().putString(PENDING_VERSION, version).apply()
            val callback = Intent(activity, XatInstallResultReceiver::class.java)
            callback.action = activity.packageName + ".UPDATE_STATUS"
            val pending = PendingIntent.getBroadcast(
                activity, sessionId, callback,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_MUTABLE
            )
            session.commit(pending.intentSender)
        }
    }

    private fun installedVersion(context: Context): String {
        @Suppress("DEPRECATION")
        return context.packageManager.getPackageInfo(context.packageName, 0).versionName ?: "0.0.0"
    }

    internal fun compareVersions(a: String, b: String): Int {
        fun components(value: String): List<Int> {
            val core = value.substringBefore("-").removePrefix("v").removePrefix("V")
            val pieces = core.split(".")
            require(pieces.size in 1..4 && pieces.all { it.matches(Regex("\\d+")) }) {
                "Invalid version string"
            }
            return pieces.map { it.toInt() }
        }
        val left = components(a)
        val right = components(b)
        for (i in 0 until maxOf(left.size, right.size)) {
            val delta = (left.getOrElse(i) { 0 }).compareTo(right.getOrElse(i) { 0 })
            if (delta != 0) return delta
        }
        return 0
    }

    internal fun parseSha256Sidecar(content: String): String {
        val value = content.trim().split(Regex("\\s+")).firstOrNull()?.lowercase()
        require(!value.isNullOrBlank() && value.matches(Regex("[a-f0-9]{64}"))) {
            "Invalid SHA-256 manifest"
        }
        return value
    }

    internal fun requireHttpsUrl(value: String): String {
        val uri = Uri.parse(value)
        require(uri.scheme.equals("https", ignoreCase = true) && !uri.host.isNullOrBlank()) {
            "Only absolute HTTPS URLs are allowed"
        }
        return value
    }

    private fun readUrl(url: String): String {
        val connection = URL(requireHttpsUrl(url)).openConnection() as HttpURLConnection
        connection.connectTimeout = 12000
        connection.readTimeout = 20000
        connection.setRequestProperty("User-Agent", "AGI-XAT-Android-Updater")
        connection.setRequestProperty("Accept", "application/vnd.github+json")
        try {
            val response = connection.responseCode
            require(connection.url.protocol.equals("https", ignoreCase = true)) { "Insecure redirect rejected" }
            require(response in 200..299) { "HTTP $response" }
            val maxBytes = 64L * 1024L
            val declared = connection.contentLengthLong
            require(declared < 0L || declared <= maxBytes) { "Release metadata exceeds 64 KB" }
            val output = java.io.ByteArrayOutputStream()
            connection.inputStream.use { input ->
                val buffer = ByteArray(4096)
                var total = 0L
                while (true) {
                    val count = input.read(buffer)
                    if (count < 0) break
                    total += count
                    require(total <= maxBytes) { "Release metadata exceeds 64 KB" }
                    output.write(buffer, 0, count)
                }
            }
            return output.toString(Charsets.UTF_8.name())
        } finally {
            connection.disconnect()
        }
    }

    private fun download(url: String, destination: File) {
        val connection = URL(requireHttpsUrl(url)).openConnection() as HttpURLConnection
        connection.connectTimeout = 15000
        connection.readTimeout = 30000
        connection.setRequestProperty("User-Agent", "AGI-XAT-Android-Updater")
        try {
            val response = connection.responseCode
            require(connection.url.protocol.equals("https", ignoreCase = true)) { "Insecure APK redirect rejected" }
            require(response in 200..299) { "APK download HTTP $response" }
            val maxBytes = 25L * 1024L * 1024L
            val declared = connection.contentLengthLong
            require(declared in 1024L..maxBytes) { "APK size is missing or exceeds 25 MB" }
            connection.inputStream.use { input ->
                destination.outputStream().use { output ->
                    val buffer = ByteArray(8192)
                    var total = 0L
                    while (true) {
                        val count = input.read(buffer)
                        if (count < 0) break
                        total += count
                        require(total <= maxBytes) { "APK exceeds 25 MB download limit" }
                        output.write(buffer, 0, count)
                    }
                }
            }
            require(destination.length() == declared) { "Downloaded APK size does not match server metadata" }
        } finally {
            connection.disconnect()
        }
    }

    private fun sha256(file: File): String {
        val digest = MessageDigest.getInstance("SHA-256")
        file.inputStream().use { input ->
            val buffer = ByteArray(8192)
            while (true) {
                val count = input.read(buffer)
                if (count < 0) break
                digest.update(buffer, 0, count)
            }
        }
        return digest.digest().joinToString("") { "%02x".format(it) }
    }
}

class XatInstallResultReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val status = intent.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE)
        if (status == PackageInstaller.STATUS_PENDING_USER_ACTION) {
            val confirmation = intent.getParcelableExtra(Intent.EXTRA_INTENT) as? Intent
            if (confirmation != null) {
                confirmation.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                context.startActivity(confirmation)
            }
        } else if (status == PackageInstaller.STATUS_SUCCESS) {
            Toast.makeText(context, "XAT update installed. Reopen XAT to verify the installed version.", Toast.LENGTH_LONG).show()
        } else if (status != PackageInstaller.STATUS_PENDING_USER_ACTION) {
            val message = intent.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE) ?: "Installation was not completed"
            Toast.makeText(context, "XAT update: $message", Toast.LENGTH_LONG).show()
        }
    }
}
