package com.xat.mobile

import android.app.Activity
import android.app.AlertDialog
import android.app.DownloadManager
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.os.Environment
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.view.inputmethod.EditorInfo
import android.view.inputmethod.InputMethodManager
import android.webkit.CookieManager
import android.webkit.DownloadListener
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Button
import android.widget.EditText
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.TextView
import android.widget.Toast
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.net.URLEncoder
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/** XAT's embedded Chromium/WebView browser. Browser data is stored locally on device. */
class BrowserActivity : Activity() {
    private data class Entry(val title: String, val url: String, val time: Long)
    private data class Tab(val id: Int, var title: String, var url: String, val view: WebView)

    private val prefs by lazy { getSharedPreferences("xat_browser", Context.MODE_PRIVATE) }
    private val tabs = mutableListOf<Tab>()
    private var activeTab = 0
    private var nextTabId = 1
    private lateinit var root: LinearLayout
    private lateinit var address: EditText
    private lateinit var webHost: FrameLayout
    private lateinit var progress: ProgressBar
    private lateinit var tabStrip: LinearLayout
    private var desktopMode = false
    private var pendingFileCallback: android.webkit.ValueCallback<Array<Uri>>? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        buildChrome()
        createTab(prefs.getString("last_url", HOME_URL) ?: HOME_URL)
    }

    private fun buildChrome() {
        root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setBackgroundColor(0xFF101318.toInt()) }
        val top = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL; setPadding(8, 6, 8, 4) }
        val back = button("‹") { current()?.view?.let { if (it.canGoBack()) it.goBack() } }
        val forward = button("›") { current()?.view?.let { if (it.canGoForward()) it.goForward() } }
        val reload = button("↻") { current()?.view?.reload() }
        address = EditText(this).apply {
            isSingleLine = true; hint = "Search or enter address"; textSize = 14f
            setTextColor(0xFFFFFFFF.toInt()); setHintTextColor(0xFF9AA4B2.toInt())
            setBackgroundColor(0xFF252B34.toInt()); setPadding(12, 8, 12, 8)
            imeOptions = EditorInfo.IME_ACTION_GO
            setOnEditorActionListener { _, action, _ ->
                if (action == EditorInfo.IME_ACTION_GO || action == EditorInfo.IME_ACTION_DONE) { navigate(text.toString()); true } else false
            }
        }
        top.addView(back, LinearLayout.LayoutParams(38, 44))
        top.addView(forward, LinearLayout.LayoutParams(38, 44))
        top.addView(address, LinearLayout.LayoutParams(0, 44, 1f))
        top.addView(reload, LinearLayout.LayoutParams(38, 44))
        top.addView(button("+") { createTab(HOME_URL) }, LinearLayout.LayoutParams(38, 44))
        root.addView(top)

        progress = ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal).apply { max = 100; progress = 0 }
        root.addView(progress, LinearLayout.LayoutParams(-1, 3))
        tabStrip = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; setPadding(4, 2, 4, 2) }
        root.addView(tabStrip, LinearLayout.LayoutParams(-1, 36))
        webHost = FrameLayout(this)
        root.addView(webHost, LinearLayout.LayoutParams(-1, 0, 1f))

        val bottom = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER; setPadding(2, 3, 2, 4) }
        bottom.addView(button("Home") { navigate(HOME_URL) }, weight())
        bottom.addView(button("Find") { findOnPage() }, weight())
        bottom.addView(button("Save") { savePage() }, weight())
        bottom.addView(button("★") { toggleBookmark() }, weight())
        bottom.addView(button("Tabs") { showTabs() }, weight())
        bottom.addView(button("Menu") { showBrowserMenu() }, weight())
        root.addView(bottom)
        setContentView(root)
    }

    private fun weight() = LinearLayout.LayoutParams(0, 42, 1f)
    private fun button(text: String, action: () -> Unit) = Button(this).apply {
        this.text = text; isAllCaps = false; textSize = 12f
        setPadding(2, 0, 2, 0); setOnClickListener { action() }
    }

    private fun createTab(url: String) {
        if (tabs.size >= 12) { toast("Maximum 12 tabs"); return }
        val web = WebView(this)
        web.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            databaseEnabled = true
            loadsImagesAutomatically = true
            javaScriptCanOpenWindowsAutomatically = false
            setSupportMultipleWindows(false)
            builtInZoomControls = true
            displayZoomControls = false
            useWideViewPort = true
            loadWithOverviewMode = true
            cacheMode = WebSettings.LOAD_DEFAULT
            safeBrowsingEnabled = true
            userAgentString = WebSettings.getDefaultUserAgent(this@BrowserActivity)
        }
        web.webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                val target = request.url
                return when (target.scheme?.lowercase(Locale.ROOT)) {
                    "http", "https" -> false
                    "mailto", "tel", "sms" -> { runCatching { startActivity(Intent(Intent.ACTION_VIEW, target)) }; true }
                    else -> true
                }
            }
            override fun onPageStarted(view: WebView, url: String, favicon: android.graphics.Bitmap?) {
                if (current()?.view === view) {
                    address.setText(url); progress.visibility = View.VISIBLE; progress.progress = 0
                }
            }
            override fun onPageFinished(view: WebView, url: String) {
                val tab = currentFor(view) ?: return
                tab.url = url; tab.title = view.title?.take(80) ?: url
                address.setText(url); progress.visibility = View.GONE
                prefs.edit().putString("last_url", url).apply()
                addHistory(tab.title, url); refreshTabs()
            }
        }
        web.webChromeClient = object : WebChromeClient() {
            override fun onProgressChanged(view: WebView, newProgress: Int) { progress.progress = newProgress }
            override fun onReceivedTitle(view: WebView, title: String?) {
                currentFor(view)?.let { it.title = title ?: it.url; refreshTabs() }
            }
            override fun onShowFileChooser(view: WebView, callback: android.webkit.ValueCallback<Array<Uri>>, params: FileChooserParams): Boolean {
                pendingFileCallback?.onReceiveValue(null); pendingFileCallback = callback
                return try {
                    @Suppress("DEPRECATION")
                    startActivityForResult(params.createIntent(), FILE_PICKER_REQUEST)
                    true
                } catch (_: Exception) { pendingFileCallback = null; false }
            }
        }
        web.setDownloadListener(DownloadListener { downloadUrl, userAgent, contentDisposition, mimeType, _ ->
            enqueueDownload(downloadUrl, userAgent, contentDisposition, mimeType)
        })
        val tab = Tab(nextTabId++, "New tab", url, web)
        current()?.view?.visibility = View.GONE
        tabs.add(tab); activeTab = tabs.lastIndex
        webHost.addView(web, FrameLayout.LayoutParams(-1, -1))
        web.loadUrl(url); refreshTabs()
    }

    private fun current() = tabs.getOrNull(activeTab)
    private fun currentFor(view: WebView) = tabs.firstOrNull { it.view === view }

    private fun switchTab(index: Int) {
        if (index !in tabs.indices) return
        current()?.view?.visibility = View.GONE
        activeTab = index
        current()?.view?.visibility = View.VISIBLE
        address.setText(current()?.url ?: "")
        refreshTabs()
    }

    private fun closeTab(index: Int) {
        if (index !in tabs.indices) return
        val removed = tabs.removeAt(index)
        webHost.removeView(removed.view); removed.view.stopLoading(); removed.view.destroy()
        if (tabs.isEmpty()) createTab(HOME_URL) else switchTab((index.coerceAtMost(tabs.lastIndex)))
        refreshTabs()
    }

    private fun refreshTabs() {
        if (!::tabStrip.isInitialized) return
        tabStrip.removeAllViews()
        tabs.forEachIndexed { index, tab ->
            val label = Button(this).apply {
                text = (if (index == activeTab) "● " else "") + tab.title.take(12)
                isAllCaps = false; textSize = 10f; setPadding(4, 0, 4, 0)
                setOnClickListener { switchTab(index) }
                setOnLongClickListener { closeTab(index); true }
            }
            tabStrip.addView(label, LinearLayout.LayoutParams(0, 32, 1f))
        }
    }

    private fun navigate(input: String) {
        val raw = input.trim()
        if (raw.isEmpty()) return
        val url = when {
            raw.matches(Regex("(?i)^https?://.*")) -> raw
            raw.contains(" ") || !raw.contains(".") -> "https://html.duckduckgo.com/html/?q=" + URLEncoder.encode(raw, "UTF-8")
            else -> "https://$raw"
        }
        runCatching { Uri.parse(url) }.onFailure { toast("Invalid address"); return }
        (getSystemService(INPUT_METHOD_SERVICE) as InputMethodManager).hideSoftInputFromWindow(address.windowToken, 0)
        current()?.view?.loadUrl(url)
    }

    private fun addHistory(title: String, url: String) {
        val list = readEntries("history")
        list.removeAll { it.url == url }
        list.add(0, Entry(title, url, System.currentTimeMillis()))
        writeEntries("history", list.take(500))
    }

    private fun readEntries(key: String): MutableList<Entry> {
        val json = runCatching { JSONArray(prefs.getString(key, "[]")) }.getOrElse { JSONArray() }
        val out = mutableListOf<Entry>()
        for (i in 0 until json.length()) runCatching {
            val item = json.getJSONObject(i)
            out.add(Entry(item.optString("title"), item.optString("url"), item.optLong("time")))
        }
        return out
    }

    private fun writeEntries(key: String, entries: List<Entry>) {
        val json = JSONArray()
        entries.forEach { json.put(JSONObject().put("title", it.title).put("url", it.url).put("time", it.time)) }
        prefs.edit().putString(key, json.toString()).apply()
    }

    private fun toggleBookmark() {
        val tab = current() ?: return
        val list = readEntries("bookmarks")
        val existing = list.indexOfFirst { it.url == tab.url }
        if (existing >= 0) { list.removeAt(existing); toast("Bookmark removed") }
        else { list.add(0, Entry(tab.title, tab.url, System.currentTimeMillis())); toast("Page bookmarked") }
        writeEntries("bookmarks", list)
    }

    private fun savePage() {
        val tab = current() ?: return
        val dir = File(filesDir, "saved-pages").apply { mkdirs() }
        val safeName = "page-" + System.currentTimeMillis()
        tab.view.saveWebArchive(File(dir, "$safeName.mhtml").absolutePath, false) { path ->
            runOnUiThread { toast(if (path != null) "Page saved for offline reading" else "Could not save this page") }
        }
    }

    private fun enqueueDownload(url: String, userAgent: String, disposition: String, mime: String) {
        runCatching {
            val filename = android.webkit.URLUtil.guessFileName(url, disposition, mime)
            val request = DownloadManager.Request(Uri.parse(url))
                .setTitle(filename)
                .setDescription("Downloading with XAT Browser")
                .setMimeType(mime)
                .addRequestHeader("User-Agent", userAgent)
                .addRequestHeader("Cookie", CookieManager.getInstance().getCookie(url) ?: "")
                .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
                .setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, filename)
            (getSystemService(DOWNLOAD_SERVICE) as DownloadManager).enqueue(request)
            toast("Download started: $filename")
        }.onFailure { toast("Download failed: ${it.message}") }
    }

    private fun showBrowserMenu() {
        val items = arrayOf("History", "Bookmarks", "Downloads", "Clear history", "Desktop site: " + if (desktopMode) "On" else "Off", "Clear cache and cookies", "Browser settings")
        AlertDialog.Builder(this).setTitle("XAT Browser").setItems(items) { _, which ->
            when (which) {
                0 -> showEntries("history", "History")
                1 -> showEntries("bookmarks", "Bookmarks")
                2 -> showDownloads()
                3 -> AlertDialog.Builder(this).setMessage("Clear all browsing history?").setNegativeButton("Cancel", null).setPositiveButton("Clear") { _, _ -> writeEntries("history", emptyList()); current()?.view?.clearHistory(); toast("History cleared") }.show()
                4 -> { desktopMode = !desktopMode; current()?.view?.settings?.userAgentString = if (desktopMode) DESKTOP_UA else WebSettings.getDefaultUserAgent(this); current()?.view?.reload() }
                5 -> { tabs.forEach { it.view.clearCache(true); it.view.clearFormData() }; CookieManager.getInstance().removeAllCookies(null); CookieManager.getInstance().flush(); toast("Cache and cookies cleared") }
                6 -> showSettings()
            }
        }.show()
    }

    private fun showEntries(key: String, title: String) {
        val entries = readEntries(key)
        if (entries.isEmpty()) { toast("No $title entries"); return }
        val labels = entries.map { it.title + "\n" + it.url }.toTypedArray()
        AlertDialog.Builder(this).setTitle(title).setItems(labels) { _, index ->
            if (key == "history") navigate(entries[index].url) else navigate(entries[index].url)
        }.setNeutralButton(if (key == "bookmarks") "Clear bookmarks" else "Close") { _, _ ->
            if (key == "bookmarks") writeEntries("bookmarks", emptyList())
        }.show()
    }

    private fun showDownloads() {
        val manager = getSystemService(DOWNLOAD_SERVICE) as DownloadManager
        val cursor = manager.query(DownloadManager.Query())
        val labels = mutableListOf<String>()
        cursor.use {
            while (it.moveToNext()) labels.add(it.getString(it.getColumnIndexOrThrow(DownloadManager.COLUMN_TITLE)) + " — " +
                it.getLong(it.getColumnIndexOrThrow(DownloadManager.COLUMN_BYTES_DOWNLOADED_SO_FAR)) + " bytes")
        }
        AlertDialog.Builder(this).setTitle("Downloads").setItems(labels.toTypedArray(), null)
            .setPositiveButton("Open downloads folder") { _, _ ->
                runCatching { startActivity(Intent(DownloadManager.ACTION_VIEW_DOWNLOADS)) }
            }.setNegativeButton("Close", null).show()
    }

    private fun showTabs() {
        if (tabs.isEmpty()) return
        val labels = tabs.map { it.title }.toTypedArray()
        AlertDialog.Builder(this).setTitle("Tabs — long-press a tab to close").setItems(labels) { _, which -> switchTab(which) }
            .setPositiveButton("New tab") { _, _ -> createTab(HOME_URL) }.show()
    }

    private fun showSettings() {
        val options = arrayOf("JavaScript: enabled", "Cookies: enabled", "Text size: 100%", "Open current page externally")
        AlertDialog.Builder(this).setTitle("Browser settings").setItems(options) { _, which ->
            val settings = current()?.view?.settings ?: return@setItems
            when (which) {
                0 -> { settings.javaScriptEnabled = !settings.javaScriptEnabled; toast("JavaScript " + if (settings.javaScriptEnabled) "enabled" else "disabled") }
                1 -> { CookieManager.getInstance().setAcceptCookie(!CookieManager.getInstance().acceptCookie()); toast("Cookie preference updated") }
                2 -> { settings.textZoom = if (settings.textZoom >= 150) 100 else settings.textZoom + 25; toast("Text size: ${settings.textZoom}%") }
                3 -> current()?.url?.let { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(it))) }
            }
        }.show()
    }

    private fun findOnPage() {
        val input = EditText(this).apply { hint = "Find text on this page" }
        AlertDialog.Builder(this).setTitle("Find in page").setView(input).setPositiveButton("Find") { _, _ ->
            val query = input.text.toString()
            current()?.view?.findAllAsync(query)
        }.setNeutralButton("Next") { _, _ -> current()?.view?.findNext(true) }.setNegativeButton("Close") { _, _ -> current()?.view?.clearMatches() }.show()
    }

    private fun toast(message: String) = Toast.makeText(this, message, Toast.LENGTH_SHORT).show()

    @Deprecated("Deprecated in Android API; retained for WebView file chooser compatibility")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == FILE_PICKER_REQUEST) {
            val result = if (resultCode == Activity.RESULT_OK && data != null) WebChromeClient.FileChooserParams.parseResult(resultCode, data) else null
            pendingFileCallback?.onReceiveValue(result); pendingFileCallback = null
        }
    }

    @Suppress("DEPRECATION")
    override fun onBackPressed() {
        val web = current()?.view
        if (web?.canGoBack() == true) web.goBack() else if (tabs.size > 1) closeTab(activeTab) else super.onBackPressed()
    }

    override fun onDestroy() {
        tabs.forEach { it.view.stopLoading(); it.view.destroy() }
        tabs.clear()
        super.onDestroy()
    }

    companion object {
        private const val HOME_URL = "https://html.duckduckgo.com/"
        private const val FILE_PICKER_REQUEST = 7301
        private const val DESKTOP_UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
}
