# Multi-market company and stock masters

U1 imports local listing exports into two shared Parquet tables. The company master identifies issuers. The stock master identifies individual exchange listings. Future financial statements will use `company_id`, and market prices will use `stock_id`.

For example, one verified issuer trading on both NSE and BSE has one company record and two listing records. Identical ticker text on NASDAQ and NYSE represents two listing identities. A listing without authoritative issuer data remains in the stock master with a null `company_id`; it can be linked later without changing its `stock_id`.

## Run a refresh

Install the project requirements, then place the locally obtained CSV and text exports in a directory. Run this command from the repository root:

```powershell
.venv\Scripts\python.exe -m quantlab.data.reference_pipeline --input-dir data/external/listings
```

Use `--output-dir` for a separate validation output, `--market-config` and `--universe-config` for alternative YAML files, and `--issuer-crosswalk` for reviewed issuer mappings. The crosswalk is a UTF-8 CSV with `exchange_mic,ticker,issuer_key`. Use a namespaced issuer key such as `lei:<identifier>`; use the same key for each verified listing of that issuer. Review ticker-based crosswalk entries against the source before reuse.

Market configuration determines which exports are expected, the exchange MIC, trading currency fallback, exchange time zone, and benchmark. One local source is configured per exchange. Use `enabled: false` to skip a market. Universe counts are independent of discovery; zero disables a cap category, and disabled markets do not contribute to the requested total. Screening and selection do not run during this refresh. The default portfolio reporting currency is EUR.

## Sources and limitations

| File | Supported format and coverage |
| --- | --- |
| `nasdaqlisted.txt`, `otherlisted.txt` | Nasdaq Trader pipe-delimited directories. NYSE uses exchange code N and the CQS symbol when supplied. Test issues, ETFs and flagged NextShares are excluded. The directories do not reliably classify all remaining instruments, which are stored as `equity_candidate`. The file creation footer is required and reported. [Directory specifications](https://www.nasdaqtrader.com/Trader.aspx?id=symboldirdefs) |
| `t7-xetr-allTradableInstruments.csv` | Semicolon-delimited Xetra export with an optional preamble. Common equity code `CS` is accepted. The adapter uses the mnemonic, MIC, currency, ISIN, instrument ID and update label when present. Active and PendingDeletion instrument statuses are recognized. [Xetra downloads](https://www.cashmarket.deutsche-boerse.com/cash-en/trading/Tradable-Instruments-Xetra/Downloads/xetra-downloads) |
| `EQUITY_L.csv` | NSE equity segment CSV. The adapter uses symbol, company label, series, ISIN, and listing date when supplied. EQ, BE and BZ series are accepted. Publication date is unavailable in the parsed format. [NSE securities available for trading](https://betanseapi.nseindia.com/static/market-data/securities-available-for-trading) |
| `bse_equity.csv` | Prepare a local interchange CSV with required `ticker,instrument_type`. Supported types are `equity`, `common_stock` and `preferred_stock`. Optional columns include `provider_symbol`, `provider_listing_id`, `isin`, `trading_currency`, `listing_date`, `delisting_date`, `is_active`, `issuer_key`, `security_name`, `company_name`, `country`, `sector`, `industry`, `reporting_currency`, and `website`. Use ISO dates and true/false status. Native export headers and cadence are unverified because the site returned HTTP 403 during review. [BSE securities directory](https://www.bseindia.com/corporates/List_Scrips.html) |

Use UTF-8 files and preserve the original exports when transcoding or preparing the BSE CSV. Export availability does not establish reuse or redistribution rights. Check the applicable provider terms and keep original or licensed listings out of shared fixtures. Fixtures use synthetic data. [NSE terms](https://betanseapi.nseindia.com/static/nse-terms-of-use)

## Schema and identities

- `companies.parquet` contains the company ID, authoritative issuer key, company name, country, sector, industry, reporting currency, website, source, and UTC audit timestamps. A company is created only when a verified issuer key is supplied. The creating source owns existing metadata and other sources can fill gaps. Company names and security ISINs do not identify corporate entities.
- `stock_master.parquet` contains the stock and company IDs, ticker, source symbol and listing ID, security name, market, exchange, MIC, ISIN, trading currency, instrument type, listing and delisting dates, active status, historical aliases, source, and UTC audit timestamps. A provider listing ID within its source and MIC or an ISIN within its MIC can link a ticker rename. A MIC and ticker match is used when stronger evidence is unavailable and there is no known conflict. Reuse that would collide with a historical alias requires review. IDs are stable within the persisted master, so retain the masters to preserve identity across rebuilds.
- Source currency is retained when provided. Market currency fills a missing listing currency on creation. Company reporting currency is independent and may be null. Provider symbols are source identifiers and have no implied compatibility with the existing historical price downloader.

A refresh prints JSON with total requested universe size and source-specific counts, optional metadata gaps, and errors. Each invalid or missing file is rejected independently. Other valid batches can still be published, and the CLI exits nonzero when any enabled source fails. Missing rows preserve existing records and status. This protects the inventory during incomplete refreshes but means active flags can be stale when no explicit delisting feed is available. The master is a current reference inventory and does not represent point-in-time universe membership.

Pipeline writers are serialized. Both Parquet files are staged and the previous pair can be recovered after a failed or interrupted publication. Coordinate direct readers with the refresh when they need a consistent view of both files. Repeating an identical refresh preserves IDs, timestamps, and Parquet outputs.

## Screening-input pilot

Run the three-listing sample from the repository root:

```powershell
.venv\Scripts\python.exe -m quantlab.data.screening_inputs
```

`--sample` accepts a CSV with `exchange_mic,ticker,yahoo_symbol`. The default covers Apple, Xetra SAP, and NSE Reliance. Yahoo symbols are explicit mappings and are checked against the provider's returned symbol, venue, instrument type and currency. Both research samples use NSE for India. BSE listings remain in the reference master, and the reviewed Reliance link remains available for samples that include both venues.

The command saves timestamped observations under `data/universe`. Each row includes the listing ID, currency, observed time, market cap, sector, history coverage, estimated liquidity, and missing fields or errors. A nonzero exit indicates partial or failed coverage, and the snapshot retains each attempted listing for diagnosis. Quote timestamps describe the provider's quote, and market-cap values are current observations. These snapshots are for current screening, with historical point-in-time screening requiring a separate data source.

Liquidity is the arithmetic mean of close times volume across the latest 20 completed daily rows in the listing's trading currency. For example, 19 sessions at 1,000 EUR and one at 3,000 EUR average 1,100 EUR. This estimates traded value from daily prices and volume. The window must contain 20 valid rows. Comparing to the USD liquidity threshold requires dated FX conversion.

## Screening rules

The provisional cap cutoffs are in `config/universe.yaml`, in each market's configured currency. Positive values below the mid-cap cutoff are small-cap. Values at either cutoff enter the higher band. For example, USD 2 billion is mid-cap and USD 10 billion is large-cap under the initial US settings. Missing, invalid, or currency-mismatched values receive no classification.

The five-year history rule requires the first valid observed session to fall on or before the calendar date five years prior to the last valid observed session. For a leap-day end date, the anniversary is February 28 when the target year has no leap day. This checks calendar span. Session completeness and freshness will need separate checks before selecting a universe.

## Research universe dry run

The expanded candidate file covers the US, Xetra, and NSE. Its symbols are research candidates and are screened after collection. Collect current inputs with the existing screening command, then supply the [ECB 90-day reference-rate XML](https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist-90d.xml) to the selection command.

```powershell
$stamp = (Get-Date).ToUniversalTime().ToString("yyyyMMddTHHmmssfffffff'Z'")
$candidates = "data/universe/screening_inputs_$stamp.parquet"
.venv\Scripts\python.exe -m quantlab.data.screening_inputs --sample config/screening_candidates.csv --output $candidates
.venv\Scripts\python.exe -m quantlab.data.universe_selection --candidates $candidates --fx-file data/external/screening_ecb_90d.xml
```

The input collector retains incomplete observations and returns exit code 1 when any listing has missing inputs. The selector can still use the remaining eligible listings. Review the requested, eligible, selected, and shortfall counts. Use `--output data/universe/universe_<date>.parquet` only when ready to save the selection. Existing output files are preserved. Saved snapshots include hashes of their source files and the selection report.

- Screening requires a verified active listing, cap in the configured market currency, sector, valid history span, history ending within ten calendar days of observation, and valid liquidity at or above the USD threshold.
- Convert the 20-session average once at the final session's ECB reference rate, or the latest earlier rate within seven calendar days. With 1.10 USD per EUR and 110 INR per EUR, the cross rate is 0.01 USD per INR, so an average of INR 800 million is about USD 8 million. This is a screening estimate from a single dated FX rate.
- Rank within each market and cap category by configured market-cap order, then by higher USD liquidity and stock ID. Apply the sector limit per market across all categories, in large-, mid-, then small-cap order. A zero quota selects nothing.
- Company IDs and explicitly reviewed links prevent selecting the same verified issuer twice. The included Reliance link checks the ISIN on both exchanges without modifying the company master. Unresolved listings remain eligible and their identity gaps are counted. The selector does not infer a duplicate from a ticker or company name.
