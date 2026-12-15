package com.xat.mobile

import android.app.Activity
import android.app.AlertDialog
import android.content.ClipData
import android.content.ClipboardManager
import android.content.ContentValues
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.os.Bundle
import android.view.Gravity
import android.view.ViewGroup
import android.widget.*
import android.database.sqlite.SQLiteDatabase
import org.json.JSONArray
import org.json.JSONObject
import java.security.MessageDigest
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.UUID

/** User-mediated, local-first XACB bridge. No ChatGPT internals, network, shell or arbitrary code execution. */
class XacbActivity : Activity() {
    private lateinit var db: SQLiteDatabase
    private lateinit var input: EditText
    private lateinit var output: TextView
    private val pendingRequestIds = mutableSetOf<String>()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        db = openOrCreateDatabase("xat-research-vault.db", Context.MODE_PRIVATE, null)
        db.execSQL("CREATE TABLE IF NOT EXISTS xacb_audit (audit_id TEXT PRIMARY KEY, request_id TEXT NOT NULL UNIQUE, command TEXT NOT NULL, status TEXT NOT NULL, request_sha256 TEXT NOT NULL, result_json TEXT NOT NULL, created_at TEXT NOT NULL)")
        buildUi()
        acceptShare(intent)
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        acceptShare(intent)
    }

    private fun buildUi() {
        val root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(18, 22, 18, 18); setBackgroundColor(Color.rgb(9,9,10)) }
        root.addView(TextView(this).apply { text = "XACB  /  CONTROL BRIDGE"; textSize = 22f; setTextColor(Color.WHITE) })
        root.addView(TextView(this).apply { text = "User-mediated ChatGPT handoff · local commands · approval-gated writes"; textSize = 12f; setTextColor(Color.LTGRAY); setPadding(0,4,0,12) })
        input = EditText(this).apply { contentDescription = "xacb_input"; tag = "xacb_input"; hint = "Paste XACB JSON here, or share text to XAT…"; setTextColor(Color.WHITE); setHintTextColor(Color.GRAY); minLines = 7; gravity = Gravity.TOP; setPadding(12,12,12,12); setBackgroundColor(Color.rgb(28,28,30)) }
        root.addView(input, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f))
        button(root, "Process command") { process() }
        button(root, "Prepare ChatGPT handoff") { sharePrompt() }
        button(root, "Copy result") { copyResult() }
        button(root, "Share result with ChatGPT") { shareResult() }
        button(root, "Show recent audit records") { showAudit() }
        output = TextView(this).apply { contentDescription = "xacb_output"; tag = "xacb_output"; text = "Bridge ready. No command has been executed."; textSize = 12f; setTextColor(Color.LTGRAY); setPadding(0,12,0,0) }
        root.addView(ScrollView(this).apply { addView(output) }, LinearLayout.LayoutParams(-1, 0, 1f))
        setContentView(root)
    }

    private fun button(root: LinearLayout, title: String, action: () -> Unit) {
        root.addView(Button(this).apply { text = title; contentDescription = "xacb_button_" + title; tag = "xacb_button_" + title; isAllCaps = false; setOnClickListener { action() } })
    }

    private fun acceptShare(source: Intent?) {
        if (source?.action != Intent.ACTION_SEND) return
        val text = source.getCharSequenceExtra(Intent.EXTRA_TEXT)?.toString().orEmpty()
        if (text.isNotBlank()) {
            input.setText(text.take(MAX_INPUT))
            output.text = "Shared text received. Nothing has been executed. Review it, then tap Process command."
        }
    }

    private fun sharePrompt() {
        val prompt = """Prepare one JSON command for XAT's XACB-001 local bridge. Return JSON only, no Markdown.
Protocol: xacb.v1. Schema: {"protocol":"xacb.v1","request_id":"UUID","command":"...","arguments":{}}
Allowed commands:
system.status {}
memory.search {"query":"..."}
evidence.search {"query":"..."}
benchmark.list {}
memory.add {"title":"...","body":"...","tags":"..."}
research.note.add {"title":"...","body":"...","tags":"..."}
Use a fresh UUID request_id. Never request shell, arbitrary code, credentials, network access, hidden app data or permission changes. Search queries <=200 chars; titles <=120; bodies <=4000; tags <=200. XAT requires human confirmation for writes."""
        val send = Intent(Intent.ACTION_SEND).apply { type = "text/plain"; putExtra(Intent.EXTRA_TEXT, prompt) }
        startActivity(Intent.createChooser(send, "Send XAT task to ChatGPT"))
    }

    private fun process() {
        val raw = input.text.toString()
        if (raw.isBlank() || raw.length > MAX_INPUT) { show(error("invalid_input", "Input must contain 1–16000 characters.")); return }
        val req = try { JSONObject(raw) } catch (_: Exception) { show(error("invalid_json", "Invalid JSON. Nothing executed.")); return }
        if (req.optString("protocol") != PROTOCOL) { show(error("protocol", "Expected xacb.v1.")); return }
        val id = req.optString("request_id")
        if (!UUID_REGEX.matches(id)) { show(error("request_id", "request_id must be a UUID.")); return }
        val topKeys = req.keys()
        while (topKeys.hasNext()) {
            val key = topKeys.next()
            if (key !in setOf("protocol", "request_id", "command", "arguments")) {
                show(error("unknown_field", "Unexpected request field: " + key)); return
            }
        }
        val command = req.optString("command")
        if (req.has("arguments") && req.opt("arguments") !is JSONObject) {
            show(error("invalid_arguments", "arguments must be a JSON object.")); return
        }
        val args = req.optJSONObject("arguments") ?: JSONObject()
        val allowedArgs = when (command) {
            "memory.search", "evidence.search" -> setOf("query")
            "memory.add", "research.note.add" -> setOf("title", "body", "tags")
            "system.status", "benchmark.list" -> emptySet()
            else -> emptySet()
        }
        val argKeys = args.keys()
        while (argKeys.hasNext()) {
            val key = argKeys.next()
            if (key !in allowedArgs) {
                show(error("unknown_argument", "Unexpected argument for " + command + ": " + key)); return
            }
        }
        val digest = sha256(raw)
        val prior = db.rawQuery("SELECT result_json FROM xacb_audit WHERE request_id=?", arrayOf(id))
        if (prior.moveToFirst()) {
            val previous = prior.getString(0); prior.close()
            show(JSONObject(previous).put("replayed", true)); return
        }
        prior.close()
        if (!pendingRequestIds.add(id)) { show(error("request_pending", "This request is already awaiting processing.")); return }
        if (command == "memory.add" || command == "research.note.add") {
            AlertDialog.Builder(this).setTitle("Approve XAT write?")
                .setMessage("Save this model-proposed content to local XAT storage?\n\nTitle: " + args.optString("title").take(120) + "\n\nContent preview: " + args.optString("body").take(500) + "\n\nSaved records remain unverified.")
                .setNegativeButton("Reject") { _, _ ->
                    pendingRequestIds.remove(id)
                    record(id, command, "rejected", digest, error("approval_denied", "User rejected the write."))
                }
                .setPositiveButton("Approve") { _, _ ->
                    executeAndRecord(id, command, digest) { execute(command, args) }
                    pendingRequestIds.remove(id)
                }.setOnCancelListener { pendingRequestIds.remove(id) }.show()
        } else {
            executeAndRecord(id, command, digest) { execute(command, args) }
            pendingRequestIds.remove(id)
        }
    }

    private fun execute(command: String, args: JSONObject): JSONObject = try {
        when (command) {
            "system.status" -> JSONObject().put("ok", true).put("app", "XAT").put("bridge", PROTOCOL)
                .put("storage", "local_sqlite").put("network_access", false)
                .put("runs", count("runs")).put("attempts", count("attempts"))
                .put("memories", countEntries("memory")).put("notes", countEntries("note"))
            "memory.search" -> search("memory", args.optString("query"))
            "evidence.search" -> search("evidence", args.optString("query"))
            "benchmark.list" -> benchmarks()
            "memory.add" -> save("memory", args)
            "research.note.add" -> save("note", args)
            else -> error("command_not_allowed", "Command is not allowlisted: " + command)
        }
    } catch (e: Exception) { error("execution_error", e.message ?: "Command failed.") }

    private fun search(kind: String, query: String): JSONObject {
        require(query.length <= 200) { "Query exceeds 200 characters." }
        val rows = JSONArray()
        val c = db.rawQuery("SELECT id,title,body,tags,created_at,source,verified FROM entries WHERE kind=? AND (title LIKE ? OR body LIKE ? OR tags LIKE ?) ORDER BY created_at DESC LIMIT 10",
            arrayOf(kind, "%" + query.trim() + "%", "%" + query.trim() + "%", "%" + query.trim() + "%"))
        c.use { while (it.moveToNext()) rows.put(JSONObject().put("id",it.getString(0)).put("title",it.getString(1))
            .put("body_excerpt",it.getString(2).take(600)).put("tags",it.getString(3)).put("created_at",it.getString(4))
            .put("source",it.getString(5)).put("verified",it.getInt(6) == 1)) }
        return JSONObject().put("ok",true).put("kind",kind).put("count",rows.length()).put("results",rows)
    }

    private fun benchmarks(): JSONObject {
        val rows = JSONArray()
        val c = db.rawQuery("SELECT run_id,benchmark_version,benchmark_id,status,created_at,task_count,attempt_count FROM runs ORDER BY created_at DESC LIMIT 20", null)
        c.use { while (it.moveToNext()) rows.put(JSONObject().put("run_id",it.getString(0)).put("version",it.getString(1))
            .put("benchmark_id",it.getString(2)).put("status",it.getString(3)).put("created_at",it.getString(4))
            .put("task_count",it.getInt(5)).put("attempt_count",it.getInt(6))) }
        return JSONObject().put("ok",true).put("count",rows.length()).put("runs",rows)
    }

    private fun save(kind: String, args: JSONObject): JSONObject {
        val title = args.optString("title").trim()
        val body = args.optString("body").trim()
        val tags = args.optString("tags", "xacb, imported").take(200)
        require(title.isNotBlank() && title.length <= 120) { "Title must contain 1–120 characters." }
        require(body.isNotBlank() && body.length <= 4000) { "Body must contain 1–4000 characters." }
        val id = UUID.randomUUID().toString()
        val v = ContentValues().apply { put("id",id); put("kind",kind); put("title",title); put("body",body)
            put("tags",tags); put("created_at",now()); put("source","xacb-user-approved"); put("verified",0); put("raw_json","{}") }
        db.insertOrThrow("entries", null, v)
        return JSONObject().put("ok",true).put("saved",true).put("id",id).put("kind",kind).put("verified",false)
    }

    private fun executeAndRecord(id: String, command: String, hash: String, action: () -> JSONObject) {
        db.beginTransaction()
        try {
            val prior = db.rawQuery("SELECT result_json FROM xacb_audit WHERE request_id=?", arrayOf(id))
            if (prior.moveToFirst()) {
                val previous = prior.getString(0)
                prior.close()
                show(JSONObject(previous).put("replayed", true))
                return
            }
            prior.close()
            val result = action()
            val status = if (result.optBoolean("ok")) "completed" else "rejected"
            insertAudit(id, command, status, hash, result)
            db.setTransactionSuccessful()
            show(JSONObject(result.toString()).put("request_id",id).put("command",command)
                .put("status",status).put("recorded_at",now()))
        } catch (e: Exception) {
            show(error("transaction_failed", e.message ?: "Command and audit transaction failed; inspect storage before retrying."))
        } finally {
            db.endTransaction()
        }
    }

    private fun record(id: String, command: String, status: String, hash: String, result: JSONObject) {
        db.beginTransaction()
        try {
            insertAudit(id, command, status, hash, result)
            db.setTransactionSuccessful()
            show(JSONObject(result.toString()).put("request_id",id).put("command",command)
                .put("status",status).put("recorded_at",now()))
        } catch (_: Exception) {
            show(error("audit_write_failed","Audit persistence failed. Do not assume the command was safely recorded."))
        } finally {
            db.endTransaction()
        }
    }

    private fun insertAudit(id: String, command: String, status: String, hash: String, result: JSONObject) {
        val envelope = JSONObject(result.toString()).put("request_id",id).put("command",command)
            .put("status",status).put("recorded_at",now())
        val v = ContentValues().apply { put("audit_id",UUID.randomUUID().toString()); put("request_id",id)
            put("command",command); put("status",status); put("request_sha256",hash)
            put("result_json",envelope.toString()); put("created_at",now()) }
        db.insertOrThrow("xacb_audit",null,v)
    }

    private fun showAudit() {
        val rows = JSONArray()
        val c = db.rawQuery("SELECT request_id,command,status,request_sha256,created_at FROM xacb_audit ORDER BY created_at DESC LIMIT 20",null)
        c.use { while (it.moveToNext()) rows.put(JSONObject().put("request_id",it.getString(0)).put("command",it.getString(1))
            .put("status",it.getString(2)).put("request_sha256",it.getString(3)).put("created_at",it.getString(4))) }
        show(JSONObject().put("ok",true).put("audit_records",rows))
    }

    private fun copyResult() {
        val clipboard = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
        clipboard.setPrimaryClip(ClipData.newPlainText("XACB result", output.text))
        Toast.makeText(this,"Result copied",Toast.LENGTH_SHORT).show()
    }

    private fun shareResult() {
        val send = Intent(Intent.ACTION_SEND).apply {
            type = "text/plain"
            putExtra(Intent.EXTRA_TEXT, "XAT XACB execution result (unverified output):\n\n" + output.text)
            putExtra(Intent.EXTRA_TITLE, "Return result to ChatGPT")
        }
        // Android ignores createChooser's title argument for ACTION_SEND;
        // EXTRA_TITLE supplies the Sharesheet text-preview title instead.
        startActivity(Intent.createChooser(send, null))
    }

    private fun count(table: String): Int {
        require(table == "runs" || table == "attempts")
        val c = db.rawQuery("SELECT COUNT(*) FROM " + table,null)
        c.use { it.moveToFirst(); return it.getInt(0) }
    }
    private fun countEntries(kind: String): Int {
        val c = db.rawQuery("SELECT COUNT(*) FROM entries WHERE kind=?",arrayOf(kind))
        c.use { it.moveToFirst(); return it.getInt(0) }
    }
    private fun error(code: String, message: String) = JSONObject().put("ok",false).put("error",code).put("message",message)
    private fun show(value: JSONObject) { output.text = value.toString(2) }
    private fun sha256(s: String) = MessageDigest.getInstance("SHA-256").digest(s.toByteArray(Charsets.UTF_8)).joinToString("") { "%02x".format(it) }
    private fun now() = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss.SSS'Z'",Locale.US).format(Date())

    companion object {
        private const val PROTOCOL = "xacb.v1"
        private const val MAX_INPUT = 16000
        private val UUID_REGEX = Regex("(?i)^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
    }
}
