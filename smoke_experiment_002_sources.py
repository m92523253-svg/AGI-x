"""One-shot live-source smoke test; run manually or in CI when external sources are reachable."""
from datetime import date, timedelta

from agix_experiment_002 import (
    DataSourceError,
    fetch_finra_day,
    fetch_sec_market_structure_quarter,
)


def main() -> None:
    today = date.today()
    finra_result = None
    for offset in range(1, 9):
        day = today - timedelta(days=offset)
        if day.weekday() >= 5:
            continue
        try:
            rows, url, digest_or_status = fetch_finra_day(day)
        except DataSourceError as exc:
            print(f"FINRA transient/source error for {day}: {exc}")
            continue
        if digest_or_status != "not_published_or_unavailable":
            assert len(digest_or_status) == 64
            finra_result = (day, len(rows), digest_or_status, url)
            break
    if finra_result is None:
        raise RuntimeError("No accessible FINRA daily file found in the last 8 calendar days")
    print(
        "FINRA LIVE OK:",
        finra_result[0],
        "rows=", finra_result[1],
        "sha256=", finra_result[2],
        "url=", finra_result[3],
    )

    sec = fetch_sec_market_structure_quarter(2026, 3, ["AAPL", "MSFT"])
    if not sec["rows"]:
        raise RuntimeError("SEC MIDAS archive loaded but returned no AAPL/MSFT observations")
    print(
        "SEC MIDAS LIVE OK:",
        "rows=", sec["matched_rows"],
        "sha256=", sec["sha256"],
        "archive_bytes=", sec["archive_bytes"],
        "csv=", sec["csv_member"],
    )


if __name__ == "__main__":
    main()
