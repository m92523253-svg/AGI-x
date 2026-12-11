"""AGI-X Research Experiment 002: reproducible FINRA short-volume data study.

This first vertical slice is a descriptive market-structure investigation, not
a vulnerability verdict. FINRA Reg SHO daily files cover volume reported to
FINRA facilities; they are not consolidated market-wide short interest.
"""
from __future__ import annotations

import csv
import hashlib
import io
import statistics
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import date, timedelta
from typing import Any

FINRA_DAILY_URL = "https://cdn.finra.org/equity/regsho/daily/CNMSshvol{date}.txt"
USER_AGENT = "AGI-X-Research/0.1 (reproducible public-data research)"


class DataSourceError(RuntimeError):
    pass


def _number(value: str) -> float:
    value = value.strip()
    return float(value) if value else 0.0


def parse_finra_file(raw: str) -> list[dict[str, Any]]:
    """Parse FINRA pipe-delimited CNMS daily file, ignoring its trailer row."""
    lines = [line for line in raw.splitlines() if line.strip()]
    if not lines:
        raise DataSourceError("FINRA file was empty")
    reader = csv.DictReader(io.StringIO("\n".join(lines)), delimiter="|")
    required = {"Date", "Symbol", "ShortVolume", "ShortExemptVolume", "TotalVolume"}
    if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
        raise DataSourceError(f"Unexpected FINRA file header: {reader.fieldnames!r}")

    parsed = []
    for row in reader:
        symbol = (row.get("Symbol") or "").strip().upper()
        trade_date = (row.get("Date") or "").strip()
        # FINRA's final trailer line is not a security record.
        if not symbol or not trade_date.isdigit() or len(trade_date) != 8:
            continue
        short_volume = _number(row.get("ShortVolume") or "0")
        exempt_volume = _number(row.get("ShortExemptVolume") or "0")
        total_volume = _number(row.get("TotalVolume") or "0")
        if min(short_volume, exempt_volume, total_volume) < 0:
            raise DataSourceError(f"Negative volume in FINRA record for {symbol}")
        if exempt_volume > short_volume:
            raise DataSourceError(f"Short-exempt volume exceeds short volume for {symbol}")
        parsed.append({
            "date": f"{trade_date[0:4]}-{trade_date[4:6]}-{trade_date[6:8]}",
            "symbol": symbol,
            "short_volume": short_volume,
            "short_exempt_volume": exempt_volume,
            "total_volume": total_volume,
            "market": (row.get("Market") or "").strip(),
        })
    return parsed


def fetch_finra_day(day: date, timeout: int = 20) -> tuple[list[dict[str, Any]], str, str]:
    url = FINRA_DAILY_URL.format(date=day.strftime("%Y%m%d"))
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = response.read()
    except urllib.error.HTTPError as exc:
        if exc.code in (403, 404):
            return [], url, "not_published_or_unavailable"
        raise DataSourceError(f"FINRA returned HTTP {exc.code} for {day}") from exc
    except Exception as exc:
        raise DataSourceError(f"Could not retrieve FINRA data for {day}: {exc}") from exc

    digest = hashlib.sha256(payload).hexdigest()
    try:
        text = payload.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise DataSourceError(f"FINRA file for {day} was not UTF-8") from exc
    rows = parse_finra_file(text)
    return rows, url, digest


def analyze_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate facility rows and compute descriptive per-symbol ratios."""
    by_symbol_day: dict[tuple[str, str], dict[str, float]] = defaultdict(
        lambda: {"short_volume": 0.0, "short_exempt_volume": 0.0, "total_volume": 0.0}
    )
    for row in rows:
        key = (row["symbol"], row["date"])
        for field in ("short_volume", "short_exempt_volume", "total_volume"):
            by_symbol_day[key][field] += float(row[field])

    by_symbol: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for (symbol, day), totals in sorted(by_symbol_day.items()):
        total = totals["total_volume"]
        by_symbol[symbol].append({
            "date": day,
            **totals,
            "short_volume_ratio": totals["short_volume"] / total if total else None,
            "short_exempt_share_of_short": (
                totals["short_exempt_volume"] / totals["short_volume"]
                if totals["short_volume"] else None
            ),
        })

    summaries = []
    for symbol, observations in by_symbol.items():
        ratios = [x["short_volume_ratio"] for x in observations if x["short_volume_ratio"] is not None]
        if not ratios:
            continue
        summaries.append({
            "symbol": symbol,
            "observed_days": len(observations),
            "median_short_volume_ratio": statistics.median(ratios),
            "mean_short_volume_ratio": statistics.fmean(ratios),
            "min_short_volume_ratio": min(ratios),
            "max_short_volume_ratio": max(ratios),
            "total_reported_volume": sum(x["total_volume"] for x in observations),
            "daily_observations": observations,
        })

    summaries.sort(key=lambda x: (-x["median_short_volume_ratio"], x["symbol"]))
    return {
        "symbols_observed": len(summaries),
        "symbol_summaries": summaries,
        "methodology": {
            "aggregation": "Sum FINRA CNMS rows by symbol and trade date before computing ratios.",
            "ratio": "reported short volume / FINRA-reported total volume",
            "interpretation": (
                "Descriptive off-exchange/FINRA-facility reporting statistic only. "
                "It is not short interest, net short positioning, proof of manipulation, "
                "or a market-wide consolidated short-sale ratio."
            ),
        },
    }


def run_experiment(start_date: date, end_date: date) -> dict[str, Any]:
    if end_date < start_date:
        raise ValueError("end_date must be on or after start_date")
    if (end_date - start_date).days > 13:
        raise ValueError("A single run is limited to a 14-calendar-day window")

    all_rows: list[dict[str, Any]] = []
    sources = []
    unavailable = []
    current = start_date
    while current <= end_date:
        if current.weekday() < 5:
            rows, url, digest_or_status = fetch_finra_day(current)
            if digest_or_status == "not_published_or_unavailable":
                unavailable.append(current.isoformat())
                sources.append({"date": current.isoformat(), "url": url, "status": digest_or_status})
            else:
                all_rows.extend(rows)
                sources.append({
                    "date": current.isoformat(),
                    "url": url,
                    "sha256": digest_or_status,
                    "rows": len(rows),
                    "status": "retrieved",
                })
        current += timedelta(days=1)

    analysis = analyze_rows(all_rows)
    retrieved = [x for x in sources if x["status"] == "retrieved"]
    return {
        "experiment_id": "AGIX-RE-002",
        "title": "U.S. Equity Market Structure: FINRA Reg SHO Short-Volume Observability",
        "status": "completed" if all_rows else "insufficient_data",
        "research_question": (
            "How do FINRA-reported daily short-sale volume ratios vary across securities "
            "and dates, and which observations merit independent follow-up?"
        ),
        "data_source": "FINRA Consolidated NMS short-sale volume daily files (CNMS)",
        "date_range": {"start": start_date.isoformat(), "end": end_date.isoformat()},
        "retrieved_days": len(retrieved),
        "unavailable_days": unavailable,
        "row_count": len(all_rows),
        "source_manifest": sources,
        "analysis": analysis,
        "evidence_level": "DESCRIPTIVE_PUBLIC_DATA",
        "limitations": [
            "FINRA daily short-sale volume is not short interest or net short positioning.",
            "The files cover FINRA reporting facilities and are not a complete consolidated view of every U.S. venue.",
            "Short-volume ratios alone do not establish abusive trading, manipulation, or a structural vulnerability.",
            "No causal inference is made; follow-up requires independent datasets and adversarial review.",
            "Unavailable files may reflect holidays, publication timing, or source access behavior.",
        ],
        "reproducibility": {
            "parser": "AGI-X experiment_002.parse_finra_file",
            "aggregation": "symbol x trade_date",
            "source_hashes": "SHA-256 recorded per retrieved daily source file",
        },
    }
