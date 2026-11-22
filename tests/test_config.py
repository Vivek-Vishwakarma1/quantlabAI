
from quantlab.config import get_settings


def test_application_name():
    settings = get_settings()

    assert settings.app_name == "QuantLab AI"


def test_market_configuration():
    settings = get_settings()

    assert settings.market == "US"


def test_initial_capital():
    settings = get_settings()

    assert settings.initial_capital > 0


def test_currency():
    settings = get_settings()

    assert settings.currency == "EUR"


def test_data_directory():
    settings = get_settings()

    assert settings.data_dir.exists()
