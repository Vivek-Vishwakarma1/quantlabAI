from pathlib import Path

from streamlit.testing.v1 import AppTest

from frontend.views import knowledge_hub


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def open_app(monkeypatch, data_dir):
    monkeypatch.setattr("frontend.data_loader.DATA_DIR", data_dir)
    return AppTest.from_file(str(APP_PATH)).run()


def test_knowledge_hub_navigation_and_strategy_notes(monkeypatch, tmp_path):
    app = open_app(monkeypatch, tmp_path)
    for category, folder in knowledge_hub.CATEGORIES.items():
        app.sidebar.radio[0].set_value(category).run()
        assert not app.exception
        assert category in [title.value for title in app.title]
        paths = sorted((knowledge_hub.DOCS_DIR / folder).glob("*.md"))
        assert len(app.selectbox[0].options) == len(paths)
        if category == "Strategy Library":
            assert len(paths) == 5
            for index, path in enumerate(paths):
                app.selectbox[0].select_index(index).run()
                assert not app.exception
                assert app.markdown[-1].value == path.read_text(encoding="utf-8-sig").strip()
                assert app.get("download_button")


def test_note_search_and_invalid_files(monkeypatch, tmp_path):
    folder = tmp_path / "strategies"
    folder.mkdir()
    (folder / "sample.md").write_text("\n# Example\n\nGap risk", encoding="utf-8")
    (folder / "plain.md").write_text("A note without a heading", encoding="utf-8")
    (folder / "empty.md").touch()
    (folder / "invalid.md").write_bytes(bytes([255]))
    monkeypatch.setattr(knowledge_hub, "DOCS_DIR", tmp_path)
    app = open_app(monkeypatch, tmp_path)
    app.sidebar.radio[0].set_value("Strategy Library").run()
    assert app.selectbox[0].options == ["plain", "Example"]
    assert len(app.warning) == 2
    app.text_input[0].set_value(" GAP RISK ").run()
    assert app.selectbox[0].options == ["Example"]
    app.text_input[0].set_value("unmatched").run()
    assert app.info[0].value == "No matching notes."
    assert not app.exception


def test_calculator_examples(monkeypatch, tmp_path):
    app = open_app(monkeypatch, tmp_path)
    app.sidebar.radio[0].set_value("Interactive Financial Calculators").run()
    for topic in app.selectbox[0].options:
        app.selectbox[0].select(topic).run()
        assert not app.exception

    app.selectbox[0].select("RSI & MACD").run()
    app.number_input[0].set_value(0.0)
    app.number_input[1].set_value(0.0).run()
    assert app.metric[0].value == "50.00"

    app.selectbox[0].select("Historical VaR & CVaR").run()
    app.text_input[0].set_value("-10,-4,0,2,5").run()
    assert [metric.value for metric in app.metric] == ["8.80%", "10.00%"]
    app.text_input[0].set_value("nan,2").run()
    assert app.error

    app.selectbox[0].select("Sharpe & Sortino").run()
    app.text_input[0].set_value("1,1").run()
    assert [metric.value for metric in app.metric] == ["Undefined", "Undefined"]
