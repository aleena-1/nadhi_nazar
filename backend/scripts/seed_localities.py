#!/usr/bin/env python3
"""Seed the canonical locality catalog into the configured DynamoDB table.

Run from backend/ after credentials, region, and the target account have been
verified:

    PYTHONPATH=src python scripts/seed_localities.py --table-name nadhinazar-localities-hackathon
"""

from __future__ import annotations

import argparse
import os

from nadhinazar.adapters.dynamodb_repo import DynamoDBLocalityRepository
from nadhinazar.adapters.memory_repo import default_localities
from nadhinazar.seed_localities import seed_localities


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--table-name",
        default=os.getenv("LOCALITIES_TABLE", "NadhiNazarLocalities"),
        help="DynamoDB locality table name (defaults to LOCALITIES_TABLE).",
    )
    args = parser.parse_args()

    repository = DynamoDBLocalityRepository(args.table_name)
    count = seed_localities(repository, default_localities())
    print(f"Seeded {count} localities into {args.table_name}.")


if __name__ == "__main__":
    main()
