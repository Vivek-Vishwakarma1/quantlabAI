"""Registered adapters for local exchange listing exports."""

from .de_provider import read_xetra
from .in_provider import read_bse, read_nse
from .us_provider import read_nasdaq_listed, read_nasdaq_other

ADAPTERS = {
    "nasdaq_listed": read_nasdaq_listed,
    "nasdaq_other": read_nasdaq_other,
    "xetra": read_xetra,
    "nse": read_nse,
    "bse_csv": read_bse,
}
