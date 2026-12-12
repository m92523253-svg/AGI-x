import asyncio
import pytest
from agix_xat.v2.contracts import ModelRequest,ModelResponse,TokenBudget
from agix_xat.v2.routing import ModelRouter,ProviderNotFoundError,ProviderRegistry,RoutingBudget,RoutingExhaustedError

class Fake:
    def __init__(self,name,outcomes): self.provider_id=name; self.outcomes=list(outcomes); self.calls=0
    async def health(self): return True
    async def complete(self,request):
        self.calls+=1; value=self.outcomes.pop(0)
        if isinstance(value,Exception): raise value
        return ModelResponse(value,self.provider_id,"fake")
def req(): return ModelRequest([],TokenBudget(100,20))

def test_registry_duplicate_and_unknown():
    r=ProviderRegistry(); r.register("p",Fake("p",["ok"]))
    with pytest.raises(ValueError): r.register("p",Fake("p",["no"]))
    with pytest.raises(ProviderNotFoundError): r.get("missing")

@pytest.mark.asyncio
async def test_bounded_retry_then_failover():
    r=ProviderRegistry(); a=Fake("a",[RuntimeError("offline"),RuntimeError("still offline")]); b=Fake("b",["recovered"])
    r.register("a",a); r.register("b",b)
    router=ModelRouter(r,{"fast":["a","b"]},budget=RoutingBudget(3,2,2,0))
    result=await router.complete("fast",req())
    assert result.text=="recovered" and a.calls==2 and b.calls==1

@pytest.mark.asyncio
async def test_total_attempt_budget_is_enforced():
    r=ProviderRegistry(); ps=[Fake(str(i),[RuntimeError("down")]) for i in range(3)]
    for i,p in enumerate(ps): r.register(str(i),p)
    router=ModelRouter(r,{"route":["0","1","2"]},budget=RoutingBudget(2,2,2,0))
    with pytest.raises(RoutingExhaustedError): await router.complete("route",req())
    assert sum(p.calls for p in ps)==2

@pytest.mark.asyncio
async def test_elapsed_budget_cancels_slow_provider():
    r=ProviderRegistry()
    class Slow(Fake):
        async def complete(self,request): await asyncio.sleep(1)
    r.register("slow",Slow("slow",[]))
    router=ModelRouter(r,{"route":["slow"]},budget=RoutingBudget(1,1,.02,0))
    with pytest.raises(RoutingExhaustedError): await router.complete("route",req())

@pytest.mark.asyncio
async def test_unknown_route_rejected():
    with pytest.raises(ProviderNotFoundError): await ModelRouter(ProviderRegistry(),{}).complete("none",req())
