import os, tempfile
from fastapi.testclient import TestClient
from app.main import app
from app import main

tmp=tempfile.NamedTemporaryFile(delete=False); tmp.close()
os.environ["AGIXAT_DB_PATH"]=tmp.name
# Patch database setting because app config is already imported.
from app.config import settings
settings.database_path=tmp.name
client=TestClient(app)

def test_health_and_modes():
 assert client.get("/health").status_code==200
 assert len(client.get("/modes").json())==7

def test_memory_crud_and_audit():
 r=client.post("/memories",json={"kind":"project","title":"AGI-XAT","content":"Persistent research context"})
 assert r.status_code==200
 mid=r.json()["id"]
 assert len(client.get("/memories").json())==1
 assert client.put(f"/memories/{mid}",json={"kind":"project","title":"AGI-XAT 2","content":"Updated"}).status_code==200
 assert client.delete(f"/memories/{mid}").json()["status"]=="deleted"
 assert client.get("/memories").json()==[]

def test_evidence_hash():
 r=client.post("/evidence",json={"title":"Example source","source_url":"https://example.org/paper","excerpt":"verifiable excerpt"})
 assert r.status_code==200 and len(r.json()["sha256"])==64
 assert client.get("/evidence").json()[0]["title"]=="Example source"

def test_experiment_is_design_not_execution():
 r=client.post("/experiments",json={"title":"Test","hypothesis":"H","protocol":"P"})
 assert r.json()["status"]=="designed" and r.json()["executed"] is False

def test_chat_without_provider_returns_gateway_error(monkeypatch):
 async def fail(messages,mode): raise main.ProviderError("provider unavailable")
 monkeypatch.setattr(main,"generate",fail)
 r=client.post("/chat",json={"message":"What is causal inference?","mode":"research"})
 assert r.status_code==502


def test_research_record_and_experiment_result_provenance():
 record=client.post("/research-records",json={"title":"Memory transfer","question":"Does a stored mechanism transfer?","summary":"Test design"})
 assert record.status_code==200
 assert client.get("/research-records").json()[0]["title"]=="Memory transfer"
 experiment=client.post("/experiments",json={"title":"Transfer test","hypothesis":"Treatment transfers","protocol":"Paired control"})
 eid=experiment.json()["id"]
 result=client.post(f"/experiments/{eid}/result",json={"result":{"accuracy":0.75},"execution_origin":"external-runner","code_sha256":"abc123","environment":{"python":"3.11"},"metrics":{"accuracy":0.75}})
 assert result.status_code==200
 assert result.json()["independently_verified"] is False
 assert client.get("/experiments").json()[0]["status"]=="result_recorded_unverified"


def test_bounded_numeric_experiment_execution_and_rejection():
    experiment=client.post("/experiments",json={"title":"Arithmetic control","hypothesis":"Expression is evaluated deterministically","protocol":"Evaluate x*x+1"})
    eid=experiment.json()["id"]
    result=client.post(f"/experiments/{eid}/run",json={"expression":"x*x + 1","variables":{"x":4}})
    assert result.status_code==200
    assert result.json()["result"]==17
    assert result.json()["independently_verified"] is False
    rejected=client.post(f"/experiments/{eid}/run",json={"expression":"__import__('os').system('id')","variables":{}})
    assert rejected.status_code==400
