"""Service layer for demand-elasticity analytics."""

from __future__ import annotations

from typing import Sequence

from bond_engine.analytics.elasticity import (
    DemandObservation,
    ElasticityResult,
    estimate_elasticity,
)
from bond_engine.domain.exceptions import ValidationError


def elasticity_report(
    observations: Sequence[DemandObservation],
    method: str = "auto",
) -> ElasticityResult:
    """Estimate price elasticity of demand from (price, quantity) pairs."""
    if not observations:
        raise ValidationError("at least one observation is required")
    return estimate_elasticity(observations, method=method)
