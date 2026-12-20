"""Idempotent locality seeding shared by deployment tooling and tests."""

from __future__ import annotations

from collections.abc import Iterable

from .domain.models import Locality
from .ports.repositories import LocalityRepository


def seed_localities(
    repository: LocalityRepository,
    localities: Iterable[Locality],
) -> int:
    """Upsert localities and return the number of records written."""
    seeded = 0
    for locality in localities:
        repository.upsert(locality)
        seeded += 1
    return seeded
