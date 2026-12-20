from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Literal
from uuid import uuid4
from datetime import datetime, timezone
import json, hashlib, urllib.request, urllib.error, hmac, ast, math, operator
from .database import session
from .providers import generate, ProviderError
from .config import settings

app = FastAPI(title="AGI-XAT Independent Research Assistant", version="0.1.0")
@app.middleware("http")
async def api_access_control(request: Request, call_next):
 token = settings.api_access_token
 if token:
  supplied = request.headers.get("authorization", "")
  if not hmac.compare_digest(supplied, "Bearer " + token):
   return JSONResponse({"detail":"Unauthorized"}, status_code=401)
 elif settings.app_environment.lower() == "production":
  return JSONResponse({"detail":"API access token is not configured"}, status_code=503)
 return await call_next(request)

MODES = {
 "research":"Act as a rigorous research assistant. Separate established facts, interpretations, uncertainty and open questions. Cite only sources actually supplied in context; never invent citations.",
 "quick_answer":"Answer directly and concisely. State uncertainty and ask for missing context only when essential.",
 "planning":"Produce an actionable, dependency-aware plan with milestones, risks, acceptance criteria and verification steps.",
 "critic":"Critically audit the proposal. Identify unsupported claims, logical gaps, failure modes, counterexamples and concrete repairs.",
 "comparison":"Compare alternatives using explicit criteria, evidence, trade-offs and a reasoned conclusion. Do not invent measurements.",
 "experiment":"Design a reproducible experiment with hypothesis, controls, variables, protocol, metrics, stopping rules and falsification conditions. Do not claim it was executed.",
 "formal_verification":"Translate the claim into precise definitions, assumptions, invariants and proof obligations. Distinguish proof from plausibility; never claim a proof without a checked artifact."
}
class ChatRequest(BaseModel):
 conversation_id: str | None = None
 message: str = Field(min_length=1, max_length=30000)
 mode: Literal["research","quick_answer","planning","critic","comparison","experiment","formal_verification"] = "research"
class MemoryRequest(BaseModel):
 kind: Literal["episodic","semantic","procedural","project"]
 title: str = Field(min_length=1,max_length=300)
 content: str = Field(min_length=1,max_length=20000)
 tags: str = ""
class EvidenceRequest(BaseModel):
 title: str
 source_url: str
 excerpt: str
 metadata: dict = {}
class ResearchRecordRequest(BaseModel):
 title: str = Field(min_length=1,max_length=300)
 question: str = Field(min_length=1,max_length=10000)
 summary: str = ""
 status: Literal["open","in_progress","completed","blocked"] = "open"
class ExperimentRunRequest(BaseModel):
 expression: str = Field(min_length=1,max_length=1000)
 variables: dict[str,float] = {}
class ExperimentResultRequest(BaseModel):
 result: dict
 execution_origin: str = Field(min_length=1,max_length=200)
 code_sha256: str = ""
 environment: dict = {}
 metrics: dict = {}
class ExperimentRequest(BaseModel):
 title: str
 hypothesis: str
 protocol: str

def audit(db,event,etype,eid,payload):
 db.execute("INSERT INTO audit_log(event_type,entity_type,entity_id,payload) VALUES(?,?,?,?)",
            (event,etype,eid,json.dumps(payload,ensure_ascii=False)))

@app.get("/health")
def health():
 return {"status":"ok","provider":settings.provider,"model":settings.model,"environment":settings.app_environment}

@app.get("/modes")
def modes(): return [{"id":k,"description":v.split(".")[0]} for k,v in MODES.items()]

@app.post("/chat")
async def chat(req: ChatRequest):
 cid=req.conversation_id or str(uuid4())
 with session() as db:
  row=db.execute("SELECT id FROM conversations WHERE id=?",(cid,)).fetchone()
  if not row:
   db.execute("INSERT INTO conversations(id,title) VALUES(?,?)",(cid,req.message[:80]))
   audit(db,"conversation.created","conversation",cid,{"title":req.message[:80]})
  history=db.execute("SELECT role,content FROM messages WHERE conversation_id=? ORDER BY id DESC LIMIT 16",(cid,)).fetchall()
  memories=db.execute("SELECT kind,title,content FROM memories ORDER BY updated_at DESC LIMIT 100").fetchall()
  relevant=[m for m in memories if any(w.lower() in (m["title"]+" "+m["content"]+" "+m["kind"]).lower() for w in req.message.split() if len(w)>3)][:8]
  evidence=db.execute("SELECT title,source_url,excerpt,sha256 FROM evidence ORDER BY retrieved_at DESC LIMIT 10").fetchall()
  context="\n".join(f"[{m['kind']}] {m['title']}: {m['content']}" for m in relevant)
  ev="\n".join(f"[Evidence] {e['title']} | {e['source_url']} | {e['excerpt']} | sha256={e['sha256']}" for e in evidence)
  prior=list(reversed(history))
  db.execute("INSERT INTO messages(conversation_id,role,mode,content) VALUES(?,?,?,?)",(cid,"user",req.mode,req.message))
 try:
  msgs=[{"role":"system","content":"You are AGI-XAT, an independent AI research assistant. Be truthful about tools and evidence. Never claim an action occurred unless the backend confirms it.\nMODE INSTRUCTIONS: "+MODES[req.mode]+"\nRELEVANT MEMORY:\n"+context+"\nAVAILABLE STORED EVIDENCE:\n"+ev}]
  msgs += [{"role":m["role"],"content":m["content"]} for m in prior]
  msgs.append({"role":"user","content":req.message})
  answer,provider,model=await generate(msgs,req.mode)
 except ProviderError as exc:
  raise HTTPException(status_code=502,detail=str(exc))
 with session() as db:
  db.execute("INSERT INTO messages(conversation_id,role,mode,content,provider,model) VALUES(?,?,?,?,?,?)",(cid,"assistant",req.mode,answer,provider,model))
  db.execute("UPDATE conversations SET updated_at=CURRENT_TIMESTAMP WHERE id=?",(cid,))
  audit(db,"message.generated","conversation",cid,{"mode":req.mode,"provider":provider,"model":model})
 return {"conversation_id":cid,"mode":req.mode,"answer":answer,"provider":provider,"model":model,"memory_items_used":len(relevant)}

@app.get("/conversations")
def conversations():
 with session() as db:
  return [dict(r) for r in db.execute("SELECT id,title,created_at,updated_at FROM conversations ORDER BY updated_at DESC").fetchall()]
@app.get("/conversations/{cid}")
def conversation(cid:str):
 with session() as db:
  rows=db.execute("SELECT id,title FROM conversations WHERE id=?",(cid,)).fetchone()
  if not rows: raise HTTPException(404,"Conversation not found")
  messages=[dict(r) for r in db.execute("SELECT id,role,mode,content,provider,model,created_at FROM messages WHERE conversation_id=? ORDER BY id",(cid,)).fetchall()]
  return {"conversation":dict(rows),"messages":messages}

@app.get("/memories")
def list_memories(kind:str|None=None):
 with session() as db:
  if kind: rows=db.execute("SELECT * FROM memories WHERE kind=? ORDER BY updated_at DESC",(kind,)).fetchall()
  else: rows=db.execute("SELECT * FROM memories ORDER BY updated_at DESC").fetchall()
  return [dict(r) for r in rows]
@app.post("/memories")
def create_memory(req:MemoryRequest):
 mid=str(uuid4())
 with session() as db:
  db.execute("INSERT INTO memories(id,kind,title,content,tags) VALUES(?,?,?,?,?)",(mid,req.kind,req.title,req.content,req.tags))
  audit(db,"memory.created","memory",mid,req.model_dump())
 return {"id":mid,"status":"created"}
@app.put("/memories/{mid}")
def update_memory(mid:str,req:MemoryRequest):
 with session() as db:
  cur=db.execute("UPDATE memories SET kind=?,title=?,content=?,tags=?,updated_at=CURRENT_TIMESTAMP WHERE id=?",(req.kind,req.title,req.content,req.tags,mid))
  if not cur.rowcount: raise HTTPException(404,"Memory not found")
  audit(db,"memory.updated","memory",mid,req.model_dump())
 return {"id":mid,"status":"updated"}
@app.delete("/memories/{mid}")
def delete_memory(mid:str):
 with session() as db:
  row=db.execute("SELECT * FROM memories WHERE id=?",(mid,)).fetchone()
  if not row: raise HTTPException(404,"Memory not found")
  audit(db,"memory.deleted","memory",mid,{"title":row["title"],"kind":row["kind"]})
  db.execute("DELETE FROM memories WHERE id=?",(mid,))
 return {"id":mid,"status":"deleted"}

@app.post("/evidence")
def add_evidence(req:EvidenceRequest):
 if not req.source_url.startswith(("https://","http://")): raise HTTPException(400,"Evidence URL must be HTTP(S)")
 eid=str(uuid4()); digest=hashlib.sha256(req.excerpt.encode()).hexdigest()
 with session() as db:
  db.execute("INSERT INTO evidence(id,title,source_url,excerpt,sha256,metadata) VALUES(?,?,?,?,?,?)",(eid,req.title,req.source_url,req.excerpt,digest,json.dumps(req.metadata)))
  audit(db,"evidence.recorded","evidence",eid,{"title":req.title,"source_url":req.source_url,"sha256":digest})
 return {"id":eid,"sha256":digest,"status":"recorded"}
@app.get("/evidence")
def list_evidence():
 with session() as db: return [dict(r) for r in db.execute("SELECT * FROM evidence ORDER BY retrieved_at DESC").fetchall()]

@app.post("/experiments")
def create_experiment(req:ExperimentRequest):
 eid=str(uuid4())
 with session() as db:
  db.execute("INSERT INTO experiments(id,title,hypothesis,protocol,status) VALUES(?,?,?,?,?)",(eid,req.title,req.hypothesis,req.protocol,"designed"))
  audit(db,"experiment.designed","experiment",eid,req.model_dump())
 return {"id":eid,"status":"designed","executed":False}
@app.get("/experiments")
def list_experiments():
 with session() as db: return [dict(r) for r in db.execute("SELECT * FROM experiments ORDER BY created_at DESC, rowid DESC").fetchall()]

@app.get("/github/{owner}/{repo}")
def inspect_github(owner:str,repo:str):
 url=f"https://api.github.com/repos/{owner}/{repo}"
 headers={"Accept":"application/vnd.github+json","User-Agent":"AGI-XAT-Research-Assistant"}
 if settings.github_token: headers["Authorization"]="Bearer "+settings.github_token
 try:
  request=urllib.request.Request(url,headers=headers)
  with urllib.request.urlopen(request,timeout=15) as response: data=json.loads(response.read())
 except urllib.error.HTTPError as exc: raise HTTPException(exc.code,"GitHub API request failed")
 except Exception as exc: raise HTTPException(502,f"GitHub inspection failed: {type(exc).__name__}")
 return {k:data.get(k) for k in ("full_name","description","html_url","default_branch","visibility","stargazers_count","forks_count","open_issues_count","pushed_at","license")}


@app.get("/provider/test")
async def test_provider():
 try:
  answer,provider,model=await generate([{"role":"system","content":"You are a provider connectivity probe. Reply exactly AGI-XAT_PROVIDER_OK."},{"role":"user","content":"Reply exactly AGI-XAT_PROVIDER_OK."}],"quick_answer")
  return {"reachable":True,"provider":provider,"model":model,"response":answer}
 except ProviderError as exc:
  raise HTTPException(502,detail=str(exc))

def github_api_get(url:str):
 headers={"Accept":"application/vnd.github+json","User-Agent":"AGI-XAT-Research-Assistant"}
 if settings.github_token: headers["Authorization"]="Bearer "+settings.github_token
 try:
  request=urllib.request.Request(url,headers=headers)
  with urllib.request.urlopen(request,timeout=20) as response:
   return json.loads(response.read())
 except urllib.error.HTTPError as exc:
  raise HTTPException(exc.code,"GitHub API request failed")
 except Exception as exc:
  raise HTTPException(502,"GitHub API request failed: "+type(exc).__name__)

@app.get("/github/{owner}/{repo}/commits")
def inspect_github_commits(owner:str,repo:str,limit:int=10):
 limit=max(1,min(limit,30))
 data=github_api_get(f"https://api.github.com/repos/{owner}/{repo}/commits?per_page={limit}")
 return [{"sha":item.get("sha"),"message":item.get("commit",{}).get("message"),"author_date":item.get("commit",{}).get("author",{}).get("date"),"url":item.get("html_url")} for item in data]

@app.get("/github/{owner}/{repo}/runs")
def inspect_github_runs(owner:str,repo:str,limit:int=10):
 limit=max(1,min(limit,30))
 data=github_api_get(f"https://api.github.com/repos/{owner}/{repo}/actions/runs?per_page={limit}")
 return [{"id":item.get("id"),"name":item.get("name"),"event":item.get("event"),"status":item.get("status"),"conclusion":item.get("conclusion"),"head_sha":item.get("head_sha"),"created_at":item.get("created_at"),"html_url":item.get("html_url")} for item in data.get("workflow_runs",[])]

@app.get("/prometheus/capabilities")
def prometheus_capabilities():
 return {
  "status":"interfaces_only",
  "operational":False,
  "interfaces":["CausalSkillGenome","MechanismCompiler","CounterexampleGenerator","Falsifier","MechanismVerifier","MechanismStore","CrossModelTransferEvaluator","MechanismRecombiner","ControlledEvaluator"],
  "note":"No CSG discovery, compilation, falsification, verification, transfer or recombination implementation is claimed operational."
}


@app.get("/research-records")
def list_research_records():
 with session() as db:
  return [dict(row) for row in db.execute("SELECT * FROM research_records ORDER BY updated_at DESC").fetchall()]

@app.post("/research-records")
def create_research_record(req:ResearchRecordRequest):
 rid=str(uuid4())
 with session() as db:
  db.execute("INSERT INTO research_records(id,title,question,summary,status) VALUES(?,?,?,?,?)",(rid,req.title,req.question,req.summary,req.status))
  audit(db,"research_record.created","research_record",rid,req.model_dump())
 return {"id":rid,"status":"created"}

@app.put("/research-records/{rid}")
def update_research_record(rid:str,req:ResearchRecordRequest):
 with session() as db:
  cur=db.execute("UPDATE research_records SET title=?,question=?,summary=?,status=?,updated_at=CURRENT_TIMESTAMP WHERE id=?",(req.title,req.question,req.summary,req.status,rid))
  if not cur.rowcount: raise HTTPException(404,"Research record not found")
  audit(db,"research_record.updated","research_record",rid,req.model_dump())
 return {"id":rid,"status":"updated"}

@app.post("/experiments/{eid}/result")
def record_experiment_result(eid:str,req:ExperimentResultRequest):
 with session() as db:
  row=db.execute("SELECT id FROM experiments WHERE id=?",(eid,)).fetchone()
  if not row: raise HTTPException(404,"Experiment not found")
  reproducibility={"execution_origin":req.execution_origin,"code_sha256":req.code_sha256,"environment":req.environment,"metrics":req.metrics,"independently_verified":False}
  db.execute("UPDATE experiments SET status='result_recorded_unverified',result=?,reproducibility_json=?,completed_at=CURRENT_TIMESTAMP WHERE id=?",(json.dumps(req.result),json.dumps(reproducibility),eid))
  audit(db,"experiment.result_recorded_unverified","experiment",eid,{"reproducibility":reproducibility,"result":req.result})
 return {"id":eid,"status":"result_recorded_unverified","independently_verified":False}


_NUMERIC_OPERATORS = {
 ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
 ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod,
 ast.Pow: operator.pow
}
def _safe_numeric_expression(expression: str, variables: dict[str,float]):
 try:
  tree=ast.parse(expression,mode="eval")
 except SyntaxError:
  raise HTTPException(400,"Invalid numeric expression")
 if sum(1 for _ in ast.walk(tree)) > 64:
  raise HTTPException(400,"Expression is too complex")
 if len(variables)>24 or any(not k.isidentifier() or len(k)>40 for k in variables):
  raise HTTPException(400,"Invalid experiment variables")
 for value in variables.values():
  if not math.isfinite(value) or abs(value)>1e12:
   raise HTTPException(400,"Variable values must be finite and within +/-1e12")
 def evaluate(node):
  if isinstance(node,ast.Expression): return evaluate(node.body)
  if isinstance(node,ast.Constant) and isinstance(node.value,(int,float)) and not isinstance(node.value,bool):
   try: value=float(node.value)
   except OverflowError: raise HTTPException(400,"Numeric literal exceeded safety bounds")
  elif isinstance(node,ast.Name) and node.id in variables:
   value=float(variables[node.id])
  elif isinstance(node,ast.BinOp) and type(node.op) in _NUMERIC_OPERATORS:
   left=evaluate(node.left); right=evaluate(node.right)
   if isinstance(node.op,ast.Pow) and abs(right)>12:
    raise HTTPException(400,"Exponent magnitude is limited to 12")
   try: value=_NUMERIC_OPERATORS[type(node.op)](left,right)
   except (ArithmeticError,OverflowError,ValueError):
    raise HTTPException(400,"Numeric expression failed")
  elif isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.UAdd,ast.USub)):
   operand=evaluate(node.operand); value=operand if isinstance(node.op,ast.UAdd) else -operand
  else:
   raise HTTPException(400,"Only numeric literals, variables and basic arithmetic are allowed")
  if not math.isfinite(value) or abs(value)>1e15:
   raise HTTPException(400,"Numeric result exceeded safety bounds")
  return value
 return evaluate(tree)

@app.post("/experiments/{eid}/run")
def run_numeric_experiment(eid:str,req:ExperimentRunRequest):
 result=_safe_numeric_expression(req.expression,req.variables)
 code_hash=hashlib.sha256(req.expression.encode()).hexdigest()
 reproducibility={"runner":"agixat-bounded-numeric-v1","expression":req.expression,"variables":req.variables,"code_sha256":code_hash,"python":__import__("platform").python_version(),"independently_verified":False}
 with session() as db:
  row=db.execute("SELECT id FROM experiments WHERE id=?",(eid,)).fetchone()
  if not row: raise HTTPException(404,"Experiment not found")
  db.execute("UPDATE experiments SET status='result_recorded_unverified',result=?,reproducibility_json=?,completed_at=CURRENT_TIMESTAMP WHERE id=?",(json.dumps({"numeric_result":result}),json.dumps(reproducibility),eid))
  audit(db,"experiment.numeric_run_unverified","experiment",eid,{"result":result,"reproducibility":reproducibility})
 return {"id":eid,"result":result,"status":"result_recorded_unverified","independently_verified":False,"reproducibility":reproducibility}
