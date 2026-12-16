# AGI-X Task 002 — Financial Data Archive

## Scope
This archive contains the four original source files supplied for AGIX-RE-002:
- FINRA CNMS daily short-sale volume: 2026-12-08, 2026-12-09, 2026-12-10
- Cboe VIX historical daily price CSV

## Archive layout
- `raw/finra/` — original FINRA pipe-delimited `.txt` files, unchanged
- `raw/cboe/` — original Cboe `VIX_History.csv`, unchanged
- `processed/finra_YYYY-MM-DD.csv` — parsed daily FINRA data with derived ratios
- `processed/finra_all_3_days.csv` — combined three-day FINRA rows
- `processed/finra_daily_summary.csv` — daily volume totals and weighted short-volume ratios
- `processed/cboe_vix_task002_dates.csv` — VIX OHLC observations for the three task dates
- `processed/finra_vix_daily_join.csv` — joined daily FINRA summary and VIX values
- `processed/task002_reconstructed_output.json` — machine-readable reconstruction, not the original deployed API response
- `metadata/source_manifest.json` — source URLs, sizes, SHA-256 values, and validation
- `metadata/SHA256SUMS.txt` — checksums for every file in this archive except this checksum list itself

## FINRA source fields
`Date`, `Symbol`, `ShortVolume`, `ShortExemptVolume`, `TotalVolume`, `Market`.
The raw files are pipe-delimited. They include a final trailer line containing the source row count. Parsed CSVs retain the source columns and add:
- `ShortVolumeRatio = ShortVolume / TotalVolume`
- `ShortExemptShareOfShortVolume = ShortExemptVolume / ShortVolume`
Undefined ratios are blank where the denominator is zero.

## Important interpretation limits
- FINRA daily short-sale volume is a measure of reported short-sale transaction volume. It is **not** the same as outstanding short interest or a net short position.
- `ShortExemptVolume` is a component of the short-sale volume reporting; do not add it to `ShortVolume` again.
- VIX is a broad market-implied volatility measure; it is not a direct measure of liquidity.
- This archive covers only three trading dates. It supports descriptive comparison, not causal claims, manipulation conclusions, or robust statistical inference.
- The original deployed Task 002 API response body was not preserved. The included JSON is a reproducible reconstruction from the uploaded source files, not a claim that the original API output was recovered.

## Sources
- FINRA daily files: https://cdn.finra.org/equity/regsho/daily/CNMSshvolYYYYMMDD.txt
- FINRA file layout: https://www.finra.org/sites/default/files/DailyShortSaleVolumeFileLayout.pdf
- FINRA interpretation note: https://syndication.finra.org/content/short-interest-what-it-what-it-not
- Cboe VIX historical data: https://www.cboe.com/tradable_products/vix/vix_historical_data
- Cboe historical CSV: https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv
