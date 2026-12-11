"""Live smoke test for FINRA Reg SHO and Cboe VIX public data sources."""
from datetime import date, timedelta

from agix_experiment_002 import (
    DataSourceError,
    fetch_cboe_vix,
    fetch_finra_day,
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

    start = today - timedelta(days=14)
    vix = fetch_cboe_vix(start, today)
    if not vix["rows"]:
        raise RuntimeError("Cboe VIX history loaded but returned no recent observations")
    print(
        "CBOE VIX LIVE OK:",
        "rows=", vix["row_count"],
        "sha256=", vix["sha256"],
        "url=", vix["url"],
    )


if __name__ == "__main__":
    main()
