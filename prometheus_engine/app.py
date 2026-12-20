from __future__ import annotations
import json, os, sqlite3, uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

DB=Path(os.getenv("PROMETHEUS_DB","prometheus.sqlite3"))
app=FastAPI(title="PROMETHEUS Research Engine",version="1.0.0")
def now(): return datetime.now(timezone.utc).isoformat()
def db():
 DB.parent.mkdir(parents=True,exist_ok=True); c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
 c.executescript("""CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY,title TEXT,objective TEXT,status TEXT,created_at TEXT,updated_at TEXT);
 CREATE TABLE IF NOT EXISTS evidence(id TEXT PRIMARY KEY,session_id TEXT,kind TEXT,claim TEXT,source TEXT,confidence TEXT,verification_status TEXT,created_at TEXT);
 CREATE TABLE IF NOT EXISTS messages(id TEXT PRIMARY KEY,session_id TEXT,role TEXT,content TEXT,created_at TEXT);""")
 return c
class Session(BaseModel):
 title:str=Field(min_length=1,max_length=200)
 objective:str=Field(min_length=1,max_length=10000)
class Evidence(BaseModel):
 kind:str
 claim:str=Field(min_length=1,max_length=10000)
 source:str=""
 confidence:str="UNASSESSED"
 verification_status:str="UNVERIFIED"
class Ask(BaseModel):
 prompt:str=Field(min_length=1,max_length=30000)
 endpoint:str|None=None
 model:str|None=None
 api_key:str|None=None
 session_id:str|None=None
@app.get("/health")
def health(): return {"status":"ok","service":"PROMETHEUS","time":now()}
@app.post("/sessions")
def create_session(x:Session):
 sid=str(uuid.uuid4());t=now()
 with db() as c:c.execute("INSERT INTO sessions VALUES(?,?,?,?,?,?)",(sid,x.title,x.objective,"ACTIVE",t,t))
 return {"id":sid,"title":x.title,"objective":x.objective,"status":"ACTIVE","created_at":t}
@app.get("/sessions")
def sessions():
 with db() as c:return [dict(r) for r in c.execute("SELECT * FROM sessions ORDER BY updated_at DESC")]
@app.post("/sessions/{sid}/evidence")
def evidence(sid:str,x:Evidence):
 if x.kind not in {"OBSERVATION","HYPOTHESIS","COUNTEREXAMPLE","EXPERIMENT_RESULT","MECHANISM"}:raise HTTPException(400,"Invalid evidence kind")
 if x.confidence not in {"UNASSESSED","LOW","MEDIUM","HIGH","VERIFIED"}:raise HTTPException(400,"Invalid confidence")
 eid=str(uuid.uuid4());t=now();confidence="HIGH" if x.confidence=="VERIFIED" else x.confidence;status="UNVERIFIED" if x.verification_status=="VERIFIED" else x.verification_status
 with db() as c:
  if not c.execute("SELECT 1 FROM sessions WHERE id=?",(sid,)).fetchone():raise HTTPException(404,"Session not found")
  c.execute("INSERT INTO evidence VALUES(?,?,?,?,?,?,?,?)",(eid,sid,x.kind,x.claim,x.source,confidence,status,t))
 return {"id":eid,"session_id":sid,"kind":x.kind,"claim":x.claim,"source":x.source,"confidence":confidence,"verification_status":status,"created_at":t}
@app.get("/sessions/{sid}/evidence")
def get_evidence(sid:str):
 with db() as c:return [dict(r) for r in c.execute("SELECT * FROM evidence WHERE session_id=? ORDER BY created_at",(sid,))]
def call_model(prompt,endpoint,model,key):
 data=json.dumps({"model":model,"messages":[{"role":"system","content":"You are PROMETHEUS, a scientific research assistant. Distinguish observations, hypotheses, inferences and verified results. Propose falsification tests. Never claim verification without supplied test evidence."},{"role":"user","content":prompt}],"temperature":0.2}).encode()
 headers={"Content-Type":"application/json"}
 if key:headers["Authorization"]="Bearer "+key
 try:
  with urlopen(Request(endpoint,data=data,headers=headers,method="POST"),timeout=120) as r:obj=json.loads(r.read())
 except HTTPError as e:raise HTTPException(502,f"Provider HTTP {e.code}")
 except (URLError,TimeoutError) as e:raise HTTPException(502,f"Provider connection failed: {e}")
 try:return obj["choices"][0]["message"]["content"]
 except (KeyError,IndexError,TypeError):raise HTTPException(502,"Provider response schema not recognized")
@app.post("/ask")
def ask(x:Ask):
 ep=x.endpoint or os.getenv("PROMETHEUS_MODEL_ENDPOINT");model=x.model or os.getenv("PROMETHEUS_MODEL");key=x.api_key or os.getenv("PROMETHEUS_API_KEY")
 if not ep or not model:raise HTTPException(400,"Configure model endpoint and model.")
 answer=call_model(x.prompt,ep,model,key)
 if x.session_id:
  with db() as c:
   if not c.execute("SELECT 1 FROM sessions WHERE id=?",(x.session_id,)).fetchone():raise HTTPException(404,"Session not found")
   c.execute("INSERT INTO messages VALUES(?,?,?,?,?)",(str(uuid.uuid4()),x.session_id,"user",x.prompt,now()))
   c.execute("INSERT INTO messages VALUES(?,?,?,?,?)",(str(uuid.uuid4()),x.session_id,"assistant",answer,now()))
 return {"answer":answer,"model":model,"evidence_status":"MODEL_GENERATED_NOT_INDEPENDENTLY_VERIFIED","created_at":now()}
