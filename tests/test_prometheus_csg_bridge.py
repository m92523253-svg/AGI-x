import hashlib
import pytest
from agix_xat.prometheus.genomes import SQLiteGenomeRegistry, VerificationReceipt, create_candidate_genome
from agix_xat.prometheus.mechanisms import Expression, MechanismProgram
from prometheus_learning.csg_bridge import import_verified_csg_genome
from prometheus_learning.registry import RationalGenomeRegistry

def source_program(op="mul"):
    expr=Expression.binary("add",Expression.binary(op,Expression.constant(3),Expression.input("x")),Expression.constant(2))
    return MechanismProgram(program_id="bridge_affine",inputs=("x",),outputs={"y":expr})

def receipt():
    return VerificationReceipt(
        verifier_id="independent-csg-test",
        evidence_digest=hashlib.sha256(b"independent-heldout-falsification").hexdigest(),
        heldout_cases=8,passed_cases=8,falsification_cases=3,
        passed=True,independent=True,verified_at="2026-12-24T00:00:00+00:00")

def test_unverified_csg_genome_cannot_enter_rational_registry(tmp_path):
    source=SQLiteGenomeRegistry(tmp_path/"csg.sqlite3")
    source.register(create_candidate_genome("genome-bridge",source_program(),provenance={"origin":"test"}))
    source.close()
    with pytest.raises(ValueError,match="independently verified"):
        import_verified_csg_genome(tmp_path/"csg.sqlite3",tmp_path/"rational.sqlite3","genome-bridge")

def test_verified_genome_imports_as_new_candidate_not_verified(tmp_path):
    src=tmp_path/"csg.sqlite3"; dst=tmp_path/"rational.sqlite3"
    source=SQLiteGenomeRegistry(src)
    source.register(create_candidate_genome("genome-bridge",source_program(),provenance={"origin":"test"}))
    source.verify("genome-bridge",receipt())
    source.close()
    imported=import_verified_csg_genome(src,dst,"genome-bridge")
    assert imported.target_status=="CANDIDATE"
    target=RationalGenomeRegistry(dst)
    stored=target.get("bridge_affine")
    assert stored["status"]=="CANDIDATE"
    assert stored["mechanism"]["provenance"]["source_genome_id"]=="genome-bridge"
    with pytest.raises(ValueError,match="validated"):
        target.execute("bridge_affine",{"x":"4"})
    target.close()

def test_modulo_csg_is_not_silently_reinterpreted_over_rationals(tmp_path):
    src=tmp_path/"csg.sqlite3"; dst=tmp_path/"rational.sqlite3"
    source=SQLiteGenomeRegistry(src)
    source.register(create_candidate_genome("genome-mod",source_program("mod"),provenance={"origin":"test"}))
    source.verify("genome-mod",receipt())
    source.close()
    with pytest.raises(ValueError,match="no exact-rational adapter"):
        import_verified_csg_genome(src,dst,"genome-mod")
