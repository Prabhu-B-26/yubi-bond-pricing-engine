"""Domain exceptions for the bond pricing engine."""

from __future__ import annotations


class BondEngineError(Exception):
    """Base class for all engine errors."""


class ValidationError(BondEngineError):
    """Raised when input fails validation."""


class UnsupportedFeatureError(BondEngineError):
    """Raised when a requested feature is not supported."""


class ScheduleError(BondEngineError):
    """Raised for invalid coupon schedule inputs."""


class PricingError(BondEngineError):
    """Raised when pricing cannot be computed."""


class ConvergenceError(PricingError):
    """Raised when a numerical solver fails to converge."""


class MarketDataError(BondEngineError):
    """Raised for invalid yield-curve / market data."""


class DataLoadError(BondEngineError):
    """Raised when CSV/JSON data cannot be loaded or parsed."""
