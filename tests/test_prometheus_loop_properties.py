import tempfile
import uuid
from pathlib import Path
from hypothesis import given, settings, strategies as st
from prometheus_loop.durable import LoopStore

@given(st.lists(st.sampled_from(["resume","pause","claim-a","claim-b","finish"]), min_size=1, max_size=80))
@settings(max_examples=80, deadline=None)
def test_random_control_sequences_preserve_single_active_lease(actions):
    with tempfile.TemporaryDirectory() as directory:
        store=LoopStore(Path(directory) / f"property-{uuid.uuid4()}.sqlite3")
        try:
            leases=[]
            previous_token=0
            for action in actions:
                if action=="resume":
                    store.resume()
                elif action=="pause":
                    store.pause("property-test")
                elif action.startswith("claim"):
                    lease=store.claim(action, lease_seconds=30)
                    if lease is not None:
                        leases.append(lease)
                elif action=="finish" and leases:
                    lease=leases.pop(0)
                    store.finish(lease, result={"sequence":lease.sequence})
                state=store.status()
                assert state["lease_token"] >= previous_token
                previous_token=state["lease_token"]
                running=store._db.execute("SELECT COUNT(*) FROM loop_cycles WHERE status='RUNNING'").fetchone()[0]
                assert running <= 1
                if state["lease_owner"] is None:
                    assert running == 0
                else:
                    assert running == 1
        finally:
            store.close()
