from datetime import datetime,timezone
import pytest
from agix_xat.v2.contracts import MemoryKind,MemoryQuery,MemoryRecord,ModelMessage,ModelRequest,ModelResponse,TokenBudget
from agix_xat.v2.memory import SQLiteMemoryStore
from agix_xat.v2.json_memory import JsonFileMemoryStore
from agix_xat.v2.routing import ModelRouter,ProviderRegistry,RoutingBudget

@pytest.mark.asyncio
@pytest.mark.parametrize("backend",["sqlite","json"])
async def test_cross_session_retrieval(tmp_path,backend):
    path=tmp_path/("persist.sqlite" if backend=="sqlite" else "persist.json")
    factory=SQLiteMemoryStore if backend=="sqlite" else JsonFileMemoryStore
    session_one=factory(path)
    await session_one.put(MemoryRecord("note-1","agix-xat",MemoryKind.SEMANTIC,"Evidence and provenance survive sessions.",{"session":"one"},datetime.now(timezone.utc),.95))
    session_two=factory(path)
    got=await session_two.search(MemoryQuery("agix-xat","provenance",limit=5))
    assert len(got)==1 and got[0].provenance["session"]=="one"

class Fixed:
    def __init__(self,name,text): self.provider_id=name; self.text=text
    async def health(self): return True
    async def complete(self,request): return ModelResponse(self.text,self.provider_id,"fixed")

@pytest.mark.asyncio
async def test_provider_switch_preserves_typed_request():
    registry=ProviderRegistry(); registry.register("local",Fixed("ollama-test","local")); registry.register("remote",Fixed("openai-test","remote"))
    router=ModelRouter(registry,{"local":["local"],"remote":["remote"]},budget=RoutingBudget(1,1,2,0))
    request=ModelRequest([ModelMessage("user","same input")],TokenBudget(100,20))
    assert (await router.complete("local",request)).text=="local"
    assert (await router.complete("remote",request)).text=="remote"
