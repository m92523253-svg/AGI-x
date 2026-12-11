# AGI-X Research Experiment 002

## Purpose

Build a reproducible investigation of U.S. equity-market structure. The first
research slice measures FINRA-reported short-sale volume and cross-checks
selected securities against independent SEC MIDAS market-activity metrics.
This is descriptive screening, not a finding of manipulation or vulnerability.

## Integrated public data sources

### 1. FINRA Reg SHO daily CNMS files

- Endpoint: `POST /api/research/experiment-002`
- Input: `start_date` and `end_date` (ISO dates).
- Maximum window: 14 calendar days; future dates are rejected.
- URL pattern:
  `https://cdn.finra.org/equity/regsho/daily/CNMSshvolYYYYMMDD.txt`
- Format: pipe-delimited file with a header, records and numeric trailer.
- Parser accepts header aliases with spaces and without spaces, validates the
  record-count trailer, dates, finite non-negative volumes and logical volume
  bounds. Decimal volumes are retained.
- Aggregation: sum facility rows by symbol and trade date before calculating
  ratios.
- Provenance: SHA-256 digest and source URL for every retrieved daily file.

### 2. SEC MIDAS metrics by individual security

- Endpoint: `POST /api/research/experiment-002/sec-market-structure`
- Input: `year`, `quarter` and 1–25 ticker `symbols`.
- Source page:
  https://www.sec.gov/data-research/sec-markets-data/marketstructuredata-security
- Archive URL pattern:
  `https://www.sec.gov/files/opa/data/market-structure/metrics-individual-security/individual_security_YYYY_qN.zip`
- The SEC archive is fetched in memory, limited to 32 MiB compressed and
  512 MiB uncompressed. No archive files are extracted to disk.
- The parser selects only requested tickers and validates required fields:
  Ticker, Date, Trades, LitTrades, OddLots, Hidden, OrderVol, TradeVol,
  LitVol, OddLotVol and HiddenVol.
- Provenance: SHA-256 digest, archive URL, archive size and CSV member name.
- The SEC page lists quarterly archives from January 2012 through September
  2026. The latest available quarter may lag the requested FINRA dates.

## Interpretation rules

1. FINRA short-sale volume is not short interest or net short positioning.
2. FINRA files exclude some non-publicly disseminated activity and are not
   consolidated with exchange short-sale data.
3. SEC MIDAS trade/order metrics provide market-activity context; they are not
   short-sale position data.
4. A high short-volume ratio, hidden-volume metric or cancellation metric does
   not establish manipulation, abusive trading or causation.
5. A proposed structural finding requires independent datasets, alternative
   explanations, confounder checks and adversarial review.
6. Missing or unpublished files are reported as unavailable, never silently
   converted to zero.

## Automated tests

Tests use deterministic fixtures and mocked HTTP responses. They do not depend
on a live market, external credentials or trading accounts.

```bash
python -m pip install pytest
python -m pytest -q test_experiment_002.py
```

Coverage includes official FINRA header spacing, decimal values, valid empty
days, trailer mismatch, invalid dates and volumes, aggregation, SEC CSV field
validation, ticker filtering, ZIP parsing, SHA-256 provenance and invalid
request bounds.

## Example requests

FINRA daily data:

```bash
curl -X POST http://127.0.0.1:8000/api/research/experiment-002 \
  -H "Content-Type: application/json" \
  -d '{"start_date":"2026-12-01","end_date":"2026-12-10"}'
```

SEC quarterly cross-check:

```bash
curl -X POST http://127.0.0.1:8000/api/research/experiment-002/sec-market-structure \
  -H "Content-Type: application/json" \
  -d '{"year":2026,"quarter":3,"symbols":["AAPL","MSFT"]}'
```

## Not yet integrated

FINRA's Weekly Summary dataset requires FINRA API platform credentials and
supports large, filtered query workflows. It is deliberately not called
anonymously or with invented credentials. Add it after a real FINRA API token
is provisioned. SEC per-security-per-exchange archives are much larger
(approximately 200 MiB for 2026 Q3), so the initial adapter uses the smaller
individual-security archive and does not download the exchange-partitioned
archive.

NYSE TAQ historical data may require licensing and is not treated as freely
available.

## Public references

- FINRA daily file layout:
  https://www.finra.org/sites/default/files/DailyShortSaleVolumeFileLayout.pdf
- FINRA explanation of short-sale volume limitations:
  https://www.finra.org/sites/default/files/2019-07/information-notice-051019.pdf
- FINRA weekly summary API:
  https://developer.finra.org/docs/api-explorer/query_api-equity-weekly_summary
- FINRA API access and responsible-use guidance:
  https://developer.finra.org/docs
- SEC individual-security data:
  https://www.sec.gov/data-research/sec-markets-data/marketstructuredata-security
- SEC MIDAS overview:
  https://www.sec.gov/securities-topics/market-structure-analytics/midas-market-information-data-analytics-system
