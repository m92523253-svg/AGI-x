# AGI-X Research Experiment 002

## Purpose

Build a reproducible investigation of U.S. equity-market structure. The active
daily pipeline combines FINRA-reported short-sale volume with Cboe VIX market
volatility context. A separate SEC MIDAS quarterly adapter is present for
historical cross-checking but remains experimental because SEC blocked the
GitHub-hosted live smoke test with HTTP 403.

## Live-integrated public sources

### 1. FINRA Reg SHO daily CNMS files

- Endpoint: `POST /api/research/experiment-002`
- Input: `start_date` and `end_date` (ISO dates).
- Maximum window: 14 calendar days; future dates are rejected.
- URL pattern:
  `https://cdn.finra.org/equity/regsho/daily/CNMSshvolYYYYMMDD.txt`
- Format: pipe-delimited file with a header, records and numeric trailer.
- Parser accepts header aliases with spaces and without spaces, validates the
  record-count trailer, dates, finite non-negative volumes and logical volume
  bounds. Decimal values are retained.
- Aggregation: sum facility rows by symbol and trade date before calculating
  ratios.
- Provenance: SHA-256 digest and source URL for every retrieved daily file.

### 2. Cboe VIX daily history

- Automatically fetched as part of the FINRA experiment date window.
- Official Cboe CSV:
  `https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv`
- Parses DATE, OPEN, HIGH, LOW and CLOSE; filters to the requested date window.
- Validates OHLC bounds and records the downloaded file's SHA-256 digest.
- VIX is options-implied expected 30-day S&P 500 volatility. It is contextual
  risk-regime information, not a direct measure of security-level liquidity.

## Experimental adapter: SEC MIDAS individual-security metrics

- Endpoint: `POST /api/research/experiment-002/sec-market-structure`
- Input: `year`, `quarter` and 1–25 ticker `symbols`.
- Archive URL pattern:
  `https://www.sec.gov/files/opa/data/market-structure/metrics-individual-security/individual_security_YYYY_qN.zip`
- Parser validates the SEC ticker/date/trade/order metrics, filters requested
  tickers, and records ZIP SHA-256 provenance.
- SEC's page lists data through September 2026:
  https://www.sec.gov/data-research/sec-markets-data/marketstructuredata-security
- **Live access status:** the SEC archive returned HTTP 403 from the GitHub
  Actions runner. The adapter passes mocked ZIP/CSV tests, but live SEC download
  is not yet verified from the eventual deployment environment. It is not
  required for the active FINRA+Cboe pipeline.

## Automated tests and live smoke checks

Tests use deterministic fixtures and mocked HTTP responses; no live account or
financial transaction is involved.

```bash
python -m pip install pytest fastapi pydantic httpx
mkdir -p /tmp/agix-re002-tests
cp agix_experiment_002.py test_experiment_002.py app.py /tmp/agix-re002-tests/
cd /tmp/agix-re002-tests
python -m pytest -q
cd -
python -m py_compile agix_experiment_002.py app.py smoke_experiment_002_sources.py
python smoke_experiment_002_sources.py
```

The live smoke script searches the preceding eight calendar days for a
published FINRA daily file and fetches Cboe VIX history for the preceding
14 days. It prints source URLs, row counts and SHA-256 digests.

The GitHub Actions workflow isolates the focused tests from unrelated root
package imports. Latest completed run: **17 tests passed**, Python compilation
passed, and the live FINRA/Cboe source smoke test passed. It reports source
row counts and SHA-256 digests.

## Interpretation rules

1. FINRA daily short-sale volume is not short interest or net short positioning.
2. FINRA files exclude some non-publicly disseminated activity and are not
   consolidated with exchange short-sale data.
3. VIX measures expected S&P 500 volatility, not liquidity, and is not a
   direct control for security-level trading conditions.
4. SEC MIDAS trade/order metrics provide market-activity context; they are not
   short-sale position data.
5. A high short-volume ratio, VIX level, hidden-volume metric or cancellation
   metric does not establish manipulation, abusive trading or causation.
6. A proposed structural finding requires independent datasets, alternative
   explanations, confounder checks and adversarial review.
7. Missing or unpublished files are reported as unavailable, never silently
   converted to zero.

## Not yet integrated

FINRA Weekly Summary provides OTC ATS and non-ATS weekly aggregate trading data.
Its production Query API requires FINRA API platform credentials and bounded,
filtered queries. It is not called anonymously or with invented credentials;
integrate it after a real FINRA API token is provisioned.

SEC per-security-per-exchange archives are approximately 200 MiB for 2026 Q3,
so they are excluded from the initial workflow. NYSE TAQ historical data may
require licensing and is not treated as freely available.

## Public references

- FINRA daily file layout:
  https://www.finra.org/sites/default/files/DailyShortSaleVolumeFileLayout.pdf
- FINRA explanation of short-sale volume limitations:
  https://www.finra.org/sites/default/files/2019-07/information-notice-051019.pdf
- Cboe VIX historical data:
  https://www.cboe.com/tradable_products/vix/vix_historical_data
- Cboe VIX methodology:
  https://cdn.cboe.com/resources/vix/VIX_Methodology.pdf
- FINRA weekly summary API:
  https://developer.finra.org/docs/api-explorer/query_api-equity-weekly_summary
- FINRA API access and responsible-use guidance:
  https://developer.finra.org/docs
- SEC individual-security data:
  https://www.sec.gov/data-research/sec-markets-data/marketstructuredata-security
- SEC MIDAS overview:
  https://www.sec.gov/securities-topics/market-structure-analytics/midas-market-information-data-analytics-system
