package com.xat.mobile

import org.json.JSONObject
import java.io.BufferedReader
import java.io.InputStreamReader
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.TreeMap

internal data class ResearchSource(
    val title: String, val url: String, val snippet: String,
    val publisher: String, val retrievedAt: String, val sourceType: String
)

/** Public-source search only. No credentials or provider secrets are embedded in the APK. */
internal object ResearchSearch {
    fun web(query: String): List<ResearchSource> {
        val html = request("https://html.duckduckgo.com/html/?q=" + URLEncoder.encode(query, "UTF-8"))
        val anchors = Regex("(?is)<a[^>]*class=[\"'][^\"']*result__a[^\"']*[\"'][^>]*href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>")
        val snippets = Regex("(?is)<(?:a|div)[^>]*class=[\"'][^\"']*result__snippet[^\"']*[\"'][^>]*>(.*?)</(?:a|div)>")
            .findAll(html).map { clean(it.groupValues[1]) }.toList()
        val seen = HashSet<String>()
        return anchors.findAll(html).mapNotNull { match ->
            val href = decodeRedirect(clean(match.groupValues[1]))
            if (!href.startsWith("https://") && !href.startsWith("http://")) return@mapNotNull null
            if (!seen.add(href)) return@mapNotNull null
            val host = runCatching { URL(href).host }.getOrDefault("web source")
            ResearchSource(clean(match.groupValues[2]).ifBlank { href }, href,
                snippets.getOrNull(seen.size - 1).orEmpty(), host, now(), "web")
        }.take(10).toList()
    }

    fun papers(query: String): List<ResearchSource> {
        val endpoint = "https://api.openalex.org/works?search=" + URLEncoder.encode(query, "UTF-8") +
            "&per-page=10&select=id,doi,title,publication_year,authorships,primary_location,abstract_inverted_index"
        val works = JSONObject(request(endpoint)).optJSONArray("results") ?: return emptyList()
        val out = ArrayList<ResearchSource>()
        for (i in 0 until works.length()) {
            val item = works.optJSONObject(i) ?: continue
            val title = item.optString("title").ifBlank { "Untitled research paper" }
            val doi = item.optString("doi")
            val landing = item.optJSONObject("primary_location")?.optString("landing_page_url").orEmpty()
            val url = when {
                doi.startsWith("http") -> doi
                landing.startsWith("http") -> landing
                item.optString("id").startsWith("http") -> item.optString("id")
                else -> continue
            }
            val authors = item.optJSONArray("authorships")
            val author = if (authors != null && authors.length() > 0)
                authors.optJSONObject(0)?.optJSONObject("author")?.optString("display_name").orEmpty() else ""
            val year = item.optString("publication_year", "Year unknown")
            val abstract = abstractText(item.optJSONObject("abstract_inverted_index"))
            out.add(ResearchSource(title, url, listOf(author, year, abstract).filter { it.isNotBlank() }.joinToString(" · "),
                "OpenAlex", now(), "paper"))
        }
        return out
    }

    private fun request(address: String): String {
        val connection = URL(address).openConnection() as HttpURLConnection
        connection.requestMethod = "GET"
        connection.connectTimeout = 12000
        connection.readTimeout = 18000
        connection.setRequestProperty("User-Agent", "XAT-Research/0.3 public-source-search")
        connection.setRequestProperty("Accept", "text/html,application/json")
        try {
            val code = connection.responseCode
            if (code !in 200..299) throw IllegalStateException("Search provider returned HTTP $code")
            val output = StringBuilder()
            BufferedReader(InputStreamReader(connection.inputStream, Charsets.UTF_8)).use { reader ->
                val buffer = CharArray(8192); var total = 0
                while (true) {
                    val n = reader.read(buffer); if (n < 0) break
                    total += n
                    if (total > 1500000) throw IllegalStateException("Search response exceeded the 1.5 MB limit")
                    output.append(buffer, 0, n)
                }
            }
            return output.toString()
        } finally { connection.disconnect() }
    }

    private fun decodeRedirect(value: String): String {
        val decoded = htmlDecode(value)
        val target = Regex("[?&]uddg=([^&]+)").find(decoded)?.groupValues?.get(1)
        return if (target == null) decoded else runCatching { java.net.URLDecoder.decode(target, "UTF-8") }.getOrDefault(decoded)
    }
    private fun clean(value: String): String = htmlDecode(value.replace(Regex("(?is)<script.*?</script>|<style.*?</style>"), "")
        .replace(Regex("<[^>]+>"), " ")).replace(Regex("\\s+"), " ").trim()
    private fun htmlDecode(value: String) = value.replace("&amp;", "&").replace("&quot;", "\"")
        .replace("&#39;", "'").replace("&lt;", "<").replace("&gt;", ">")
    private fun now() = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss'Z'", Locale.US).format(Date())
    private fun abstractText(index: JSONObject?): String {
        if (index == null) return ""
        val words = TreeMap<Int, String>(); val keys = index.keys()
        while (keys.hasNext()) {
            val word = keys.next(); val positions = index.optJSONArray(word) ?: continue
            for (i in 0 until positions.length()) words[positions.optInt(i)] = word
        }
        return words.values.joinToString(" ").take(700)
    }
}
