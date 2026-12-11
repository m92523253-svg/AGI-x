from agix_experiment_002 import parse_finra_file, analyze_rows


def test_parse_finra_pipe_file_and_ignore_trailer():
    raw = (
        "Date|Symbol|ShortVolume|ShortExemptVolume|TotalVolume|Market\n"
        "20261210|AAPL|600|20|1000|Q\n"
        "20261210|MSFT|200|0|800|N\n"
        "2"
    )
    rows = parse_finra_file(raw)
    assert len(rows) == 2
    assert rows[0]["symbol"] == "AAPL"
    assert rows[0]["short_volume"] == 600


def test_aggregate_and_ratio_are_deterministic():
    rows = [
        {"date":"2026-12-10","symbol":"AAPL","short_volume":600,"short_exempt_volume":20,"total_volume":1000,"market":"Q"},
        {"date":"2026-12-10","symbol":"AAPL","short_volume":400,"short_exempt_volume":10,"total_volume":1000,"market":"N"},
        {"date":"2026-12-11","symbol":"AAPL","short_volume":300,"short_exempt_volume":0,"total_volume":1000,"market":"Q"},
    ]
    result = analyze_rows(rows)
    assert result["symbols_observed"] == 1
    item = result["symbol_summaries"][0]
    assert item["observed_days"] == 2
    assert item["daily_observations"][0]["short_volume_ratio"] == 0.5
    assert item["daily_observations"][1]["short_volume_ratio"] == 0.3
