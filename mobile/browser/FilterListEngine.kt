package com.xat.mobile

import android.content.Context
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.CopyOnWriteArrayList
import java.util.regex.Pattern

/** Bounded Adblock Plus-style network filter subset for Android WebView. Unsupported syntax is ignored. */
internal class FilterListEngine(context: Context) {
    private val directory = File(context.filesDir, "xat-filters").apply { mkdirs() }
    private data class Rule(val regex: Pattern, val exception: Boolean, val thirdParty: Boolean?)
    private val rules = CopyOnWriteArrayList<Rule>()
    private val sources = listOf("https://easylist.to/easylist/easylist.txt", "https://easylist.to/easylist/easyprivacy.txt")
    init { loadSaved() }

    fun shouldBlock(requestUrl: String, pageUrl: String?, headers: Map<String, String>): Boolean {
        val requestHost = host(requestUrl)
        if (requestHost.isBlank()) return false
        val pageHost = host(pageUrl.orEmpty())
        val thirdParty = pageHost.isNotBlank() && !sameSite(requestHost, pageHost)
        val matching = rules.filter { it.thirdParty == null || it.thirdParty == thirdParty }
            .filter { it.regex.matcher(requestUrl).find() }
        if (matching.any { it.exception }) return false
        return matching.any { !it.exception }
    }

    fun update(onComplete: (String) -> Unit) {
        Thread {
            try {
                var total = 0
                var parsed = 0
                for ((index, source) in sources.withIndex()) {
                    val connection = URL(source).openConnection() as HttpURLConnection
                    connection.connectTimeout = 15000; connection.readTimeout = 20000
                    connection.setRequestProperty("User-Agent", "XAT-Browser/0.5 filter-list updater")
                    try {
                        val code = connection.responseCode
                        require(code in 200..299) { "Filter source returned HTTP $code" }
                        val output = StringBuilder()
                        connection.inputStream.bufferedReader().useLines { lines ->
                            lines.take(150000).forEach { line -> if (output.length < 6_000_000) output.append(line).append('\n') }
                        }
                        require(output.isNotEmpty()) { "Empty filter list" }
                        val temp = File(directory, "list-$index.tmp"); temp.writeText(output.toString())
                        val target = File(directory, "list-$index.txt")
                        if (target.exists()) target.delete()
                        check(temp.renameTo(target)) { "Could not activate downloaded filter list" }
                        total += output.length; parsed += parse(output.toString())
                    } finally { connection.disconnect() }
                }
                loadSaved()
                onComplete("Updated $parsed supported rules from two lists (" + (total / 1024) + " KB).")
            } catch (e: Exception) {
                onComplete("Filter update failed; last saved rules remain active. " + e.message)
            }
        }.start()
    }

    private fun loadSaved() {
        val loaded = ArrayList<Rule>()
        for (i in sources.indices) {
            val file = File(directory, "list-$i.txt")
            if (file.exists() && file.length() <= 6_000_000) runCatching { loaded.addAll(parseRules(file.readLines())) }
        }
        rules.clear(); rules.addAll(loaded)
    }
    private fun parse(text: String): Int = parseRules(text.lineSequence().toList()).size
    private fun parseRules(lines: List<String>): List<Rule> {
        val result = ArrayList<Rule>()
        for (raw in lines) {
            var line = raw.trim()
            if (line.isEmpty() || line.startsWith("!") || line.startsWith("[") || "##" in line || "#@#" in line) continue
            val exception = line.startsWith("@@")
            if (exception) line = line.removePrefix("@@")
            val optionIndex = line.indexOf('$')
            val options = if (optionIndex >= 0) line.substring(optionIndex + 1) else ""
            if (optionIndex >= 0) line = line.substring(0, optionIndex)
            val thirdParty = when { "third-party" in options -> true; "~third-party" in options -> false; else -> null }
            if (line.isBlank() || line.length > 500) continue
            val expression = toRegex(line) ?: continue
            runCatching { result.add(Rule(Pattern.compile(expression, Pattern.CASE_INSENSITIVE), exception, thirdParty)) }
        }
        return result
    }
    private fun toRegex(source: String): String? {
        var value = source
        val prefix = when { value.startsWith("||") -> { value = value.drop(2); "^https?://([^/]+\\.)?" }; value.startsWith("|") -> { value = value.drop(1); "^" }; else -> "" }
        val suffix = value.endsWith("|"); if (suffix) value = value.dropLast(1)
        val out = StringBuilder(prefix)
        for (ch in value) when (ch) {
            '*' -> out.append(".*")
            '^' -> out.append("(?:[^A-Za-z0-9_.%-]|$)")
            else -> { if (ch in ".[]{}()+-?\\^$|") out.append('\\'); out.append(ch) }
        }
        if (suffix) out.append('$')
        return out.toString()
    }
    private fun host(value: String): String = runCatching { URL(value).host.lowercase() }.getOrDefault("")
    private fun sameSite(a: String, b: String): Boolean {
        fun root(h: String): String { val p=h.split('.').filter { it.isNotBlank() }; return if(p.size<2) h else p.takeLast(2).joinToString(".") }
        return root(a)==root(b)
    }
}