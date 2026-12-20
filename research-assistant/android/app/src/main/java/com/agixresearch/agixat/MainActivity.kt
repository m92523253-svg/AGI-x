package com.agixresearch.agixat

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material3.*
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

private val researchModes = listOf("research","quick_answer","planning","critic","comparison","experiment","formal_verification")
private data class MemoryItem(val id: String, val kind: String, val title: String, val content: String)
private data class ExperimentItem(val id: String, val title: String, val hypothesis: String, val protocol: String, val status: String)
private fun label(value: String) = value.replace('_',' ').replaceFirstChar { it.uppercase() }

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { MaterialTheme { ResearchApp() } }
    }
}

private class ResearchApi(private val baseUrl: String, private val apiToken: String) {
    private fun request(path: String, method: String = "GET", body: JSONObject? = null): String {
        val connection = URL(baseUrl.trimEnd('/') + path).openConnection() as HttpURLConnection
        try {
            connection.requestMethod = method
            connection.connectTimeout = 10000
            connection.readTimeout = 100000
            connection.setRequestProperty("Accept", "application/json")
            if (apiToken.isNotBlank()) connection.setRequestProperty("Authorization", "Bearer " + apiToken)
            if (body != null) {
                connection.doOutput = true
                connection.setRequestProperty("Content-Type", "application/json")
                connection.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
            }
            val status = connection.responseCode
            val stream = if (status in 200..299) connection.inputStream else connection.errorStream
            val response = stream.bufferedReader().use { it.readText() }
            if (status !in 200..299) {
                val detail = runCatching { JSONObject(response).optString("detail") }.getOrDefault(response)
                throw IllegalStateException("HTTP $status: $detail")
            }
            return response
        } finally { connection.disconnect() }
    }
    fun chat(id: String?, message: String, mode: String): JSONObject {
        val body = JSONObject().put("message", message).put("mode", mode)
        if (id != null) body.put("conversation_id", id)
        return JSONObject(request("/chat", "POST", body))
    }
    fun conversations() = JSONArray(request("/conversations"))
    fun conversation(id: String) = JSONObject(request("/conversations/$id"))
    fun memories() = JSONArray(request("/memories"))
    fun updateMemory(id: String, kind: String, title: String, content: String) = JSONObject(request("/memories/$id", "PUT", JSONObject().put("kind",kind).put("title",title).put("content",content)))
    fun createMemory(kind: String, title: String, content: String) = JSONObject(request("/memories", "POST", JSONObject().put("kind",kind).put("title",title).put("content",content)))
    fun deleteMemory(id: String) = JSONObject(request("/memories/$id", "DELETE"))
    fun evidence() = JSONArray(request("/evidence"))
    fun researchRecords() = JSONArray(request("/research-records"))
    fun createResearchRecord(title:String,question:String) = JSONObject(request("/research-records","POST",JSONObject().put("title",title).put("question",question)))
    fun experiments() = JSONArray(request("/experiments"))
    fun createExperiment(title:String,hypothesis:String,protocol:String) = JSONObject(request("/experiments","POST",JSONObject().put("title",title).put("hypothesis",hypothesis).put("protocol",protocol)))
    fun runExperiment(id:String,expression:String,variables:JSONObject) = JSONObject(request("/experiments/$id/run","POST",JSONObject().put("expression",expression).put("variables",variables)))
    fun addEvidence(title: String, url: String, excerpt: String) = JSONObject(request("/evidence", "POST", JSONObject().put("title",title).put("source_url",url).put("excerpt",excerpt)))
    fun providerTest() = JSONObject(request("/provider/test"))
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun ResearchApp() {
    val context = LocalContext.current
    val preferences = context.getSharedPreferences("agixat", 0)
    var backendUrl by remember { mutableStateOf(preferences.getString("backend", "http://10.0.2.2:8000") ?: "") }
    var apiToken by remember { mutableStateOf(preferences.getString("api_token", "") ?: "") }
    var backendDraft by remember { mutableStateOf(backendUrl) }
    var conversationId by remember { mutableStateOf<String?>(null) }
    var selectedMode by remember { mutableStateOf("research") }
    var tab by remember { mutableStateOf("Chat") }
    var prompt by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }
    var answer by remember { mutableStateOf("") }
    var messages by remember { mutableStateOf(listOf<Pair<String,String>>()) }
    var conversationRows by remember { mutableStateOf(listOf<Pair<String,String>>()) }
    var memoryRows by remember { mutableStateOf(listOf<MemoryItem>()) }
    var memoryTitle by remember { mutableStateOf("") }
    var memoryContent by remember { mutableStateOf("") }
    var memoryKind by remember { mutableStateOf("project") }
    var editingMemoryId by remember { mutableStateOf<String?>(null) }
    var evidenceRows by remember { mutableStateOf(listOf<String>()) }
    var evidenceTitle by remember { mutableStateOf("") }
    var evidenceUrl by remember { mutableStateOf("") }
    var evidenceExcerpt by remember { mutableStateOf("") }
    var researchRows by remember { mutableStateOf(listOf<String>()) }
    var researchTitle by remember { mutableStateOf("") }
    var researchQuestion by remember { mutableStateOf("") }
    var experimentRows by remember { mutableStateOf(listOf<ExperimentItem>()) }
    var experimentTitle by remember { mutableStateOf("") }
    var experimentHypothesis by remember { mutableStateOf("") }
    var experimentProtocol by remember { mutableStateOf("") }
    var experimentExpression by remember { mutableStateOf("x*x + 1") }
    var experimentVariables by remember { mutableStateOf("{\"x\":4}") }
    val scope = rememberCoroutineScope()
    fun api() = ResearchApi(backendUrl, apiToken)
    fun loadSelectedTab() {
        scope.launch {
            busy = true
            error = null
            try {
                withContext(Dispatchers.IO) {
                    when (tab) {
                        "History" -> {
                            val rows = api().conversations()
                            conversationRows = (0 until rows.length()).map {
                                val item = rows.getJSONObject(it)
                                item.getString("id") to item.optString("title")
                            }
                        }
                        "Memory" -> {
                            val rows = api().memories()
                            memoryRows = (0 until rows.length()).map {
                                val item = rows.getJSONObject(it)
                                MemoryItem(item.optString("id"), item.optString("kind"), item.optString("title"), item.optString("content"))
                            }
                        }
                        "Research" -> {
                            val rows=api().researchRecords()
                            researchRows=(0 until rows.length()).map { i ->
                                val item=rows.getJSONObject(i)
                                item.optString("title")+"\\n"+item.optString("question")+"\\nStatus: "+item.optString("status")
                            }
                        }
                        "Experiments" -> {
                            val rows=api().experiments()
                            experimentRows=(0 until rows.length()).map { i ->
                                val item=rows.getJSONObject(i)
                                ExperimentItem(item.optString("id"),item.optString("title"),item.optString("hypothesis"),item.optString("protocol"),item.optString("status"))
                            }
                        }
                        "Evidence" -> {
                            val rows = api().evidence()
                            evidenceRows = (0 until rows.length()).map {
                                val item = rows.getJSONObject(it)
                                item.optString("title") + "\n" + item.optString("source_url") + "\nSHA-256: " + item.optString("sha256")
                            }
                        }
                    }
                }
            } catch (exception: Exception) {
                error = exception.message ?: "Network request failed"
            } finally { busy = false }
        }
    }

    Scaffold(topBar = {
        TopAppBar(
            title = { Text("AGI-XAT Research") },
            actions = { IconButton(onClick = { conversationId = null; messages = emptyList(); answer = "" }) { Icon(Icons.Default.Add, contentDescription = "New conversation") } }
        )
    }) { padding ->
        Column(Modifier.padding(padding).fillMaxSize().padding(12.dp)) {
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                listOf("Chat","History","Memory","Evidence","Research","Experiments").forEach { name ->
                    FilterChip(selected = tab == name, onClick = { tab = name; if (name != "Chat") loadSelectedTab() }, label = { Text(name) })
                }
            }
            if (tab == "Chat") {
                var menuExpanded by remember { mutableStateOf(false) }
                Box {
                    OutlinedButton(onClick = { menuExpanded = true }, modifier = Modifier.fillMaxWidth()) { Text("Mode: " + label(selectedMode)) }
                    DropdownMenu(expanded = menuExpanded, onDismissRequest = { menuExpanded = false }) {
                        researchModes.forEach { mode ->
                            DropdownMenuItem(text = { Text(label(mode)) }, onClick = { selectedMode = mode; menuExpanded = false })
                        }
                    }
                }
                OutlinedTextField(
                    value = backendDraft, onValueChange = { backendDraft = it }, label = { Text("Backend URL") },
                    singleLine = true, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri), modifier = Modifier.fillMaxWidth()
                )
                OutlinedTextField(value=apiToken,onValueChange={apiToken=it},label={Text("Backend access token (optional)")},singleLine=true,modifier=Modifier.fillMaxWidth())
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(onClick = {
                        backendUrl = backendDraft.trim().trimEnd('/')
                        preferences.edit().putString("backend", backendUrl).putString("api_token",apiToken).apply()
                        error = null
                    }) { Text("Save backend") }
                    OutlinedButton(onClick = {
                        scope.launch {
                            try {
                                val status = withContext(Dispatchers.IO) { api().providerTest() }
                                error = "Live model response: " + status.optString("response") + " (" + status.optString("provider") + " / " + status.optString("model") + ")"
                            } catch (exception: Exception) { error = exception.message }
                        }
                    }) { Text("Test connection") }
                }
                if (error != null) Text(error!!, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
                LazyColumn(Modifier.weight(1f).fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    items(messages) { (role, text) ->
                        Card(Modifier.fillMaxWidth()) {
                            Column(Modifier.padding(12.dp)) {
                                Text(role.uppercase(), style = MaterialTheme.typography.labelSmall)
                                Text(text)
                            }
                        }
                    }

                }
                OutlinedTextField(value = prompt, onValueChange = { prompt = it }, label = { Text("Ask your research question") }, modifier = Modifier.fillMaxWidth(), minLines = 2)
                Button(enabled = !busy && prompt.isNotBlank(), onClick = {
                    val submitted = prompt
                    prompt = ""
                    busy = true
                    error = null
                    scope.launch {
                        try {
                            val result = withContext(Dispatchers.IO) { api().chat(conversationId, submitted, selectedMode) }
                            conversationId = result.getString("conversation_id")
                            answer = result.getString("answer")
                            messages = messages + ("USER" to submitted) + ("ASSISTANT" to answer)
                        } catch (exception: Exception) {
                            error = exception.message ?: "Request failed"
                            prompt = submitted
                        } finally { busy = false }
                    }
                }, modifier = Modifier.fillMaxWidth()) {
                    if (busy) CircularProgressIndicator(Modifier.size(18.dp)) else Text("Send to AI")
                }
            } else {
                Row {
                    Text(tab, style = MaterialTheme.typography.titleMedium)
                    Spacer(Modifier.weight(1f))
                    TextButton(onClick = { loadSelectedTab() }) { Text("Refresh") }
                }
                val rows = when (tab) {
                    "History" -> conversationRows.map { it.second + "\nID: " + it.first }
                    "Memory" -> emptyList()
                    "Research" -> researchRows
                    "Experiments" -> emptyList()
                    else -> evidenceRows
                }
                if (tab == "Research") {
                    OutlinedTextField(value=researchTitle,onValueChange={researchTitle=it},label={Text("Research record title")},modifier=Modifier.fillMaxWidth())
                    OutlinedTextField(value=researchQuestion,onValueChange={researchQuestion=it},label={Text("Research question")},modifier=Modifier.fillMaxWidth(),minLines=2)
                    Button(enabled=!busy && researchTitle.isNotBlank() && researchQuestion.isNotBlank(),onClick={
                        busy=true
                        scope.launch {
                            try {
                                withContext(Dispatchers.IO) { api().createResearchRecord(researchTitle,researchQuestion) }
                                researchTitle=""; researchQuestion=""
                                val fresh=withContext(Dispatchers.IO) { api().researchRecords() }
                                researchRows=(0 until fresh.length()).map { i ->
                                    val item=fresh.getJSONObject(i)
                                    item.optString("title")+"\\n"+item.optString("question")+"\\nStatus: "+item.optString("status")
                                }
                            } catch(exception:Exception) { error=exception.message }
                            finally { busy=false }
                        }
                    },modifier=Modifier.fillMaxWidth()) { Text("Save research record") }
                }
                if (tab == "Experiments") {
                    OutlinedTextField(value=experimentTitle,onValueChange={experimentTitle=it},label={Text("Experiment title")},modifier=Modifier.fillMaxWidth())
                    OutlinedTextField(value=experimentHypothesis,onValueChange={experimentHypothesis=it},label={Text("Hypothesis")},modifier=Modifier.fillMaxWidth())
                    OutlinedTextField(value=experimentProtocol,onValueChange={experimentProtocol=it},label={Text("Protocol")},modifier=Modifier.fillMaxWidth(),minLines=2)
                    Button(enabled=!busy && experimentTitle.isNotBlank() && experimentHypothesis.isNotBlank() && experimentProtocol.isNotBlank(),onClick={
                        busy=true
                        scope.launch {
                            try {
                                withContext(Dispatchers.IO) { api().createExperiment(experimentTitle,experimentHypothesis,experimentProtocol) }
                                experimentTitle=""; experimentHypothesis=""; experimentProtocol=""
                                val fresh=withContext(Dispatchers.IO) { api().experiments() }
                                experimentRows=(0 until fresh.length()).map { i ->
                                    val item=fresh.getJSONObject(i)
                                    ExperimentItem(item.optString("id"),item.optString("title"),item.optString("hypothesis"),item.optString("protocol"),item.optString("status"))
                                }
                            } catch(exception:Exception) { error=exception.message }
                            finally { busy=false }
                        }
                    },modifier=Modifier.fillMaxWidth()) { Text("Design experiment") }
                    OutlinedTextField(value=experimentExpression,onValueChange={experimentExpression=it},label={Text("Bounded arithmetic expression")},modifier=Modifier.fillMaxWidth())
                    OutlinedTextField(value=experimentVariables,onValueChange={experimentVariables=it},label={Text("Variables JSON")},modifier=Modifier.fillMaxWidth(),singleLine=true)
                    Text("Only arithmetic expressions are executed. No shell or arbitrary Python code is run.",style=MaterialTheme.typography.bodySmall)
                    LazyColumn(Modifier.weight(1f).fillMaxWidth()) {
                        items(experimentRows,key={it.id}) { experiment ->
                            Card(Modifier.fillMaxWidth().padding(vertical=4.dp)) {
                                Column(Modifier.padding(12.dp)) {
                                    Text(experiment.title,style=MaterialTheme.typography.titleSmall)
                                    Text(experiment.hypothesis)
                                    Text("Status: "+experiment.status)
                                    TextButton(onClick={
                                        scope.launch {
                                            busy=true
                                            try {
                                                val variables=JSONObject(experimentVariables)
                                                val result=withContext(Dispatchers.IO) { api().runExperiment(experiment.id,experimentExpression,variables) }
                                                error="Result: "+result.optString("result")+" · unverified"
                                                val fresh=withContext(Dispatchers.IO) { api().experiments() }
                                                experimentRows=(0 until fresh.length()).map { i ->
                                                    val item=fresh.getJSONObject(i)
                                                    ExperimentItem(item.optString("id"),item.optString("title"),item.optString("hypothesis"),item.optString("protocol"),item.optString("status"))
                                                }
                                            } catch(exception:Exception) { error=exception.message }
                                            finally { busy=false }
                                        }
                                    }) { Text("Run bounded experiment") }
                                }
                            }
                        }
                    }
                }
                if (tab == "Evidence") {
                    OutlinedTextField(value=evidenceTitle,onValueChange={evidenceTitle=it},label={Text("Evidence title")},modifier=Modifier.fillMaxWidth(),singleLine=true)
                    OutlinedTextField(value=evidenceUrl,onValueChange={evidenceUrl=it},label={Text("Source URL (HTTP/HTTPS)")},modifier=Modifier.fillMaxWidth(),singleLine=true)
                    OutlinedTextField(value=evidenceExcerpt,onValueChange={evidenceExcerpt=it},label={Text("Quoted excerpt / notes")},modifier=Modifier.fillMaxWidth(),minLines=2)
                    Button(enabled=!busy && evidenceTitle.isNotBlank() && evidenceUrl.startsWith("https://") && evidenceExcerpt.isNotBlank(),onClick={
                        busy=true
                        scope.launch {
                            try {
                                withContext(Dispatchers.IO) { api().addEvidence(evidenceTitle,evidenceUrl,evidenceExcerpt) }
                                evidenceTitle=""; evidenceUrl=""; evidenceExcerpt=""
                                val fresh=withContext(Dispatchers.IO) { api().evidence() }
                                evidenceRows=(0 until fresh.length()).map { i ->
                                    val item=fresh.getJSONObject(i)
                                    item.optString("title")+"\\n"+item.optString("source_url")+"\\nSHA-256: "+item.optString("sha256")
                                }
                            } catch(exception:Exception) { error=exception.message }
                            finally { busy=false }
                        }
                    },modifier=Modifier.fillMaxWidth()) { Text("Record evidence") }
                }
                if (tab == "Memory") {
                    OutlinedTextField(value=memoryTitle,onValueChange={memoryTitle=it},label={Text("Memory title")},modifier=Modifier.fillMaxWidth(),singleLine=true)
                    OutlinedTextField(value=memoryContent,onValueChange={memoryContent=it},label={Text("Memory content")},modifier=Modifier.fillMaxWidth(),minLines=2)
                    Row(horizontalArrangement=Arrangement.spacedBy(6.dp)) {
                        listOf("episodic","semantic","procedural","project").forEach { kind ->
                            FilterChip(selected=memoryKind==kind,onClick={memoryKind=kind},label={Text(label(kind))})
                        }
                    }
                    Button(enabled=!busy && memoryTitle.isNotBlank() && memoryContent.isNotBlank(),onClick={
                        busy=true
                        scope.launch {
                            try {
                                withContext(Dispatchers.IO) {
                                    val editId=editingMemoryId
                                    if (editId == null) api().createMemory(memoryKind,memoryTitle,memoryContent)
                                    else api().updateMemory(editId,memoryKind,memoryTitle,memoryContent)
                                }
                                memoryTitle=""; memoryContent=""; editingMemoryId=null
                                val fresh=withContext(Dispatchers.IO) { api().memories() }
                                memoryRows=(0 until fresh.length()).map { i ->
                                    val item=fresh.getJSONObject(i)
                                    MemoryItem(item.optString("id"),item.optString("kind"),item.optString("title"),item.optString("content"))
                                }
                            } catch(exception:Exception) { error=exception.message }
                            finally { busy=false }
                        }
                    },modifier=Modifier.fillMaxWidth()) { Text(if (editingMemoryId == null) "Save memory" else "Update memory") }
                    LazyColumn(Modifier.weight(1f).fillMaxWidth()) {
                        items(memoryRows,key={it.id}) { memory ->
                            Card(Modifier.fillMaxWidth().padding(vertical=4.dp)) {
                                Column(Modifier.padding(12.dp)) {
                                    Text(label(memory.kind)+" · "+memory.title,style=MaterialTheme.typography.titleSmall)
                                    Text(memory.content)
                                    Row {
                                        TextButton(onClick={
                                            editingMemoryId=memory.id
                                            memoryKind=memory.kind
                                            memoryTitle=memory.title
                                            memoryContent=memory.content
                                        }) { Text("Edit") }
                                        TextButton(onClick={
                                        scope.launch {
                                            try {
                                                withContext(Dispatchers.IO) { api().deleteMemory(memory.id) }
                                                memoryRows=memoryRows.filterNot { it.id==memory.id }
                                            } catch(exception:Exception) { error=exception.message }
                                        }
                                        }) { Text("Delete") }
                                    }
                                }
                            }
                        }
                    }
                } else {
                    LazyColumn(Modifier.weight(1f).fillMaxWidth()) {
                        items(rows) { row -> Card(Modifier.fillMaxWidth().padding(vertical = 4.dp)) { Text(row, Modifier.padding(12.dp)) } }
                    }
                }
                if (tab == "History") {
                    conversationRows.forEach { (id, title) ->
                        TextButton(onClick = {
                            scope.launch {
                                busy = true
                                try {
                                    val detail = withContext(Dispatchers.IO) { api().conversation(id) }
                                    conversationId = id
                                    val items = detail.getJSONArray("messages")
                                    messages = (0 until items.length()).map {
                                        val item = items.getJSONObject(it)
                                        item.optString("role") to item.optString("content")
                                    }
                                    answer = ""
                                    tab = "Chat"
                                } catch (exception: Exception) { error = exception.message }
                                finally { busy = false }
                            }
                        }) { Text("Open: " + title.take(42)) }
                    }
                }
                if (error != null) Text(error!!, color = MaterialTheme.colorScheme.error)
            }
        }
    }
}
