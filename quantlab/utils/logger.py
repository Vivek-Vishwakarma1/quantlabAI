"""Logging configuration for QuantLabAI."""

import logging

from quantlab.config import get_settings


def get_logger(name: str = "quantlab") -> logging.Logger:
    """Return a logger configured according to application settings."""
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, get_settings().environment.upper(), logging.INFO))
    return logger
