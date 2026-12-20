"""Phase A tests for domain models, privacy hashing, and in-memory ports."""

from datetime import datetime, timezone

from nadhinazar.adapters.memory_repo import InMemoryLocalityRepository
from nadhinazar.domain.models import (
    CATEGORY_PATTERN_FAMILY,
    IncidentCategory,
    PatternFamily,
    build_dedup_key,
    hash_resident_identifier,
)


def test_resident_identifier_is_one_way_and_deterministic() -> None:
    raw = "resident-phone-9876543210"
    hashed_a = hash_resident_identifier(raw, "salt-1")
    hashed_b = hash_resident_identifier("  RESIDENT-PHONE-9876543210 ", "salt-1")
    hashed_other_salt = hash_resident_identifier(raw, "salt-2")

    assert hashed_a == hashed_b
    assert hashed_a != hashed_other_salt
    assert hashed_a.startswith("res_")
    assert "9876543210" not in hashed_a


def test_dedup_key_groups_same_window_bucket() -> None:
    t1 = datetime(2026, 12, 18, 6, 2, 0, tzinfo=timezone.utc)
    t2 = datetime(2026, 12, 18, 6, 11, 0, tzinfo=timezone.utc)
    t3 = datetime(2026, 12, 18, 6, 20, 0, tzinfo=timezone.utc)

    k1 = build_dedup_key("WARD-172#GANDHI-NAGAR-3M", IncidentCategory.TURBIDITY, "res_abc", t1, 15)
    k2 = build_dedup_key("WARD-172#GANDHI-NAGAR-3M", IncidentCategory.TURBIDITY, "res_abc", t2, 15)
    k3 = build_dedup_key("WARD-172#GANDHI-NAGAR-3M", IncidentCategory.TURBIDITY, "res_abc", t3, 15)

    assert k1 == k2
    assert k2 != k3


def test_related_category_pattern_families_cover_all_categories() -> None:
    assert CATEGORY_PATTERN_FAMILY[IncidentCategory.TURBIDITY] == PatternFamily.WATER_QUALITY
    assert CATEGORY_PATTERN_FAMILY[IncidentCategory.CONTAMINATION_ODOR] == PatternFamily.WATER_QUALITY
    assert CATEGORY_PATTERN_FAMILY[IncidentCategory.PRESSURE_DROP] == PatternFamily.DISTRIBUTION_DISRUPTION
    assert CATEGORY_PATTERN_FAMILY[IncidentCategory.SUPPLY_OUTAGE] == PatternFamily.DISTRIBUTION_DISRUPTION
    assert CATEGORY_PATTERN_FAMILY[IncidentCategory.PIPELINE_LEAK] == PatternFamily.DISTRIBUTION_DISRUPTION


def test_in_memory_localities_seeded() -> None:
    repo = InMemoryLocalityRepository()
    localities = repo.list_active()
    assert len(localities) >= 4
    assert repo.get_by_id("WARD-172#GANDHI-NAGAR-3M") is not None
