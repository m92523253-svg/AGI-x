# AGI-X Research Experiment 002

## Purpose

Build a reproducible investigation of U.S. equity-market structure. The active daily pipeline combines FINRA-reported short-sale volume with Cboe VIX market-volatility context. A separate SEC MIDAS quarterly adapter is present for historical cross-checking but remains experimental because SEC blocked the GitHub-hosted live smoke test with HTTP 403.

## Live-integrated public sources

### 1. FINRA Reg SHO daily CNMS files
- URL pattern: `https://cdn.finra.org/equity/regsho/daily/CNMSshvolYYYYMMDD.txt`
- Pipe-delimited file with header, records and numeric trailer.
- Parser supports header aliases and validates trailer count, dates, finite non-negative volumes and logical volume bounds.
- Aggregation: sum facility rows by symbol and trade date before ratios.
- Provenance: SHA-256 and source URL for every retrieved daily file.

### 2. Cboe VIX daily history
- URL: `https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv`
- Parses DATE, OPEN, HIGH, LOW and CLOSE; filters requested window.
- Validates OHLC bounds and records SHA-256.
- VIX is expected 30-day S&P 500 volatility context, not a direct liquidity measure.

## Experimental adapter: SEC MIDAS individual-security metrics
- Endpoint: `POST /api/research/experiment-002/sec-market-structure`
- Input: year, quarter and 1–25 ticker symbols.
- SEC archive access from GitHub Actions returned HTTP 403.
- Mocked ZIP/CSV parser tests passed; live access remains unverified and is not required for the active FINRA+Cboe pipeline.

## Interpretation rules
1. FINRA daily short-sale volume is not short interest or net short positioning.
2. FINRA files do not include all non-publicly disseminated activity and are not consolidated with exchange short-sale data.
3. VIX measures expected S&P 500 volatility, not liquidity.
4. SEC MIDAS trade/order metrics are not short-sale position data.
5. No single ratio or metric proves manipulation, abusive trading or causation.
6. Structural findings require independent datasets, alternative explanations, confounder checks and adversarial review.
7. Missing/unpublished files are reported as unavailable, never silently converted to zero.

## Not integrated
- FINRA Weekly Summary production API requires real FINRA API credentials and bounded filtered queries.
- SEC per-security-per-exchange archives are large and excluded from the initial workflow.
- NYSE TAQ may require licensing and is not treated as freely available.

## Public references
- FINRA daily file layout: https://www.finra.org/sites/default/files/DailyShortSaleVolumeFileLayout.pdf
- FINRA short-sale volume limitations: https://www.finra.org/sites/default/files/2019-07/information-notice-051019.pdf
- Cboe VIX historical data: https://www.cboe.com/tradable_products/vix/vix_historical_data
- Cboe VIX methodology: https://cdn.cboe.com/resources/vix/VIX_Methodology.pdf
- FINRA API docs: https://developer.finra.org/docs
- SEC individual-security data: https://www.sec.gov/data-research/sec-markets-data/marketstructuredata-security
