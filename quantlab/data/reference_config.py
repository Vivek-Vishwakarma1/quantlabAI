"""Configuration for listing discovery and research universe requests."""

import math
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import pandas as pd
import pycountry
import pytz
import yaml

CAP_CATEGORIES = ("large_cap", "mid_cap", "small_cap")


@dataclass(frozen=True)
class SourceConfig:
    adapter: str
    file: str
    exchange: str


@dataclass(frozen=True)
class MarketConfig:
    enabled: bool
    currency: str
    timezone: str
    benchmark: str
    exchanges: dict[str, str]
    providers: tuple[SourceConfig, ...]


@dataclass(frozen=True)
class ReferenceConfig:
    base_currency: str
    markets: dict[str, MarketConfig]


@dataclass(frozen=True)
class CapitalizationBands:
    currency: str
    mid_cap_min: int
    large_cap_min: int

    def classify(self, market_cap: float | None, currency: str) -> str | None:
        """Return the matching band when the value is positive and in the configured currency."""
        if (
            currency != self.currency or type(market_cap) not in (int, float)
            or not math.isfinite(market_cap) or market_cap <= 0
        ):
            return None
        if market_cap >= self.large_cap_min:
            return "large_cap"
        if market_cap >= self.mid_cap_min:
            return "mid_cap"
        return "small_cap"


@dataclass(frozen=True)
class ScreeningRules:
    minimum_history_years: int = 5
    maximum_stocks_per_sector: int = 3
    minimum_daily_dollar_volume_usd: int = 5_000_000
    capitalization: dict[str, CapitalizationBands] = field(default_factory=dict)

    def has_minimum_history(self, history_start: date | None, history_end: date | None) -> bool:
        """Check the calendar span between the first and last observed sessions."""
        if history_start is None or history_end is None:
            return False
        cutoff = pd.Timestamp(history_end) - pd.DateOffset(years=self.minimum_history_years)
        return history_start <= cutoff.date()


@dataclass(frozen=True)
class UniverseConfig:
    name: str
    counts: dict[str, dict[str, int]]
    total_requested: int
    screening: ScreeningRules = field(default_factory=ScreeningRules)
    ranking_ascending: bool = False


def is_currency(value: object) -> bool:
    """Check for a recognized uppercase ISO 4217 currency code."""
    return (
        isinstance(value, str)
        and re.fullmatch("[A-Z]{3}", value) is not None
        and pycountry.currencies.get(alpha_3=value) is not None
    )


def _mapping(value: object, label: str) -> Mapping:
    if not isinstance(value, Mapping):
        raise ValueError(f"{label} must be a mapping")
    return value


def _read(config: Path | Mapping) -> Mapping:
    if isinstance(config, Mapping):
        return config
    with Path(config).open(encoding="utf-8-sig") as stream:
        return _mapping(yaml.safe_load(stream), str(config))


def load_market_config(config: Path | Mapping) -> ReferenceConfig:
    """Load and validate the markets and local source settings."""
    raw = _read(config)
    base_currency = raw.get("base_currency", "EUR")
    if not is_currency(base_currency):
        raise ValueError("Invalid base_currency")
    markets = {}
    all_mics = set()
    for code, entry in _mapping(raw.get("markets"), "markets").items():
        if not isinstance(code, str) or not re.fullmatch("[A-Z]{2}", code):
            raise ValueError(f"Invalid market code: {code}")
        entry = _mapping(entry, code)
        enabled = entry.get("enabled", True)
        currency = entry.get("currency")
        timezone = entry.get("timezone")
        benchmark = entry.get("benchmark")
        if type(enabled) is not bool or not is_currency(currency):
            raise ValueError(f"{code}: invalid enablement or currency")
        if not isinstance(timezone, str) or timezone not in pytz.all_timezones_set:
            raise ValueError(f"{code}: invalid time zone")
        if not isinstance(benchmark, str) or not benchmark.strip():
            raise ValueError(f"{code}: benchmark is required")
        exchanges = dict(_mapping(entry.get("exchanges"), f"{code} exchanges"))
        if not exchanges:
            raise ValueError(f"{code}: at least one exchange is required")
        for exchange, mic in exchanges.items():
            if (
                not isinstance(exchange, str) or not exchange.strip()
                or not isinstance(mic, str) or not re.fullmatch("[A-Z0-9]{4}", mic)
                or mic in all_mics
            ):
                raise ValueError(f"{code}: invalid or duplicate exchange MIC: {mic}")
            all_mics.add(mic)
        providers = entry.get("providers", [])
        if not isinstance(providers, list) or (enabled and not providers):
            raise ValueError(f"{code}: enabled markets require a provider list")
        sources = []
        for source in providers:
            source = _mapping(source, f"{code} provider")
            adapter, filename, exchange = (source.get(k) for k in ("adapter", "file", "exchange"))
            if (
                not all(isinstance(v, str) and v.strip() for v in (adapter, filename, exchange))
                or exchange not in exchanges
                or Path(filename).name != filename
                or any(char in filename for char in "/\\:")
                or filename in {".", ".."}
            ):
                raise ValueError(f"{code}: invalid provider settings")
            sources.append(SourceConfig(adapter, filename, exchange))
        if len({s.exchange for s in sources}) != len(sources):
            raise ValueError(f"{code}: configure at most one source per exchange")
        if enabled and {s.exchange for s in sources} != exchanges.keys():
            raise ValueError(f"{code}: configure one source for each enabled market exchange")
        markets[code] = MarketConfig(enabled, currency, timezone, benchmark, exchanges, tuple(sources))
    return ReferenceConfig(base_currency, markets)


def _screening_rules(raw: Mapping, markets: ReferenceConfig) -> ScreeningRules:
    defaults = ScreeningRules()
    limits = {}
    for key in ("minimum_history_years", "maximum_stocks_per_sector", "minimum_daily_dollar_volume_usd"):
        value = raw.get(key, getattr(defaults, key))
        if type(value) is not int or value < 1:
            raise ValueError(f"{key} must be a positive integer")
        limits[key] = value
    bands = {}
    for market, thresholds in _mapping(raw.get("capitalization", {}), "capitalization").items():
        if market not in markets.markets:
            raise ValueError(f"Unknown capitalization market: {market}")
        values = _mapping(thresholds, f"{market} capitalization")
        mid, large = values.get("mid_cap_min"), values.get("large_cap_min")
        if type(mid) is not int or type(large) is not int or not 0 < mid < large:
            raise ValueError(f"{market}: capitalization requires 0 < mid_cap_min < large_cap_min")
        bands[market] = CapitalizationBands(markets.markets[market].currency, mid, large)
    if "capitalization" in raw:
        missing = {code for code, market in markets.markets.items() if market.enabled} - bands.keys()
        if missing:
            raise ValueError(f"Missing capitalization bands: {', '.join(sorted(missing))}")
    return ScreeningRules(capitalization=bands, **limits)


def load_universe_config(config: Path | Mapping, markets: ReferenceConfig) -> UniverseConfig:
    """Validate requested counts and screening rules independently of listing discovery."""
    raw = _mapping(_read(config).get("universe"), "universe")
    name = raw.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Universe name is required")
    counts = {market: dict.fromkeys(CAP_CATEGORIES, 0) for market in markets.markets}
    for market, categories in _mapping(raw.get("markets", {}), "universe markets").items():
        if market not in counts:
            raise ValueError(f"Unknown universe market: {market}")
        for category, count in _mapping(categories, market).items():
            if category not in CAP_CATEGORIES or type(count) is not int or count < 0:
                raise ValueError(f"Invalid universe count: {market}/{category} = {count!r}")
            counts[market][category] = count
    total = sum(sum(request.values()) for code, request in counts.items() if markets.markets[code].enabled)
    screening = _screening_rules(_mapping(raw.get("screening", {}), "screening"), markets)
    ranking = _mapping(raw.get("ranking", {}), "ranking")
    ascending = ranking.get("ascending", False)
    if ranking.get("primary", "market_cap") != "market_cap" or type(ascending) is not bool:
        raise ValueError("Ranking requires market_cap and a boolean ascending setting")
    return UniverseConfig(name, counts, total, screening, ascending)
