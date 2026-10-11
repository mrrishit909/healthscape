"""Type-level separation of crude and age-adjusted prevalence.

They answer different questions (raw burden vs. age-standardised comparison) and must never be averaged, differenced,
correlated or ranked together. `Typed` carries the rate type with the values; every analytic that combines series calls
`assert_same_type`, the single entry point (same idea as project 05's `assert_same_basis`).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from pipelines.common import TYPES


class MixedRateTypeError(ValueError):
    """Raised when a computation would mix crude and age-adjusted prevalence."""


@dataclass(frozen=True)
class Typed:
    type: str
    values: np.ndarray

    def __post_init__(self):
        if self.type not in TYPES:
            raise MixedRateTypeError(f"unknown rate type {self.type!r}; expected one of {TYPES}")


def assert_same_type(*series: Typed) -> str:
    """Return the single rate type shared by the series; raise MixedRateTypeError otherwise."""
    kinds = {s.type for s in series}
    if len(kinds) != 1:
        raise MixedRateTypeError(f"cannot combine rate types {sorted(kinds)}: crude and age-adjusted are different quantities")
    return next(iter(kinds))
