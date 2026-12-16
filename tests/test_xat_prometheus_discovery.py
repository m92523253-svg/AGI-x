import json

import pytest

from agix_xat.prometheus.discovery import (
    AgentWorldView,
    _discover_from_view,
    run_affine_discovery,
)
from agix_xat.prometheus.genomes import GenomeStatus, SQLiteGenomeRegistry
from agix_xat.prometheus.mechanisms import MechanismCompiler
from agix_xat.prometheus.worlds import Action, WorldKind, build_world


@pytest.mark.parametrize("seed", [431, 503, 719, 887, 991])
def test_seed_blind_agent_discovers_hidden_affine_rule(seed, tmp_path):
    bundle = build_world(WorldKind.ARITHMETIC, seed)
    view = AgentWorldView.from_session(bundle.session)
    assert not hasattr(view, "seed")
    assert not hasattr(view, "evaluator")
    assert "seed" not in view.public_state()
    assert "world_id" not in view.public_state()
    trace = _discover_from_view(view)
    assert trace.status == "DISCOVERED"
    assert trace.hypothesis_count_initial == 132
    assert trace.hypothesis_count_remaining == 1
    assert 1 <= len(trace.records) <= 8

    from agix_xat.prometheus.discovery import compile_affine_hypothesis
    program = compile_affine_hypothesis(trace.selected_hypothesis)
    assert MechanismCompiler().validate(program).valid
    # Ground truth is consulted only after discovery has finished.
    assert bundle.evaluator.evaluate_program(program).passed


def test_discovery_pipeline_verifies_and_persists_genome(tmp_path):
    seed = 431
    bundle = build_world(WorldKind.ARITHMETIC, seed)
    database = tmp_path / "genomes.sqlite3"
    registry = SQLiteGenomeRegistry(database)
    outcome = run_affine_discovery(
        bundle, registry, genome_id="unknown-world-affine-431", environment_seed=seed
    )
    assert outcome.genome_status is GenomeStatus.VERIFIED
    report = outcome.report
    assert report["discovery_status"] == "DISCOVERED"
    assert report["compilation"]["valid"] is True
    assert report["heldout_evaluation"]["passed"] is True
    assert report["falsification"]["survived_sampled_tests"] is True
    assert report["falsification"]["counterexamples"] == []
    assert report["genome"]["verification_status"] == "verified"
    assert report["evaluator_only_audit"]["answer_key"]
    registry.close()

    recovered = SQLiteGenomeRegistry(database)
    genome = recovered.get("unknown-world-affine-431")
    assert genome is not None
    assert genome.verification_status is GenomeStatus.VERIFIED

    # Fresh-session reuse is tested on new query inputs not used during discovery.
    fresh = build_world(WorldKind.ARITHMETIC, seed)
    compiler = MechanismCompiler()
    for x in (101, -103, 211, -307):
        observation = fresh.session.perform(Action("query", {"x": x}))
        prediction = compiler.execute(genome.program, {"x": x})
        assert prediction == dict(observation.output)
    recovered.close()


def test_discovery_report_is_canonical_and_hash_sealed(tmp_path):
    import hashlib

    bundle = build_world(WorldKind.ARITHMETIC, 503)
    registry = SQLiteGenomeRegistry(tmp_path / "report.sqlite3")
    report = run_affine_discovery(
        bundle, registry, genome_id="report-genome-503", environment_seed=503
    ).report
    digest = report.pop("artifact_sha256")
    canonical = json.dumps(report, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    assert hashlib.sha256(canonical.encode("utf-8")).hexdigest() == digest
    registry.close()


def test_non_arithmetic_world_is_rejected_before_discovery(tmp_path):
    bundle = build_world(WorldKind.SEQUENCE, 31)
    view = AgentWorldView.from_session(bundle.session)
    with pytest.raises(ValueError, match="arithmetic"):
        _discover_from_view(view)
