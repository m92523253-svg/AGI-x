from pathlib import Path
import argparse
FILES = {
"settings.gradle.kts": 'pluginManagement { repositories { google(); mavenCentral(); gradlePluginPortal() } }\ndependencyResolutionManagement { repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS); repositories { google(); mavenCentral() } }\nrootProject.name = "PROMETHEUS"\ninclude(":app")\n',
"build.gradle.kts": 'plugins { id("com.android.application") version "8.7.3" apply false; id("org.jetbrains.kotlin.android") version "2.0.21" apply false }\n',
"gradle.properties": 'org.gradle.jvmargs=-Xmx2048m -Dfile.encoding=UTF-8\nandroid.useAndroidX=true\n',
"app/build.gradle.kts": 'plugins { id("com.android.application"); id("org.jetbrains.kotlin.android") }\nandroid { namespace = "org.agixresearch.prometheus"; compileSdk = 35; defaultConfig { applicationId = "org.agixresearch.prometheus"; minSdk = 24; targetSdk = 35; versionCode = 1; versionName = "1.0.0" }; compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }; kotlinOptions { jvmTarget = "17" }; buildTypes { release { isMinifyEnabled = false; signingConfig = signingConfigs.getByName("debug") } } }\n',
"app/src/main/AndroidManifest.xml": '<manifest xmlns:android="http://schemas.android.com/apk/res/android"><uses-permission android:name="android.permission.INTERNET"/><application android:label="PROMETHEUS" android:theme="@android:style/Theme.Material.Light.NoActionBar" android:usesCleartextTraffic="true" android:allowBackup="false"><activity android:name=".MainActivity" android:exported="true" android:configChanges="keyboard|keyboardHidden|orientation|screenSize"><intent-filter><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent-filter></activity></application></manifest>',
"app/src/main/java/org/agixresearch/prometheus/MainActivity.kt": '''package org.agixresearch.prometheus
import android.annotation.SuppressLint
import android.app.Activity
import android.os.Bundle
import android.webkit.*
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.Executors
class MainActivity : Activity() {
 private lateinit var web: WebView
 private val pool = Executors.newFixedThreadPool(3)
 @SuppressLint("SetJavaScriptEnabled")
 override fun onCreate(savedInstanceState: Bundle?) {
  super.onCreate(savedInstanceState); web=WebView(this)
  web.settings.javaScriptEnabled=true; web.settings.domStorageEnabled=true
  web.settings.allowFileAccess=true; web.settings.allowContentAccess=false
  web.webViewClient=WebViewClient(); web.webChromeClient=WebChromeClient()
  web.addJavascriptInterface(Bridge(),"PrometheusNative"); setContentView(web)
  web.loadUrl("file:///android_asset/index.html")
 }
 inner class Bridge {
  @JavascriptInterface fun ask(prompt:String, endpoint:String, key:String, model:String, id:String) {
   pool.execute {
    var answer=""; var error=""; var c:HttpURLConnection?=null
    try {
     val u=URL(endpoint.trim()); require(u.protocol=="https" || u.host=="localhost" || u.host=="127.0.0.1" || u.host.startsWith("192.168.") || u.host.startsWith("10.") || u.host.startsWith("172.16.")) { "Use HTTPS or a private LAN model endpoint." }
     require(u.userInfo==null) { "Do not put credentials in endpoint URLs." }
     c=u.openConnection() as HttpURLConnection; c.requestMethod="POST"; c.connectTimeout=15000; c.readTimeout=120000; c.doOutput=true
     c.setRequestProperty("Content-Type","application/json"); if(key.isNotBlank()) c.setRequestProperty("Authorization","Bearer $key")
     val msgs=org.json.JSONArray().put(JSONObject().put("role","system").put("content","You are PROMETHEUS, a scientific research assistant. Separate facts, hypotheses and speculation. State uncertainty, propose falsification tests, and never claim an experiment ran unless evidence confirms it.")).put(JSONObject().put("role","user").put("content",prompt))
     c.outputStream.use { it.write(JSONObject().put("model",model).put("messages",msgs).put("temperature",0.2).toString().toByteArray()) }
     val code=c.responseCode; val stream=if(code in 200..299)c.inputStream else c.errorStream
     val raw=stream.bufferedReader().use{it.readText()}; if(code !in 200..299) throw IllegalStateException("Model endpoint HTTP $code: "+raw.take(500))
     answer=JSONObject(raw).optJSONArray("choices")?.optJSONObject(0)?.optJSONObject("message")?.optString("content") ?: JSONObject(raw).optString("response")
     require(answer.isNotBlank()) { "Model returned no response text." }
    } catch(e:Exception){ error=e.message ?: "Request failed" } finally { c?.disconnect() }
    runOnUiThread { web.evaluateJavascript("window.onAIResult && window.onAIResult(${JSONObject.quote(id)},${JSONObject.quote(answer)},${JSONObject.quote(error)})",null) }
   }
  }
 }
 override fun onDestroy(){pool.shutdownNow();web.destroy();super.onDestroy()}
}
''',
"app/src/main/assets/index.html": '''<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>PROMETHEUS</title><style>
*{box-sizing:border-box}body{margin:0;background:#0b0d10;color:#e9edf2;font:15px Arial}.head{padding:20px;border-bottom:1px solid #303944}.head small{letter-spacing:4px;color:#aab6c3}.head h1{margin:8px 0}.tabs{display:flex;gap:6px;padding:12px;overflow:auto}.tab,button{background:#171d24;color:#e9edf2;border:1px solid #35404c;border-radius:9px;padding:11px}.active,.primary{background:#dce5ee;color:#10151b}.page{padding:12px;max-width:850px;margin:auto}.panel{background:#121820;border:1px solid #303944;border-radius:12px;padding:14px;margin:10px 0}.field{width:100%;padding:12px;margin:7px 0;background:#080b0f;color:white;border:1px solid #35404c;border-radius:8px}.muted{color:#98a5b3;font-size:12px}.msg{white-space:pre-wrap;padding:12px;margin:8px 0;background:#1a222c;border-left:3px solid #aab8c6;border-radius:8px}.hide{display:none}.item{white-space:pre-wrap;padding:10px 0;border-bottom:1px solid #303944}.row{display:flex;gap:8px}.row>*{flex:1}
</style></head><body><header class="head"><small>AGI-X RESEARCH SYSTEMS</small><h1>PROMETHEUS</h1><div class="muted">Independent AI Research Assistant · Local-first</div></header>
<nav class="tabs"><button class="tab active" data-p="assistant">Assistant</button><button class="tab" data-p="projects">Research</button><button class="tab" data-p="evidence">Evidence</button><button class="tab" data-p="genomes">CSG</button><button class="tab" data-p="experiments">Experiments</button><button class="tab" data-p="benchmarks">Benchmarks</button><button class="tab" data-p="settings">Model setup</button></nav><main class="page">
<section id="assistant" class="screen"><div class="panel"><b>Research session</b><p class="muted" id="status">Local workspace ready. Configure a model endpoint to enable AI inference.</p></div><div id="messages"></div><textarea id="prompt" class="field" rows="4" placeholder="Ask a research question, design an experiment, critique a hypothesis..."></textarea><button class="primary" onclick="send()">Ask PROMETHEUS</button><span class="muted" id="busy"></span></section>
<section id="projects" class="screen hide"><div class="panel"><b>Research projects</b><input id="pt" class="field" placeholder="Project title or question"><textarea id="pd" class="field" placeholder="Objective, scope and constraints"></textarea><button class="primary" onclick="addProject()">Create project</button></div><div class="panel" id="projectList"></div></section>
<section id="evidence" class="screen hide"><div class="panel"><b>Evidence ledger</b><input id="et" class="field" placeholder="Evidence title"><textarea id="eb" class="field" placeholder="Observation, source URL, run ID or artifact hash"></textarea><div class="row"><select id="ek" class="field"><option>OBSERVATION</option><option>HYPOTHESIS</option><option>COUNTEREXAMPLE</option><option>EXPERIMENT_RESULT</option><option>MECHANISM</option></select><select id="ec" class="field"><option>UNASSESSED</option><option>LOW</option><option>MEDIUM</option><option>HIGH</option></select></div><button class="primary" onclick="addEvidence()">Record evidence</button></div><div class="panel" id="evidenceList"></div></section>
<section id="genomes" class="screen hide"><div class="panel"><b>Causal Skill Genome registry</b><p class="muted">Record portable mechanisms with assumptions, invariants, counterexamples and applicability boundaries. Lifecycle labels are records, not proof of correctness.</p><input id="gt" class="field" placeholder="Genome / mechanism name"><textarea id="gm" class="field" placeholder="Mechanism: what procedure or causal relation is proposed?"></textarea><textarea id="gi" class="field" placeholder="Assumptions and invariants"></textarea><textarea id="gc" class="field" placeholder="Counterexamples and applicability boundaries"></textarea><select id="gs" class="field"><option>DISCOVERED</option><option>COMPILED</option><option>TESTED</option><option>VERIFIED</option><option>STORED</option><option>REUSED</option></select><button class="primary" onclick="addGenome()">Save genome record</button></div><div class="panel" id="genomeList"></div></section>
<section id="experiments" class="screen hide"><div class="panel"><b>Experiment tracker</b><p class="muted">Plan falsifiable tests and record outcomes. PROMETHEUS does not execute experiments in this release.</p><input id="xh" class="field" placeholder="Hypothesis"><textarea id="xm" class="field" placeholder="Method, controls and variables"></textarea><textarea id="xf" class="field" placeholder="Expected falsification condition"></textarea><textarea id="xo" class="field" placeholder="Observed outcome / run artifact"></textarea><select id="xs" class="field"><option>PLANNED</option><option>RUN_RECORDED</option><option>PASSED</option><option>FAILED</option><option>INCONCLUSIVE</option></select><button class="primary" onclick="addExperiment()">Record experiment</button></div><div class="panel" id="experimentList"></div></section>
<section id="benchmarks" class="screen hide"><div class="panel"><b>Benchmark ledger</b><p class="muted">Track paired baseline/candidate evaluations and repeatability without silently promoting a result.</p><input id="bt" class="field" placeholder="Benchmark / task suite"><input id="bb" class="field" placeholder="Frozen baseline identifier"><input id="bc" class="field" placeholder="Candidate identifier"><input id="bn" class="field" type="number" placeholder="Seeds / attempts"><textarea id="br" class="field" placeholder="Raw scores, run IDs, hashes and stability result"></textarea><button class="primary" onclick="addBenchmark()">Save benchmark record</button></div><div class="panel" id="benchmarkList"></div></section>
<section id="settings" class="screen hide"><div class="panel"><b>Direct model connection</b><p class="muted">No Base44, no PROMETHEUS login. Connect directly to an OpenAI-compatible API or Ollama on your trusted Wi-Fi network.</p><input id="endpoint" class="field" placeholder="https://provider.example/v1/chat/completions"><input id="model" class="field" placeholder="Model name, e.g. qwen2.5:7b"><input id="key" type="password" class="field" placeholder="API key (optional for local Ollama)"><button class="primary" onclick="save()">Save settings</button><button onclick="test()">Test model</button><p class="muted" id="testStatus">Model calls go directly from this device to your chosen endpoint. Credentials are stored locally.</p></div><div class="panel"><b>Local data</b><p class="muted">Projects, conversations and evidence remain in app storage. Export a JSON backup.</p><button onclick="exportData()">Export workspace</button></div></section></main>
<script>
const $=x=>document.getElementById(x),get=k=>JSON.parse(localStorage.getItem(k)||"[]"),put=(k,v)=>localStorage.setItem(k,JSON.stringify(v));let pending={};
document.querySelectorAll(".tab").forEach(b=>b.onclick=()=>{document.querySelectorAll(".tab").forEach(x=>x.classList.toggle("active",x===b));document.querySelectorAll(".screen").forEach(x=>x.classList.toggle("hide",x.id!==b.dataset.p));});
function msg(r,t){let d=document.createElement("div");d.className="msg";d.textContent=r+"\n"+t;$("messages").appendChild(d);}
function history(){get("chat").forEach(m=>msg(m.role,m.text));}
function send(){let p=$("prompt").value.trim();if(!p)return;$("prompt").value="";let h=get("chat");h.push({role:"YOU",text:p});put("chat",h);msg("YOU",p);let ep=localStorage.getItem("endpoint"),mo=localStorage.getItem("model");if(!ep||!mo){let t="Configure a model endpoint and model identifier in Model setup. Your question is saved locally.";h.push({role:"PROMETHEUS",text:t});put("chat",h);msg("PROMETHEUS",t);return;}let id="r"+Date.now();pending[id]="chat";$("busy").textContent=" Contacting model…";PrometheusNative.ask(p,ep,localStorage.getItem("key")||"",mo,id);}
window.onAIResult=(id,a,e)=>{let type=pending[id];delete pending[id];if(type==="test"){$("testStatus").textContent=e?"Connection failed: "+e:"Connected. Model replied: "+a.slice(0,160);return;}$("busy").textContent="";let t=e?"Request failed: "+e:a,h=get("chat");h.push({role:"PROMETHEUS",text:t});put("chat",h);msg("PROMETHEUS",t);};
function save(){["endpoint","model","key"].forEach(k=>localStorage.setItem(k,$(k).value.trim()));$("testStatus").textContent="Settings saved on this device.";}
function test(){save();let id="t"+Date.now();pending[id]="test";PrometheusNative.ask("Reply with exactly PROMETHEUS connection successful.",localStorage.getItem("endpoint"),localStorage.getItem("key")||"",localStorage.getItem("model"),id);}
function addProject(){let t=$("pt").value.trim();if(!t)return;let a=get("projects");a.push({title:t,objective:$("pd").value,date:new Date().toISOString()});put("projects",a);$("pt").value="";$("pd").value="";render();}
function addEvidence(){let t=$("et").value.trim(),b=$("eb").value.trim();if(!t||!b)return;let a=get("evidence");a.push({title:t,body:b,kind:$("ek").value,confidence:$("ec").value,status:"UNVERIFIED",date:new Date().toISOString()});put("evidence",a);$("et").value="";$("eb").value="";render();}
function addGenome(){let title=$("gt").value.trim();if(!title)return;let a=get("genomes");a.push({title,mechanism:$("gm").value,invariants:$("gi").value,boundaries:$("gc").value,lifecycle:$("gs").value,verification:"NOT_INDEPENDENTLY_VERIFIED",date:new Date().toISOString()});put("genomes",a);["gt","gm","gi","gc"].forEach(k=>$(k).value="");render();}
function addExperiment(){let h=$("xh").value.trim();if(!h)return;let a=get("experiments");a.push({hypothesis:h,method:$("xm").value,falsification:$("xf").value,outcome:$("xo").value,status:$("xs").value,date:new Date().toISOString()});put("experiments",a);["xh","xm","xf","xo"].forEach(k=>$(k).value="");render();}
function addBenchmark(){let t=$("bt").value.trim();if(!t)return;let a=get("benchmarks");a.push({title:t,baseline:$("bb").value,candidate:$("bc").value,attempts:$("bn").value,rawResults:$("br").value,status:"RECORDED_NOT_AUDITED",date:new Date().toISOString()});put("benchmarks",a);["bt","bb","bc","bn","br"].forEach(k=>$(k).value="");render();}
function render(){const groups=[["projects","projectList","Saved projects",v=>v.title+"\n"+v.objective],["evidence","evidenceList","Recorded evidence",v=>v.title+" · "+v.kind+" · "+v.confidence+" · "+v.status+"\n"+v.body],["genomes","genomeList","Causal Skill Genomes",v=>v.title+" · "+v.lifecycle+" · "+v.verification+"\n"+v.mechanism+"\nInvariants: "+v.invariants+"\nBoundaries: "+v.boundaries],["experiments","experimentList","Experiments",v=>v.hypothesis+" · "+v.status+"\nMethod: "+v.method+"\nFalsification: "+v.falsification+"\nOutcome: "+v.outcome],["benchmarks","benchmarkList","Benchmark records",v=>v.title+" · "+v.status+"\nBaseline: "+v.baseline+" / Candidate: "+v.candidate+" / Attempts: "+v.attempts+"\n"+v.rawResults]];groups.forEach(([k,id,label,format])=>{let el=$(id);el.innerHTML="<b>"+label+"</b>";get(k).slice().reverse().forEach(v=>{let d=document.createElement("div");d.className="item";d.textContent=format(v);el.appendChild(d);});});}
function exportData(){let blob=new Blob([JSON.stringify({projects:get("projects"),evidence:get("evidence"),genomes:get("genomes"),experiments:get("experiments"),benchmarks:get("benchmarks"),chat:get("chat")},null,2)],{type:"application/json"}),a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="prometheus-workspace.json";a.click();URL.revokeObjectURL(a.href);}
["endpoint","model","key"].forEach(k=>$(k).value=localStorage.getItem(k)||"");history();render();
</script></body></html>'''
}
def main():
 p=argparse.ArgumentParser();p.add_argument("--workspace",default="prometheus-android");root=Path(p.parse_args().workspace)
 for name,content in FILES.items():
  f=root/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(content,encoding="utf-8")
 print(f"Generated {len(FILES)} standalone PROMETHEUS Android source files at {root}")
if __name__=="__main__":main()
