import io
import zipfile
from datetime import date
from unittest.mock import patch

import pytest

from agix_experiment_002 import (
    DataSourceError,
    analyze_rows,
    fetch_sec_market_structure_quarter,
    parse_finra_file,
    parse_sec_market_structure_csv,
)


def test_parse_official_finra_header_decimal_values_and_trailer():
    raw = (
        "Date|Symbol|ShortVolume|Short Exempt Volume|TotalVolume|Market\n"
        "20261210|AAPL|600.125|20.5|1000.75|Q\n"
        "20261210|MSFT|200|0|800|N\n"
        "2\n"
    )
    rows = parse_finra_file(raw)
    assert len(rows) == 2
    assert rows[0]["symbol"] == "AAPL"
    assert rows[0]["short_volume"] == 600.125
    assert rows[0]["short_exempt_volume"] == 20.5


def test_finra_zero_record_day_is_valid():
    raw = "Date|Symbol|ShortVolume|Short Exempt Volume|TotalVolume|Market\n0\n"
    assert parse_finra_file(raw) == []


def test_finra_trailer_count_mismatch_is_rejected():
    raw = (
        "Date|Symbol|ShortVolume|Short Exempt Volume|TotalVolume|Market\n"
        "20261210|AAPL|600|20|1000|Q\n"
        "2\n"
    )
    with pytest.raises(DataSourceError, match="trailer declares"):
        parse_finra_file(raw)


def test_finra_rejects_bad_volume_and_bad_date():
    header = "Date|Symbol|ShortVolume|Short Exempt Volume|TotalVolume|Market\n"
    with pytest.raises(DataSourceError):
        parse_finra_file(header + "20261340|AAPL|2|0|3|Q\n1\n")
    with pytest.raises(DataSourceError):
        parse_finra_file(header + "20261210|AAPL|-2|0|3|Q\n1\n")


def test_finra_rejects_short_exempt_greater_than_short():
    raw = (
        "Date|Symbol|ShortVolume|Short Exempt Volume|TotalVolume|Market\n"
        "20261210|AAPL|10|11|20|Q\n1\n"
    )
    with pytest.raises(DataSourceError, match="Short-exempt"):
        parse_finra_file(raw)


def test_aggregate_facility_rows_before_ratio():
    rows = [
        {"date":"2026-12-10","symbol":"AAPL","short_volume":600,"short_exempt_volume":20,"total_volume":1000,"market":"Q"},
        {"date":"2026-12-10","symbol":"AAPL","short_volume":400,"short_exempt_volume":10,"total_volume":1000,"market":"N"},
        {"date":"2026-12-11","symbol":"AAPL","short_volume":300,"short_exempt_volume":0,"total_volume":1000,"market":"Q"},
    ]
    result = analyze_rows(rows)
    item = result["symbol_summaries"][0]
    assert result["symbols_observed"] == 1
    assert item["observed_days"] == 2
    assert item["daily_observations"][0]["short_volume_ratio"] == 0.5
    assert item["daily_observations"][1]["short_volume_ratio"] == 0.3


SEC_CSV = (
    "Ticker,Date,Security,McapRank,TurnRank,VolatilityRank,PriceRank,"
    "Cancels,Trades,LitTrades,OddLots,Hidden,TradesForHidden,OrderVol,"
    "TradeVol,LitVol,OddLotVol,HiddenVol,TradeVolForHidden\n"
    "AAPL,2026-07-01,Common Stock,1,1,2,1,100,50,40,10,5,3,10000,8000,7000,500,1000,700\n"
    "MSFT,2026-07-01,Common Stock,1,1,2,1,200,60,50,10,6,4,12000,9000,8000,400,1200,800\n"
)


def test_sec_parser_filters_symbols_and_parses_market_metrics():
    rows = parse_sec_market_structure_csv(SEC_CSV, ["AAPL"])
    assert len(rows) == 1
    assert rows[0]["symbol"] == "AAPL"
    assert rows[0]["trades"] == 50
    assert rows[0]["littrades"] == 40
    assert rows[0]["tradevol"] == 8000


def test_sec_parser_rejects_missing_required_columns():
    with pytest.raises(DataSourceError, match="missing columns"):
        parse_sec_market_structure_csv("Ticker,Date\nAAPL,2026-07-01\n", ["AAPL"])


def test_sec_archive_download_and_sha256_are_reproducible():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("individual_security_2026_q3.csv", SEC_CSV)
    payload = buffer.getvalue()

    class FakeResponse:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self, size=-1):
            return payload[:size] if size >= 0 else payload

    with patch("agix_experiment_002.urllib.request.urlopen", return_value=FakeResponse()):
        result = fetch_sec_market_structure_quarter(2026, 3, ["AAPL"])
    assert result["matched_rows"] == 1
    assert len(result["sha256"]) == 64
    assert result["rows"][0]["symbol"] == "AAPL"


def test_sec_rejects_invalid_quarter_and_symbol_count():
    with pytest.raises(ValueError, match="quarter"):
        fetch_sec_market_structure_quarter(2026, 5, ["AAPL"])
    with pytest.raises(ValueError, match="between 1 and 25"):
        fetch_sec_market_structure_quarter(2026, 3, [])


from agix_experiment_002 import parse_cboe_vix_csv


def test_cboe_vix_parser_filters_requested_date_range():
    raw = (
        "DATE,OPEN,HIGH,LOW,CLOSE\\n"
        "12/09/2026,22.71,23.33,20.47,20.73\\n"
        "12/10/2026,21.70,22.27,19.89,22.16\\n"
        "12/11/2026,22.00,23.00,21.00,22.50\\n"
    )
    rows = parse_cboe_vix_csv(raw, date(2026, 12, 9), date(2026, 12, 10))
    assert len(rows) == 2
    assert rows[0]["date"] == "2026-12-09"
    assert rows[1]["close"] == 22.16


def test_cboe_vix_parser_accepts_iso_dates_and_rejects_bad_ohlc():
    raw = (
        "Date,Open,High,Low,Close\\n"
        "2026-12-10,21,22,20,21.5\\n"
    )
    rows = parse_cboe_vix_csv(raw, date(2026, 12, 10), date(2026, 12, 10))
    assert rows[0]["close"] == 21.5

    invalid = "DATE,OPEN,HIGH,LOW,CLOSE\\n12/10/2026,21,22,23,21\\n"
    with pytest.raises(DataSourceError, match="OHLC low"):
        parse_cboe_vix_csv(invalid, date(2026, 12, 10), date(2026, 12, 10))
