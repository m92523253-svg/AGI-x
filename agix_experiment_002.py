"""AGI-X Research Experiment 002 public market-structure data adapters.

FINRA daily CNMS short-volume files are the primary daily source. SEC MIDAS
individual-security quarterly metrics provide an independent historical
market-activity cross-check. Neither source alone proves manipulation or a
structural vulnerability.
"""
from __future__ import annotations

import csv
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import math
import statistics
import urllib.error
import urllib.request
import zipfile
from collections import defaultdict
from datetime import date, datetime, timedelta
from typing import Any, TextIO

FINRA_DAILY_URL = "https://cdn.finra.org/equity/regsho/daily/CNMSshvol{date}.txt"
SEC_QUARTER_URL = (
    "https://www.sec.gov/files/opa/data/market-structure/"
    "metrics-individual-security/individual_security_{year}_q{quarter}.zip"
)
USER_AGENT = "AGI-X-Research/0.2 public-data research"
SEC_MAX_DOWNLOAD_BYTES = 32 * 1024 * 1024
SEC_MAX_UNCOMPRESSED_BYTES = 512 * 1024 * 1024


class DataSourceError(RuntimeError):
    """Raised when a public data source cannot be safely interpreted."""


def _normalise_header(value: str) -> str:
    return "".join(ch.lower() for ch in value if ch.isalnum())


def _number(value: str, field: str, symbol: str) -> float:
    try:
        number = float(value.strip().replace(",", "")) if value.strip() else 0.0
    except (TypeError, ValueError) as exc:
        raise DataSourceError(f"Invalid {field} for {symbol}: {value!r}") from exc
    if not math.isfinite(number) or number < 0:
        raise DataSourceError(f"Invalid non-finite or negative {field} for {symbol}")
    return number


def _parse_trade_date(value: str, symbol: str) -> str:
    value = value.strip()
    try:
        if len(value) == 8 and value.isdigit():
            parsed = date(int(value[:4]), int(value[4:6]), int(value[6:8]))
        else:
            parsed = date.fromisoformat(value[:10])
    except ValueError as exc:
        raise DataSourceError(f"Invalid trade date for {symbol}: {value!r}") from exc
    return parsed.isoformat()


def parse_finra_file(raw: str) -> list[dict[str, Any]]:
    """Parse a FINRA pipe-delimited file and verify its mandatory row-count trailer."""
    lines = [line.strip("\r") for line in raw.lstrip("\ufeff").splitlines() if line.strip()]
    if len(lines) < 2:
        raise DataSourceError("FINRA file must contain a header and record-count trailer")

    headers = lines[0].split("|")
    positions = {_normalise_header(name): index for index, name in enumerate(headers)}
    aliases = {
        "date": ("date",),
        "symbol": ("symbol",),
        "short_volume": ("shortvolume",),
        "short_exempt_volume": ("shortexemptvolume",),
        "total_volume": ("totalvolume",),
        "market": ("market",),
    }
    required = ("date", "symbol", "short_volume", "short_exempt_volume", "total_volume")
    indexes: dict[str, int] = {}
    for field, names in aliases.items():
        for name in names:
            if name in positions:
                indexes[field] = positions[name]
                break
    missing = [field for field in required if field not in indexes]
    if missing:
        raise DataSourceError(f"FINRA file missing required columns: {missing}")

    trailer = lines[-1].strip()
    if "|" in trailer or not trailer.isdigit():
        raise DataSourceError("FINRA file is missing a valid numeric record-count trailer")
    expected_count = int(trailer)

    parsed: list[dict[str, Any]] = []
    for line_number, line in enumerate(lines[1:-1], start=2):
        cells = line.split("|")
        if len(cells) != len(headers):
            raise DataSourceError(
                f"FINRA row {line_number} has {len(cells)} columns; expected {len(headers)}"
            )
        symbol = cells[indexes["symbol"]].strip().upper()
        if not symbol:
            raise DataSourceError(f"FINRA row {line_number} has an empty symbol")
        trade_date = _parse_trade_date(cells[indexes["date"]], symbol)
        short_volume = _number(cells[indexes["short_volume"]], "short volume", symbol)
        exempt_volume = _number(
            cells[indexes["short_exempt_volume"]], "short-exempt volume", symbol
        )
        total_volume = _number(cells[indexes["total_volume"]], "total volume", symbol)
        if exempt_volume > short_volume:
            raise DataSourceError(f"Short-exempt volume exceeds short volume for {symbol}")
        if short_volume > total_volume:
            raise DataSourceError(f"Short volume exceeds total volume for {symbol}")
        market = cells[indexes["market"]].strip().upper() if "market" in indexes else ""
        parsed.append({
            "date": trade_date,
            "symbol": symbol,
            "short_volume": short_volume,
            "short_exempt_volume": exempt_volume,
            "total_volume": total_volume,
            "market": market,
        })

    if len(parsed) != expected_count:
        raise DataSourceError(
            f"FINRA trailer declares {expected_count} records but parsed {len(parsed)}"
        )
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
    """Aggregate reporting-facility rows by symbol and date before calculating ratios."""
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
        ratios = [
            x["short_volume_ratio"] for x in observations
            if x["short_volume_ratio"] is not None
        ]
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
                "Descriptive FINRA reporting-facility statistic only. It is not short interest, "
                "net short positioning, proof of manipulation, or a consolidated all-venue ratio."
            ),
        },
    }


def _sec_number(value: str, field: str, symbol: str) -> float:
    return _number(value, field, symbol)


def parse_sec_market_structure_csv(
    source: str | TextIO, symbols: list[str]
) -> list[dict[str, Any]]:
    """Parse SEC MIDAS individual-security CSV, returning only requested tickers."""
    stream = io.StringIO(source) if isinstance(source, str) else source
    reader = csv.DictReader(stream)
    if not reader.fieldnames:
        raise DataSourceError("SEC market-structure CSV has no header")
    fields = {_normalise_header(name): name for name in reader.fieldnames}
    required = (
        "ticker", "date", "trades", "littrades", "oddlots", "hidden",
        "ordervol", "tradevol", "litvol", "oddlotvol", "hiddenvol",
    )
    missing = [name for name in required if name not in fields]
    if missing:
        raise DataSourceError(f"SEC market-structure CSV missing columns: {missing}")

    wanted = {symbol.strip().upper() for symbol in symbols}
    output = []
    for row in reader:
        symbol = (row.get(fields["ticker"]) or "").strip().upper()
        if symbol not in wanted:
            continue
        item: dict[str, Any] = {
            "symbol": symbol,
            "date": _parse_trade_date(row.get(fields["date"]) or "", symbol),
        }
        for field in required[2:]:
            item[field] = _sec_number(row.get(fields[field]) or "", field, symbol)
        output.append(item)
    output.sort(key=lambda item: (item["symbol"], item["date"]))
    return output


def fetch_sec_market_structure_quarter(
    year: int, quarter: int, symbols: list[str], timeout: int = 45
) -> dict[str, Any]:
    """Fetch and safely parse one SEC quarterly archive for at most 25 symbols."""
    if year < 2012 or year > date.today().year:
        raise ValueError("SEC data year must be between 2012 and the current year")
    if quarter not in (1, 2, 3, 4):
        raise ValueError("quarter must be 1, 2, 3, or 4")
    normalised_symbols = sorted({s.strip().upper() for s in symbols if s.strip()})
    if not normalised_symbols or len(normalised_symbols) > 25:
        raise ValueError("Provide between 1 and 25 non-empty ticker symbols")

    url = SEC_QUARTER_URL.format(year=year, quarter=quarter)
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept-Encoding": "identity"}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = response.read(SEC_MAX_DOWNLOAD_BYTES + 1)
    except urllib.error.HTTPError as exc:
        raise DataSourceError(
            f"SEC quarterly archive unavailable (HTTP {exc.code}): {year} Q{quarter}"
        ) from exc
    except Exception as exc:
        raise DataSourceError(f"Could not retrieve SEC archive {year} Q{quarter}: {exc}") from exc

    if len(payload) > SEC_MAX_DOWNLOAD_BYTES:
        raise DataSourceError("SEC archive exceeds the 32 MiB compressed-download limit")
    digest = hashlib.sha256(payload).hexdigest()

    try:
        archive = zipfile.ZipFile(io.BytesIO(payload))
    except zipfile.BadZipFile as exc:
        raise DataSourceError("SEC response was not a valid ZIP archive") from exc
    with archive:
        members = [
            info for info in archive.infolist()
            if not info.is_dir() and info.filename.lower().endswith(".csv")
        ]
        if len(members) != 1:
            raise DataSourceError(
                f"Expected exactly one CSV in SEC archive; found {len(members)}"
            )
        member = members[0]
        if member.file_size > SEC_MAX_UNCOMPRESSED_BYTES:
            raise DataSourceError("SEC CSV exceeds the 512 MiB uncompressed-size limit")
        with archive.open(member, "r") as binary:
            with io.TextIOWrapper(binary, encoding="utf-8-sig", newline="") as text_stream:
                rows = parse_sec_market_structure_csv(text_stream, normalised_symbols)

    return {
        "source": "SEC MIDAS Metrics by Individual Security",
        "url": url,
        "sha256": digest,
        "archive_bytes": len(payload),
        "csv_member": member.filename,
        "requested_symbols": normalised_symbols,
        "matched_rows": len(rows),
        "rows": rows,
        "interpretation": (
            "Independent market-activity context. SEC trade/order metrics are not short-sale "
            "position data and do not establish causation or misconduct."
        ),
    }


CBOE_VIX_URL = "https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv"


def parse_cboe_vix_csv(raw: str, start_date: date, end_date: date) -> list[dict[str, Any]]:
    """Parse official Cboe daily VIX history and select the requested date window."""
    reader = csv.DictReader(io.StringIO(raw.lstrip(chr(0xFEFF))))
    if not reader.fieldnames:
        raise DataSourceError("Cboe VIX CSV has no header")
    fields = {_normalise_header(name): name for name in reader.fieldnames}
    required = ("date", "open", "high", "low", "close")
    missing = [field for field in required if field not in fields]
    if missing:
        raise DataSourceError(f"Cboe VIX CSV missing columns: {missing}")

    rows = []
    for row in reader:
        raw_day = (row.get(fields["date"]) or "").strip()
        if not raw_day:
            continue
        try:
            parsed_day = date.fromisoformat(raw_day[:10]) if "-" in raw_day else datetime.strptime(raw_day, "%m/%d/%Y").date()
        except ValueError as exc:
            raise DataSourceError(f"Invalid Cboe VIX date: {raw_day!r}") from exc
        if parsed_day < start_date or parsed_day > end_date:
            continue
        values = {
            field: _number(row.get(fields[field]) or "", field, "VIX")
            for field in ("open", "high", "low", "close")
        }
        if values["low"] > min(values["open"], values["close"], values["high"]):
            raise DataSourceError(f"Invalid VIX OHLC low bound on {parsed_day}")
        if values["high"] < max(values["open"], values["close"], values["low"]):
            raise DataSourceError(f"Invalid VIX OHLC high bound on {parsed_day}")
        rows.append({"date": parsed_day.isoformat(), **values})
    rows.sort(key=lambda item: item["date"])
    return rows


def fetch_cboe_vix(start_date: date, end_date: date, timeout: int = 25) -> dict[str, Any]:
    """Fetch Cboe's public VIX daily history and return selected observations with provenance."""
    request = urllib.request.Request(
        CBOE_VIX_URL, headers={"User-Agent": USER_AGENT, "Accept-Encoding": "identity"}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = response.read(5 * 1024 * 1024 + 1)
    except Exception as exc:
        raise DataSourceError(f"Could not retrieve Cboe VIX history: {exc}") from exc
    if len(payload) > 5 * 1024 * 1024:
        raise DataSourceError("Cboe VIX history exceeded the 5 MiB download limit")
    digest = hashlib.sha256(payload).hexdigest()
    try:
        raw = payload.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise DataSourceError("Cboe VIX CSV was not UTF-8") from exc
    rows = parse_cboe_vix_csv(raw, start_date, end_date)
    return {
        "source": "Cboe VIX Index Historical Daily Prices",
        "url": CBOE_VIX_URL,
        "sha256": digest,
        "status": "retrieved" if rows else "no_observations_in_range",
        "row_count": len(rows),
        "rows": rows,
        "interpretation": (
            "VIX is an options-implied measure of expected 30-day S&P 500 volatility; "
            "it is contextual risk-regime information, not a direct measure of equity liquidity."
        ),
    }


def fetch_finra_days(days: list[date], max_workers: int = 4) -> list[tuple[date, list[dict[str, Any]], str, str]]:
    """Fetch multiple FINRA dates concurrently, preserving input order.

    The worker cap is deliberately small to avoid stressing the public source.
    """
    ordered_days = list(days)
    if not ordered_days:
        return []
    workers = max(1, min(int(max_workers), 4, len(ordered_days)))
    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="agix-finra") as pool:
        results = list(pool.map(fetch_finra_day, ordered_days))
    return [
        (day, rows, url, digest_or_status)
        for day, (rows, url, digest_or_status) in zip(ordered_days, results)
    ]


def run_experiment(start_date: date, end_date: date) -> dict[str, Any]:
    if end_date < start_date:
        raise ValueError("end_date must be on or after start_date")
    if end_date > date.today():
        raise ValueError("end_date cannot be in the future")
    if (end_date - start_date).days > 13:
        raise ValueError("A single FINRA run is limited to a 14-calendar-day window")

    all_rows: list[dict[str, Any]] = []
    sources = []
    unavailable = []
    trading_days = []
    current = start_date
    while current <= end_date:
        if current.weekday() < 5:
            trading_days.append(current)
        current += timedelta(days=1)

    # Concurrent network I/O, with a hard cap of four requests in flight.
    for day, rows, url, digest_or_status in fetch_finra_days(trading_days):
        if digest_or_status == "not_published_or_unavailable":
            unavailable.append(day.isoformat())
            sources.append({
                "date": day.isoformat(), "url": url,
                "status": digest_or_status,
            })
        else:
            all_rows.extend(rows)
            sources.append({
                "date": day.isoformat(), "url": url,
                "sha256": digest_or_status, "rows": len(rows),
                "status": "retrieved",
            })

    try:
        vix_context = fetch_cboe_vix(start_date, end_date)
    except DataSourceError as exc:
        vix_context = {
            "source": "Cboe VIX Index Historical Daily Prices",
            "url": CBOE_VIX_URL,
            "status": "unavailable",
            "error": str(exc),
            "rows": [],
        }

    analysis = analyze_rows(all_rows)
    retrieved = [x for x in sources if x["status"] == "retrieved"]
    result = {
        "experiment_id": "AGIX-RE-002",
        "title": "U.S. Equity Market Structure: FINRA Short-Volume and Volatility Context",
        "status": "completed" if all_rows else "insufficient_data",
        "research_question": (
            "How do FINRA-reported daily short-sale volume ratios vary across securities "
            "and dates, and how do observations align with broad market volatility regimes?"
        ),
        "data_sources": [
            "FINRA Consolidated NMS short-sale volume daily files (CNMS)",
            "Cboe VIX Index historical daily prices",
        ],
        "date_range": {"start": start_date.isoformat(), "end": end_date.isoformat()},
        "retrieved_finra_days": len(retrieved),
        "unavailable_finra_days": unavailable,
        "finra_row_count": len(all_rows),
        "finra_source_manifest": sources,
        "analysis": analysis,
        "volatility_context": vix_context,
        "evidence_level": "DESCRIPTIVE_PUBLIC_DATA",
        "limitations": [
            "FINRA daily short-sale volume is not short interest or net short positioning.",
            "FINRA files do not include all non-publicly disseminated trades and are not consolidated with exchange short-sale data.",
            "VIX measures expected S&P 500 volatility, not liquidity, and is not a direct control for security-level trading conditions.",
            "Short-volume ratios alone do not establish abusive trading, manipulation, or a structural vulnerability.",
            "No causal inference is made; follow-up requires independent datasets and adversarial review.",
            "Unavailable FINRA files may reflect holidays, publication timing, or source access behavior.",
        ],
        "reproducibility": {
            "parser": "AGI-X experiment_002.parse_finra_file",
            "aggregation": "symbol x trade_date",
            "source_hashes": "SHA-256 recorded per retrieved FINRA daily file and Cboe VIX history file",
        },
    }
    # Independent specialist agents review the assembled result concurrently.
    from research_agents import ResearchReviewCoordinator
    result["agent_review"] = ResearchReviewCoordinator(max_workers=4).review(result)
    return result
