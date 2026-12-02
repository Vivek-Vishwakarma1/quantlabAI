import json
import shutil

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from quantlab.data import reference_storage
from quantlab.data.reference_pipeline import main, run_reference_pipeline
from quantlab.data.reference_storage import read_master

BSE_HEADER = "ticker,instrument_type,provider_listing_id,isin,company_name,is_active,issuer_key\n"
BSE_ROW = "SAME,equity,000123,INE123A01016,Issuer One,true,fixture:issuer\n"


@pytest.fixture
def exports(tmp_path):
    source = tmp_path / "input"
    source.mkdir()
    (source / "nasdaqlisted.txt").write_text(
        "Symbol|Security Name|Test Issue|ETF|NextShares\n"
        "SAME|Nasdaq Name|N|N|N\nTEST|Test Issue|Y|N|N\n"
        "File Creation Time: 1128202612:00||||\n",
        encoding="utf-8",
    )
    (source / "otherlisted.txt").write_text(
        "ACT Symbol|Security Name|Exchange|ETF|Test Issue\n"
        "SAME|NYSE Name|N|N|N\nNO|Not NYSE|A|N|N\n"
        "File Creation Time: 1128202612:00||||\n",
        encoding="utf-8",
    )
    (source / "t7-xetr-allTradableInstruments.csv").write_text(
        "Market:;XETR\nDate Last Update:;28.11.2026\n"
        "Mnemonic;ISIN;Instrument Type;MIC Code;Currency;Instrument ID;Instrument Status\n"
        "SAME;DE0000000001;CS;XETR;CHF;123;Active\n"
        "FUND;DE0000000002;ETF;XETR;EUR;456;Active\n",
        encoding="utf-8",
    )
    (source / "EQUITY_L.csv").write_text(
        "SYMBOL, NAME OF COMPANY, SERIES, DATE OF LISTING, ISIN NUMBER\n"
        "SAME, Issuer One, EQ, 16-Nov-2020, INE123A01016\n",
        encoding="utf-8",
    )
    (source / "bse_equity.csv").write_text(BSE_HEADER + BSE_ROW * 2, encoding="utf-8")
    crosswalk = tmp_path / "issuer.csv"
    crosswalk.write_text("exchange_mic,ticker,issuer_key\nXNSE,SAME,fixture:issuer\n", encoding="utf-8")
    return source, tmp_path / "reference", crosswalk


def test_first_refresh_and_idempotence(exports):
    source, output, crosswalk = exports
    output.mkdir()
    for name in reference_storage.SCHEMAS:
        pq.write_table(pa.table({}), output / name)
    report = run_reference_pipeline(source, output, issuer_crosswalk=crosswalk)
    assert (report.failed, report.listings, report.companies) == (False, 5, 1)
    xetra = next(item for item in report.sources if item.exchange == "XETRA")
    assert (xetra.published_at, xetra.filtered) == ("28.11.2026", 1)
    assert report.sources[-1].duplicates == 1
    stocks = read_master(output, "stock_master.parquet")
    assert {row["ticker"] for row in stocks} == {"SAME"}
    assert len({row["stock_id"] for row in stocks}) == 5
    assert len({row["company_id"] for row in stocks if row["market"] == "IN"}) == 1
    assert all(row["company_id"] is None for row in stocks if row["market"] != "IN")
    assert next(row for row in stocks if row["exchange"] == "XETRA")["trading_currency"] == "CHF"
    assert read_master(output, "companies.parquet")[0]["reporting_currency"] is None
    before = {name: ((output / name).read_bytes(), (output / name).stat().st_mtime_ns)
              for name in reference_storage.SCHEMAS}
    rerun = run_reference_pipeline(source, output, issuer_crosswalk=crosswalk)
    assert not rerun.failed
    assert sum(item.unchanged for item in rerun.sources) == 5
    for name, (data, mtime) in before.items():
        assert (output / name).read_bytes() == data
        assert (output / name).stat().st_mtime_ns == mtime


def test_rename_delisting_and_partial_refresh(exports):
    source, output, crosswalk = exports
    run_reference_pipeline(source, output, issuer_crosswalk=crosswalk)
    before = {row["exchange"]: row for row in read_master(output, "stock_master.parquet")}
    bse = source / "bse_equity.csv"
    bse.write_text(BSE_HEADER + BSE_ROW.replace("SAME,", "NEW,").replace(",true,", ",false,"), encoding="utf-8")
    (source / "otherlisted.txt").unlink()
    report = run_reference_pipeline(source, output, issuer_crosswalk=crosswalk)
    assert report.failed
    assert report.sources[-1].updated == 1
    after = {row["exchange"]: row for row in read_master(output, "stock_master.parquet")}
    assert after["NYSE"] == before["NYSE"]
    assert after["BSE"]["stock_id"] == before["BSE"]["stock_id"]
    assert after["BSE"]["ticker"] == "NEW"
    assert ["ticker", "XBOM", "SAME"] in after["BSE"]["identity_aliases"]
    assert after["BSE"]["is_active"] is False

    bse.write_text(BSE_HEADER + BSE_ROW.replace("SAME,", "DIFFERENT,").replace("000123", "222")
                   .replace("INE123A01016", "INE123A01024"), encoding="utf-8")
    run_reference_pipeline(source, output, issuer_crosswalk=crosswalk)
    stocks = read_master(output, "stock_master.parquet")
    assert next(row for row in stocks if row["ticker"] == "NEW")["is_active"] is False
    assert len(stocks) == 6


def test_conflicting_batch_rolls_back_and_cli_reports_failure(exports, capsys):
    source, output, crosswalk = exports
    run_reference_pipeline(source, output, issuer_crosswalk=crosswalk)
    before = (output / "stock_master.parquet").read_bytes()
    bse = source / "bse_equity.csv"
    new = BSE_ROW.replace("SAME,", "ANOTHER,").replace("000123", "456").replace("INE123A01016", "INE123A01024")
    conflict = BSE_ROW.replace("INE123A01016", "INE123A01032")
    bse.write_text(BSE_HEADER + new + conflict, encoding="utf-8")
    assert main(["--input-dir", str(source), "--output-dir", str(output),
                 "--issuer-crosswalk", str(crosswalk)]) == 1
    report = json.loads(capsys.readouterr().out)
    assert "Conflicting isin" in report["sources"][-1]["error"]
    assert report["sources"][-1]["inserted"] == 0
    assert (output / "stock_master.parquet").read_bytes() == before


def test_commit_failure_restores_both_files(exports, monkeypatch):
    source, output, crosswalk = exports
    run_reference_pipeline(source, output, issuer_crosswalk=crosswalk)
    before = {name: (output / name).read_bytes() for name in reference_storage.SCHEMAS}
    bse = source / "bse_equity.csv"
    bse.write_text(BSE_HEADER + BSE_ROW.replace("true", "false"), encoding="utf-8")
    replace = reference_storage._replace

    def fail_second_file(staged, target):
        if staged.name == "stage-stock_master.parquet":
            raise OSError("simulated replacement failure")
        replace(staged, target)

    monkeypatch.setattr(reference_storage, "_replace", fail_second_file)
    with pytest.raises(OSError, match="simulated replacement failure"):
        run_reference_pipeline(source, output, issuer_crosswalk=crosswalk)
    assert not (output / ".reference-transaction").exists()
    assert {name: (output / name).read_bytes() for name in before} == before


def test_empty_refresh_preserves_existing_files(exports):
    source, output, crosswalk = exports
    run_reference_pipeline(source, output, issuer_crosswalk=crosswalk)
    before = (output / "stock_master.parquet").read_bytes()
    for path in source.iterdir():
        path.write_text("", encoding="utf-8")
    report = run_reference_pipeline(source, output, issuer_crosswalk=crosswalk)
    assert report.failed
    assert all(item.error for item in report.sources)
    assert (output / "stock_master.parquet").read_bytes() == before


def test_interrupted_publication_recovers_before_reading(exports):
    source, output, crosswalk = exports
    run_reference_pipeline(source, output)
    before = {name: (output / name).read_bytes() for name in reference_storage.SCHEMAS}
    work = output / ".reference-transaction"
    work.mkdir()
    for name in before:
        shutil.copyfile(output / name, work / f"backup-{name}")
    (work / "pending").write_text("\n".join(before), encoding="ascii")
    (output / "companies.parquet").write_bytes(b"interrupted replacement")
    report = run_reference_pipeline(source, output)
    assert not report.failed
    assert not work.exists()
    assert {name: (output / name).read_bytes() for name in before} == before

    old_nse = next(row for row in read_master(output, "stock_master.parquet") if row["exchange"] == "NSE")
    assert old_nse["company_id"] is None
    report = run_reference_pipeline(source, output, issuer_crosswalk=crosswalk)
    assert not report.failed
    new_nse = next(row for row in read_master(output, "stock_master.parquet") if row["exchange"] == "NSE")
    assert new_nse["company_id"] is not None
    assert new_nse["stock_id"] == old_nse["stock_id"]
