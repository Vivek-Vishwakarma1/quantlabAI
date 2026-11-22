"""Application configuration."""

#APP_ENV = os.getenv("APP_ENV", "development")
#LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    app_name: str
    environment: str
    market: str
    data_provider: str
    initial_capital: float
    currency: str
    data_dir: Path


def get_settings() -> Settings:
    return Settings(
        app_name=os.getenv("APP_NAME", "QuantLab AI"),
        environment=os.getenv("ENVIRONMENT", "development"),
        market=os.getenv("MARKET", "US"),
        data_provider=os.getenv("DATA_PROVIDER", "yfinance"),
        initial_capital=float(
            os.getenv("INITIAL_CAPITAL", "10000")
        ),
        currency=os.getenv("CURRENCY", "EUR"),
        data_dir=BASE_DIR / "data",
    )
