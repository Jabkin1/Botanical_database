"""Replace the collection contents with the two supplied greenhouse tables.

Deletes all plants, seed harvests, and Index Seminum editions, then imports:

- Subtropical greenhouse 29_7_2022.xlsx (all rows: climate Subtropical)
- Tropical greenhouse_19_06_2025.xlsx (T/S mapped conservatively; accession
  numbers stored verbatim in the IPEN code column per the owner's decision)

Per instruction, the comments (notes) column is left empty for every row.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

from openpyxl import load_workbook


def text(value) -> str:
    if value is None:
        return ""
    return " ".join(str(value).replace("\xa0", " ").split()).strip()


def synonyms(value) -> str:
    cleaned = text(value)
    return "" if cleaned.casefold() == "x" else cleaned


def tropical_climate(value) -> str:
    value = text(value).casefold()
    if not value or value == "abaceda":
        return "Unknown"
    if "subtrop" in value:
        return "Subtropical"
    if "temperate" in value or "tepmerate" in value:
        return "Temperate"
    if "tropic" in value:
        return "Tropical"
    return "Unknown"


def fill_down(rows):
    family = ""
    for row in rows:
        family = text(row[0]) or family
        yield family, row


def parse_subtropical(path: Path) -> list[dict]:
    sheet = load_workbook(path, read_only=True, data_only=True)["List1"]
    records = []
    for row_number, (family, row) in enumerate(fill_down(sheet.iter_rows(min_row=2, values_only=True)), start=2):
        name = text(row[1])
        if not family or not name:
            continue
        records.append({
            "ipen": None,
            "family": family,
            "scientific_name": name,
            "synonyms": synonyms(row[3]),
            "origin": text(row[5]),
            "usecase": text(row[4]),
            "climate_zone": "Subtropical",
            "location": "Subtropical greenhouse",
            "row_number": row_number,
        })
    return records


def parse_tropical(path: Path) -> list[dict]:
    sheet = load_workbook(path, read_only=True, data_only=True)["List1"]
    records = []
    for row_number, (family, row) in enumerate(fill_down(sheet.iter_rows(min_row=2, values_only=True)), start=2):
        name = text(row[3])
        if not name:
            continue
        code = text(row[1])
        records.append({
            "ipen": code or None,
            "family": family,
            "scientific_name": name,
            "synonyms": synonyms(row[4]),
            "origin": "",
            "usecase": text(row[5]),
            "climate_zone": tropical_climate(row[2]),
            "location": "Tropical greenhouse",
            "row_number": row_number,
        })
    return records


def main() -> int:
    parser = argparse.ArgumentParser(description="Replace collection contents with the two greenhouse tables.")
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "garden_project.settings")
    import django

    django.setup()

    from django.db import transaction
    from django.utils import timezone
    from garden.models import Edition, EditionItem, Plant, SeedHarvest

    subtropical_path = args.source_dir / "Subtropical greenhouse 29_7_2022.xlsx"
    tropical_path = args.source_dir / "Tropical greenhouse_19_06_2025.xlsx"
    records = parse_subtropical(subtropical_path) + parse_tropical(tropical_path)

    existing_codes = [record["ipen"] for record in records if record["ipen"]]
    duplicates = {code for code in existing_codes if existing_codes.count(code) > 1}
    print(f"Parsed {len(records)} records (subtropical: {len([r for r in records if r['location'] == 'Subtropical greenhouse'])}, "
          f"tropical: {len([r for r in records if r['location'] == 'Tropical greenhouse'])})")
    print(f"Rows with accession code in IPEN column: {len(existing_codes)}; duplicates: {sorted(duplicates) or 'none'}")
    print(f"Climate zones: {dict((zone, sum(1 for r in records if r['climate_zone'] == zone)) for zone in sorted({r['climate_zone'] for r in records}))}")
    print(f"Pending IPEN (no code): {sum(1 for r in records if not r['ipen'])}")

    if args.dry_run:
        for record in records[:5]:
            print(" sample:", {key: record[key] for key in ("family", "scientific_name", "ipen", "climate_zone", "location")})
        return 0

    with transaction.atomic():
        deleted = {
            "edition_items": EditionItem.objects.all().delete()[0],
            "editions": Edition.objects.all().delete()[0],
            "seed_harvests": SeedHarvest.objects.all().delete()[0],
            "plants": Plant.objects.all().delete()[0],
        }
        print("Deleted:", deleted)
        timestamp = timezone.now()
        Plant.objects.bulk_create([
            Plant(ipen=record["ipen"], family=record["family"], scientific_name=record["scientific_name"],
                  synonyms=record["synonyms"], origin=record["origin"], usecase=record["usecase"],
                  climate_zone=record["climate_zone"], national_collection="unassigned", plant_count=None,
                  location=record["location"], comments="", created_at=timestamp, updated_at=timestamp)
            for record in records
        ])
    print(f"Imported {Plant.objects.count()} plants; comments left empty for all rows.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
