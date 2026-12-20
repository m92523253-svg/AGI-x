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
