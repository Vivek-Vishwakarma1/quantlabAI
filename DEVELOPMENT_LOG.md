
# QuantLab AI — Development Log

## Approved research-universe snapshot

- Published `data/universe/universe_global_research_2026-12-02.parquet` after the updated quotas filled all 36 slots. Verified unique listing IDs, source provenance, and NSE-only coverage for India.
- Historical OHLCV ingestion for the selected listings is the next milestone. The existing US downloader still writes the legacy dataset.

## NSE-only candidate expansion

- Updated both screening samples to use NSE for India and expanded the main list to 117 active listings. BSE reference records and screening thresholds were preserved.
- The live collection verified all 117 mappings and produced complete inputs. The selector dry run filled 36 of 45 slots, up from 19. Only Xetra small-cap (five short) and NSE small-cap (four short) remain open.
- All three sampled Xetra small-caps fell below the USD 5 million liquidity floor. One of nine sampled NSE small-caps cleared the screening rules. No active universe snapshot was published.

## Expanded screening and universe selection

- Added a 25-listing candidate sample, ECB reference-rate conversion, a reviewed Reliance dual-listing link, and deterministic universe selection with an immutable Parquet output option.
- The live candidate snapshot flagged insufficient BSE Reliance coverage. The dry run selected 19 of 45 requested slots across the three markets, including all 15 large-cap slots. The configured rules were used as written.
- All 99 tests passed. A temporary snapshot round-tripped 19 unique stock IDs with source provenance and refused replacement. No active research-universe snapshot was published.

## Screening rules

- Added provisional capitalization bands in USD, EUR, and INR and a five-calendar-year history span check. Kept the existing quotas, USD liquidity floor, and sector limit.
- Verified cap boundaries, invalid thresholds, and leap-day history handling. All 97 tests passed.

## 2026-12-02 — Screening-input pilot

- Added `quantlab.data.screening_inputs` with a four-listing mapping sample, current market cap and sector, 20-session traded value, history coverage, and a timestamped Parquet output.
- Verified all four Yahoo symbol mappings live. Apple, Xetra SAP, and NSE Reliance returned complete inputs. Yahoo returned 12 completed history rows for BSE Reliance, so its 20-session liquidity is missing and the pilot correctly exited with status 1.
- Ran `python -B -m pytest tests -q -p no:cacheprovider`. All 95 tests passed. Market-specific capitalization thresholds, FX conversion, issuer deduplication, and universe selection remain open.

## 2026-11-28 — U1 local reference ingestion

- Added market and universe validation, listing adapters for five exchanges, and unified company and stock Parquet schemas.
- Persisted listing identities and aliases across refreshes. Unresolved issuer links remain nullable. Failed source batches preserve prior records, and an interrupted publication can restore both masters.
- Verified the CLI help and ran `python -B -m pytest tests -q -p no:cacheprovider`. All 93 tests passed.
- Source validation used synthetic local fixtures. Real exports were not imported. BSE uses the documented local CSV layout pending verification of native export headers.

## Previous Development Session

### Active Phase

Frontend Phase 2 — Knowledge Hub

### Current Objective

Verify and complete the Knowledge Hub implementation.

### Known Issues

- Latest risk experiment results not verified.
- Overview still emits Streamlit width deprecation warnings.

### Completed Tasks

2026-11-28. Connected the five Knowledge Hub categories and calculators to the sidebar, repaired Strategy Library navigation, and verified all five strategy notes.

### Files Modified

`app.py`, both documentation views, the position-sizing note, the roadmap, and `tests/test_frontend.py`.

### Tests Executed

`python -B -m pytest tests -q -p no:cacheprovider` passed all 75 tests. The running Streamlit app also passed a smoke check for Strategy Library navigation and its download button.

### Architectural Decisions

Use the existing docs root and one Markdown reader for every category. Keep the old Strategy Library render function as a compatibility wrapper. Reuse the risk helpers in the educational calculators.

### Financial Concepts Learned

The position-sizing example shows how estimated net proceeds at the stop determine planned risk. An overnight gap can increase the realized loss.

### Blockers and Limitations

Backtest date bounds, experiment reconciliation, and dataset status belong to the next milestone.

### Next Approved Task

Update after reviewing each development milestone.
