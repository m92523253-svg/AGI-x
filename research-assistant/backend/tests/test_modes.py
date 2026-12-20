from app import main

def test_every_mode_reaches_real_provider_adapter(monkeypatch):
    calls=[]
    async def fake_generate(messages, mode):
        calls.append(mode)
        return ("model answer for "+mode,"test-provider","test-model")
    monkeypatch.setattr(main,"generate",fake_generate)
    client=main.app
    from fastapi.testclient import TestClient
    http=TestClient(client)
    for mode in main.MODES:
        response=http.post("/chat",json={"message":"Explain the testable claim","mode":mode})
        assert response.status_code==200, response.text
        body=response.json()
        assert body["answer"]=="model answer for "+mode
        assert body["provider"]=="test-provider"
    assert calls==list(main.MODES)

def test_conversation_survives_reopen():
    from app.database import connect
    from uuid import uuid4
    cid=str(uuid4())
    db=connect()
    db.execute("INSERT INTO conversations(id,title) VALUES(?,?)",(cid,"persist test"))
    db.execute("INSERT INTO messages(conversation_id,role,content) VALUES(?,?,?)",(cid,"user","durable message"))
    db.commit()
    db.close()
    db=connect()
    row=db.execute("SELECT content FROM messages WHERE conversation_id=?",(cid,)).fetchone()
    db.close()
    assert row["content"]=="durable message"
