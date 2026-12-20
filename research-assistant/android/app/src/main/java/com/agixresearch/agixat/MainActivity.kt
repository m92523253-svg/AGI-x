package com.agixresearch.agixat

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*\nimport androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.launch
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

private val modes = listOf("research","quick_answer","planning","critic","comparison","experiment","formal_verification")
private fun modeLabel(s:String)=s.replace('_',' ').replaceFirstChar { it.uppercase() }

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { MaterialTheme { ResearchApp() } }
    }
}

private class Api(private val base:String) {
    private fun request(path:String, method:String="GET", body:JSONObject?=null):String {
        val conn = (URL(base.trimEnd('/')+path).openConnection() as HttpURLConnection)
        conn.requestMethod=method
        conn.connectTimeout=10000
        conn.readTimeout=100000
        conn.setRequestProperty("Accept","application/json")
        if(body!=null){ conn.doOutput=true; conn.setRequestProperty("Content-Type","application/json"); conn.outputStream.use{it.write(body.toString().toByteArray())} }
        val code=conn.responseCode
        val stream=if(code in 200..299) conn.inputStream else conn.errorStream
        val result=stream.bufferedReader().use{it.readText()}
        conn.disconnect()
        if(code !in 200..299) throw IllegalStateException("HTTP $code: "+(runCatching{JSONObject(result).optString("detail")}.getOrDefault(result)))
        return result
    }
    fun chat(cid:String?, message:String, mode:String):JSONObject {
        val b=JSONObject().put("message",message).put("mode",mode)
        if(cid!=null)b.put("conversation_id",cid)
        return JSONObject(request("/chat","POST",b))
    }
    fun conversations():JSONArray=JSONArray(request("/conversations"))
    fun conversation(id:String):JSONObject=JSONObject(request("/conversations/$id"))
    fun memories():JSONArray=JSONArray(request("/memories"))
    fun evidence():JSONArray=JSONArray(request("/evidence"))
    fun health():JSONObject=JSONObject(request("/health"))
}

@Composable
private fun ResearchApp() {
    val context= LocalContext.current
    val prefs=context.getSharedPreferences("agixat",0)
    var base by remember { mutableStateOf(prefs.getString("backend","http://10.0.2.2:8000") ?: "") }
    var draftUrl by remember { mutableStateOf(base) }
    var conversationId by remember { mutableStateOf<String?>(null) }
    var selectedMode by remember { mutableStateOf("research") }
    var tab by remember { mutableStateOf("Chat") }
    var input by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }
    var answer by remember { mutableStateOf("") }
    var history by remember { mutableStateOf(listOf<Pair<String,String>>()) }
    var conversations by remember { mutableStateOf(listOf<Pair<String,String>>()) }
    var memories by remember { mutableStateOf(listOf<String>()) }
    var evidence by remember { mutableStateOf(listOf<String>()) }
    val scope= rememberCoroutineScope()
    fun api()=Api(base)
    fun loadTab() {
        scope.launch {
            busy=true; error=null
            try {
                when(tab) {
                    "History" -> { val a=api().conversations(); conversations=(0 until a.length()).map{val o=a.getJSONObject(it);o.getString("id") to o.optString("title")} }
                    "Memory" -> { val a=api().memories(); memories=(0 until a.length()).map{val o=a.getJSONObject(it);"[${o.optString("kind")}] ${o.optString("title")}\n${o.optString("content")}"} }
                    "Evidence" -> { val a=api().evidence(); evidence=(0 until a.length()).map{val o=a.getJSONObject(it);"${o.optString("title")}\n${o.optString("source_url")}\nSHA-256: ${o.optString("sha256")}"} }
                }
            } catch(e:Exception){error=e.message ?: "Network request failed"} finally{busy=false}
        }
    }
    Scaffold(topBar={ TopAppBar(title={Text("AGI-XAT Research")},actions={IconButton(onClick={conversationId=null;history=emptyList();answer=""}){Icon(Icons.Default.Add,"New conversation")}}) }) { pad ->
        Column(Modifier.padding(pad).fillMaxSize().padding(12.dp)) {
            Row(horizontalArrangement=Arrangement.spacedBy(6.dp)) {
                listOf("Chat","History","Memory","Evidence").forEach { name ->
                    FilterChip(selected=tab==name,onClick={tab=name;if(name!="Chat")loadTab()},label={Text(name)})
                }
            }
            if(tab=="Chat") {
                var expanded by remember { mutableStateOf(false) }
                Box {
                    OutlinedButton(onClick={expanded=true},modifier=Modifier.fillMaxWidth()) { Text("Mode: ${modeLabel(selectedMode)}") }
                    DropdownMenu(expanded=expanded,onDismissRequest={expanded=false}) {
                        modes.forEach { m-> DropdownMenuItem(text={Text(modeLabel(m))},onClick={selectedMode=m;expanded=false}) }
                    }
                }
                OutlinedTextField(value=draftUrl,onValueChange={draftUrl=it},label={Text("Backend URL")},singleLine=true,keyboardOptions=KeyboardOptions(keyboardType=KeyboardType.Uri),modifier=Modifier.fillMaxWidth())
                Row(horizontalArrangement=Arrangement.spacedBy(8.dp)) {
                    Button(onClick={base=draftUrl.trim().trimEnd('/');prefs.edit().putString("backend",base).apply();error=null}){Text("Save backend")}
                    OutlinedButton(onClick={scope.launch{try{val h=kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.IO){api().health()};error="Connected: ${h.optString("provider")} / ${h.optString("model")}"}catch(e:Exception){error=e.message}}}){Text("Test connection")}
                }
                if(error!=null) Text(error!!,color=MaterialTheme.colorScheme.error,style=MaterialTheme.typography.bodySmall)
                LazyColumn(Modifier.weight(1f).fillMaxWidth(),verticalArrangement=Arrangement.spacedBy(8.dp)) {
                    items(history){(role,content)-> Card(Modifier.fillMaxWidth()){Column(Modifier.padding(12.dp)){Text(role.uppercase(),style=MaterialTheme.typography.labelSmall);Text(content)}}}
                    if(answer.isNotBlank()) item { Card(Modifier.fillMaxWidth()){Column(Modifier.padding(12.dp)){Text("ASSISTANT",style=MaterialTheme.typography.labelSmall);Text(answer)}} }
                }
                OutlinedTextField(value=input,onValueChange={input=it},label={Text("Ask your research question")},modifier=Modifier.fillMaxWidth(),minLines=2)
                Button(enabled=!busy && input.isNotBlank(),onClick={
                    val prompt=input;input="";busy=true;error=null
                    scope.launch {
                        try {
                            val result= kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.IO){api().chat(conversationId,prompt,selectedMode)}
                            conversationId=result.getString("conversation_id")
                            history=history+("USER" to prompt)
                            answer=result.getString("answer")
                            history=history+("ASSISTANT" to answer)
                        } catch(e:Exception){error=e.message ?: "Request failed";input=prompt}
                        finally{busy=false}
                    }
                },modifier=Modifier.fillMaxWidth()) { if(busy) CircularProgressIndicator(Modifier.size(18.dp)) else Text("Send to AI") }
            } else {
                Row { Text(tab,style=MaterialTheme.typography.titleMedium); Spacer(Modifier.weight(1f)); TextButton(onClick={loadTab()}){Text("Refresh")} }
                val rows=when(tab){"History"->conversations.map{"${it.second}\nID: ${it.first}"};"Memory"->memories;else->evidence}
                LazyColumn(Modifier.fillMaxSize()) { items(rows){row->Card(Modifier.fillMaxWidth().padding(vertical=4.dp)){Text(row,Modifier.padding(12.dp))}} }
                if(tab=="History") conversations.forEach { (id,title)-> TextButton(onClick={
                    scope.launch { busy=true;try{val c=kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.IO){api().conversation(id)};conversationId=id;val a=c.getJSONArray("messages");history=(0 until a.length()).map{val m=a.getJSONObject(it);m.optString("role") to m.optString("content")};answer="" ;tab="Chat"}catch(e:Exception){error=e.message}finally{busy=false} }
                }){Text("Open: ${title.take(42)}")} }
                if(error!=null) Text(error!!,color=MaterialTheme.colorScheme.error)
            }
        }
    }
}
