# AGI-X Research Experiment 002

## Purpose

Build a reproducible investigation of U.S. equity-market structure. The first
implemented data slice measures how FINRA-reported daily short-sale volume
ratios vary across symbols and trading dates. This is a descriptive screening
exercise: it does not, by itself, identify manipulation or prove a structural
market vulnerability.

## Current implementation

- API: `POST /api/research/experiment-002`
- Input: `start_date` and `end_date` in ISO date format.
- Maximum request window: 14 calendar days.
- Source: FINRA's public consolidated NMS Reg SHO daily short-volume files:
  `https://cdn.finra.org/equity/regsho/daily/CNMSshvolYYYYMMDD.txt`
- Parser: pipe-delimited, validates required fields, non-negative volumes and
  short-exempt volume not exceeding short volume; ignores the trailer row.
- Aggregation: sum records by symbol and trade date before calculating ratios.
- Provenance: SHA-256 digest and source URL recorded for every retrieved file.
- Output: coverage, unavailable dates, row counts, symbol-level descriptive
  statistics, daily observations, methodology and limitations.

## Interpretation rules

1. Short-sale volume is not short interest and does not represent net short
   positioning.
2. A FINRA-reported short-volume ratio is not a complete consolidated
   market-wide ratio across every U.S. venue.
3. A high ratio is not evidence of manipulation, abusive trading, or a
   structural vulnerability.
4. Any candidate observation must be cross-checked against independent data,
   alternative explanations, reporting coverage and relevant market context.
5. Missing daily files are recorded as unavailable; they are not silently
   interpreted as zero trading activity.

## Research progression

This first slice is the data-ingestion and reproducibility baseline. The next
stages should add:

- FINRA weekly ATS / non-ATS transparency data to study off-exchange
  concentration and venue-level changes.
- SEC market-structure downloads and MIDAS-derived metrics where downloadable
  data supports the proposed question.
- Price, volume, volatility and liquidity context from independent public
  sources.
- Pre-registered hypotheses, explicit null hypotheses and confounder checks.
- Adversarial review and independent re-analysis before promoting any finding.

## Public references

- FINRA Reg SHO daily short-sale volume guide:
  https://www.finra.org/sites/default/files/2020-12/short-sale-volume-user-guide.pdf
- FINRA daily file layout:
  https://www.finra.org/sites/default/files/2021-07/DailyShortSaleVolumeFileLayout.pdf
- FINRA weekly ATS / non-ATS summary API:
  https://developer.finra.org/docs/api-explorer/query_api-equity-weekly_summary
- SEC Market Structure Data Downloads:
  https://www.sec.gov/data-research/market-structure-data
- SEC MIDAS overview:
  https://www.sec.gov/securities-topics/market-structure-analytics/midas-market-information-data-analytics-system
- NYSE Daily TAQ description (licensed historical data):
  https://www.nyse.com/data-products/catalog/daily-taq/

## Run locally

Install the backend requirements, then start the service:

```bash
pip install -r requirements.txt
uvicorn app:app --host 127.0.0.1 --port 8000
```

Example request:

```bash
curl -X POST http://127.0.0.1:8000/api/research/experiment-002 \
  -H "Content-Type: application/json" \
  -d '{"start_date":"2026-12-01","end_date":"2026-12-05"}'
```

The first run retrieves only the requested weekday files. It performs no
trading, account access, transactions or write operations against data
providers.
