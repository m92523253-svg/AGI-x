from prometheus_rsi.supervisor import CampaignLedger


def test_campaign_ledger_sequences_survive_reopen_and_count_only_finished(tmp_path):
    path = tmp_path / "campaign.sqlite3"
    first = CampaignLedger(path)
    one = first.start("cycle-one", {"started_at": "t1"})
    first.finish(one, {"status": "verified", "finished_at": "t2"})

    # Simulate a runner dying after beginning the next cycle.
    two = CampaignLedger(path).start("cycle-two", {"started_at": "t3"})
    reopened = CampaignLedger(path)
    totals = reopened.totals()

    assert one == 1
    assert two == 2
    assert totals["global_attempts"] == 2
    assert totals["global_completed"] == 1
    assert totals["global_interrupted_or_running"] == 1
    assert totals["global_status_counts"] == {"running": 1, "verified": 1}


def test_campaign_ledger_counts_terminal_failures_as_completed_attempts(tmp_path):
    ledger = CampaignLedger(tmp_path / "campaign.sqlite3")
    sequence = ledger.start("cycle-failed", {"started_at": "t1"})
    ledger.finish(sequence, {"status": "execution_error", "finished_at": "t2"})
    totals = ledger.totals()

    assert totals["global_attempts"] == 1
    assert totals["global_completed"] == 1
    assert totals["global_status_counts"] == {"execution_error": 1}
