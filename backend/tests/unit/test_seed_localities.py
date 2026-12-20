from nadhinazar.adapters.memory_repo import InMemoryLocalityRepository, default_localities
from nadhinazar.seed_localities import seed_localities


def test_seed_localities_upserts_the_canonical_catalog() -> None:
    repository = InMemoryLocalityRepository(seed_defaults=False)

    count = seed_localities(repository, default_localities())

    assert count == 5
    assert [loc.locality_id for loc in repository.list_active()] == sorted(
        loc.locality_id for loc in default_localities()
    )
