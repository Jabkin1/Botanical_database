"""Load the supplied collection workbooks and Index Seminum examples into SQLite.

The source spreadsheets do not contain BGCI IPEN codes. Imported accessions
therefore retain a NULL IPEN field until a garden code and transfer condition
have been checked by an administrator.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from docx import Document
from openpyxl import load_workbook
from pypdf import PdfReader


def text(value) -> str:
    if value is None:
        return ""
    return " ".join(str(value).replace("\xa0", " ").split()).strip()


def comments_for(source: str, sheet: str, row_number: int, *notes: str) -> str:
    parts = [f"Imported from {source} · {sheet} · row {row_number}"]
    parts.extend(note for note in notes if note)
    return " | ".join(parts)


def count_value(value):
    if value is None or text(value) == "":
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number < 0 or not number.is_integer():
        return None
    return int(number)


def climate_zone(value) -> str:
    value = text(value).casefold()
    if not value:
        return "Unknown"
    if value in {"t/s", "tropical/subtropical", "tropical / subtropical"}:
        return "Unknown"
    if value == "s" or "subtropic" in value:
        return "Subtropical"
    if value == "t" or "tropic" in value:
        return "Tropical"
    if "temperate" in value:
        return "Temperate"
    if "mediterranean" in value:
        return "Mediterranean"
    if "alpine" in value:
        return "Alpine"
    if "aquatic" in value:
        return "Aquatic"
    if "desert" in value:
        return "Desert"
    return "Other"


def row_record(source: str, sheet: str, row_number: int, *, family: str, scientific_name: str,
               synonyms="", origin="", usecase="", climate="", count=None, location="", notes="") -> dict | None:
    family = text(family)
    scientific_name = text(scientific_name)
    if not family or not scientific_name:
        return None
    return {
        "ipen": None,
        "family": family,
        "scientific_name": scientific_name,
        "synonyms": text(synonyms),
        "origin": text(origin),
        "usecase": text(usecase),
        "climate_zone": climate_zone(climate),
        "plant_count": count_value(count),
        "location": text(location),
        "comments": comments_for(source, sheet, row_number, text(notes)),
    }


def find_source(directory: Path, pattern: str) -> Path:
    matches = sorted(directory.glob(pattern))
    if not matches:
        raise FileNotFoundError(f"Example workbook not found: {pattern}")
    if len(matches) > 1:
        raise RuntimeError(f"More than one workbook matches {pattern}: {matches}")
    return matches[0]


def read_workbook_records(directory: Path) -> list[tuple[str, list[dict]]]:
    result: list[tuple[str, list[dict]]] = []

    # This sheet most closely matches structure_table.ods and has a complete
    # botanical family/name/synonym/use/origin/count layout.
    path = find_source(directory, "Stolový skleník*.xlsx")
    book = load_workbook(path, read_only=True, data_only=True)
    sheet = book["List1"]
    records = []
    family = ""
    for row_number, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
        values = list(row) + [None] * max(0, 9 - len(row))
        family = text(values[0]) or family
        name = text(values[3])
        extra = []
        if text(values[1]):
            extra.append(f"Florius accession: {text(values[1])}")
        if text(values[2]):
            extra.append(f"Source climate: {text(values[2])}")
        if text(values[7]):
            extra.append(f"Source note: {text(values[7])}")
        record = row_record(path.name, sheet.title, row_number, family=family, scientific_name=name,
                            synonyms=values[4], usecase=values[5], origin=values[6], climate=values[2],
                            count=values[8], location="Table greenhouse", notes="; ".join(extra))
        if record:
            records.append(record)
    book.close()
    result.append(("table-greenhouse", records))

    path = find_source(directory, "Tropical greenhouse*.xlsx")
    book = load_workbook(path, read_only=True, data_only=True)
    sheet = book["List1"]
    records = []
    family = ""
    for row_number, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
        values = list(row) + [None] * max(0, 7 - len(row))
        family = text(values[0]) or family
        accession = text(values[1])
        notes = [f"Source climate: {text(values[2])}" if text(values[2]) else ""]
        if accession:
            notes.append(f"Florius accession: {accession}")
        record = row_record(path.name, sheet.title, row_number, family=family, scientific_name=values[3],
                            synonyms=values[4], usecase=values[5], origin=values[6], climate=values[2],
                            location="Tropical greenhouse", notes="; ".join(notes))
        if record:
            records.append(record)
    book.close()
    result.append(("tropical-greenhouse", records))

    path = find_source(directory, "Subtropical greenhouse*.xlsx")
    book = load_workbook(path, read_only=True, data_only=True)
    sheet = book["List1"]
    records = []
    family = ""
    for row_number, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
        values = list(row) + [None] * max(0, 6 - len(row))
        family = text(values[0]) or family
        credibility = text(values[2])
        record = row_record(path.name, sheet.title, row_number, family=family, scientific_name=values[1],
                            synonyms=values[3], usecase=values[4], origin=values[5], climate="subtropical",
                            location="Subtropical greenhouse",
                            notes=f"Source credibility: {credibility}" if credibility else "")
        if record:
            records.append(record)
    book.close()
    result.append(("subtropical-greenhouse", records))

    path = find_source(directory, "Medicinal_plants*.xlsx")
    book = load_workbook(path, read_only=True, data_only=True)
    sheet = book["Podle čeledi nový"]
    records = []
    family = ""
    for row_number, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
        values = list(row) + [None] * max(0, 8 - len(row))
        family = text(values[1]) or family
        notes = []
        if text(values[2]):
            notes.append(f"Florius accession: {text(values[2])}")
        if text(values[6]):
            notes.append(f"Donor: {text(values[6])}")
        if text(values[7]):
            notes.append(f"Source note: {text(values[7])}")
        record = row_record(path.name, sheet.title, row_number, family=family, scientific_name=values[3],
                            synonyms=values[4], origin=values[5], usecase="Medicinal plant",
                            location=text(values[0]) or "Medicinal plant collection", notes="; ".join(notes))
        if record:
            records.append(record)
    book.close()
    result.append(("medicinal-collection", records))

    path = find_source(directory, "*chilli*.xlsx")
    book = load_workbook(path, read_only=False, data_only=True)
    sheet = book["List1"]
    records = []
    for row_number in range(9, sheet.max_row + 1):
        genus = text(sheet.cell(row_number, 1).value)
        qualifier = text(sheet.cell(row_number, 2).value)
        name = " ".join(part for part in (genus, qualifier) if part)
        notes = text(sheet.cell(row_number, 4).value)
        record = row_record(path.name, sheet.title, row_number, family="Solanaceae", scientific_name=name,
                            origin=sheet.cell(row_number, 3).value, usecase="Food crop; Capsicum collection",
                            location="Chilli collection", notes=notes)
        if record:
            records.append(record)
    book.close()
    result.append(("chilli-collection", records))
    return result


def is_family_heading(value: str) -> bool:
    value = text(value)
    return bool(re.fullmatch(r"[A-Z][A-Za-z-]*(?:aceae|acea)", value))


def parse_2025_pdf(path: Path) -> list[dict]:
    reader = PdfReader(str(path))
    current_family = ""
    current_name: str | None = None
    entries = []

    def save_current():
        nonlocal current_name
        if current_name and current_family:
            entries.append({"family": current_family, "scientific_name": " ".join(current_name.split())})
        current_name = None

    for page in reader.pages[2:26]:
        for raw_line in (page.extract_text() or "").splitlines():
            line = text(raw_line)
            if not line or re.fullmatch(r"\d+", line) or line.upper().startswith("INDEX SEMINUM"):
                continue
            numbered = re.match(r"^\s*\d+\.\s*(.*)$", raw_line)
            if numbered:
                save_current()
                current_name = text(numbered.group(1))
            elif is_family_heading(line):
                save_current()
                current_family = line
            elif current_name:
                current_name += " " + line
    save_current()
    return entries


def parse_2026_docx(path: Path) -> list[dict]:
    document = Document(str(path))
    current_family = "Acanthaceae"
    entries = []
    if not document.tables:
        return entries
    for row in document.tables[0].rows:
        lines = row.cells[0].text.splitlines()
        for raw_line in lines:
            line = text(raw_line)
            if not line:
                continue
            if is_family_heading(line):
                current_family = line
            elif current_family and not line.upper().startswith("INDEX SEMINUM"):
                entries.append({"family": current_family, "scientific_name": line})
    return entries


def read_historical_indexes(directory: Path) -> list[tuple[str, int, list[dict]]]:
    pdf = find_source(directory, "INDEX SEMINUM 2025.pdf")
    docx = find_source(directory, "INDEX SEMINUM 2026*.docx")
    return [("index-seminum-2025-example", 2025, parse_2025_pdf(pdf)),
            ("index-seminum-2026-example", 2026, parse_2026_docx(docx))]


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def record_batch(key: str, path: Path, row_count: int) -> bool:
    from garden.models import ImportBatch
    from django.utils import timezone

    checksum = digest(path)
    existing = ImportBatch.objects.filter(pk=key).first()
    if existing:
        if existing.sha256 == checksum:
            return False
        raise RuntimeError(f"{key} was imported from a different file version; import into a fresh database to avoid duplicate records.")
    ImportBatch.objects.create(source_key=key, sha256=checksum, row_count=row_count, imported_at=timezone.now())
    return True


def import_workbooks(directory: Path, sources: list[tuple[str, list[dict]]]) -> int:
    from django.db import transaction
    from django.utils import timezone
    from garden.models import Plant

    total = 0
    for source_key, records in sources:
        source_name = next((record["comments"].split(" · ")[0].removeprefix("Imported from ") for record in records), "")
        source_path = directory / source_name
        if not source_path.exists():
            raise FileNotFoundError(source_path)
        with transaction.atomic():
            if not record_batch(source_key, source_path, len(records)):
                print(f"Already imported: {source_key} ({len(records)} rows), skipped")
                continue
            timestamp = timezone.now()
            Plant.objects.bulk_create([
                Plant(ipen=r["ipen"], family=r["family"], scientific_name=r["scientific_name"], synonyms=r["synonyms"],
                      origin=r["origin"], usecase=r["usecase"], climate_zone=r["climate_zone"], plant_count=r["plant_count"],
                      location=r["location"], comments=r["comments"], created_at=timestamp, updated_at=timestamp)
                for r in records
            ])
        total += len(records)
        print(f"Imported {source_key}: {len(records)} accessions (IPEN left pending for BGCI code review)")
    return total


def import_indexes(directory: Path, indexes: list[tuple[str, int, list[dict]]]) -> int:
    from django.db import transaction
    from django.db.models import Max
    from django.utils import timezone
    from garden.models import Edition, EditionItem, ImportBatch
    from garden.services import get_profile

    total = 0
    for source_key, year, records in indexes:
        source_path = find_source(directory, "INDEX SEMINUM 2025.pdf" if year == 2025 else "INDEX SEMINUM 2026*.docx")
        with transaction.atomic():
            if not record_batch(source_key, source_path, len(records)):
                print(f"Already imported: {source_key} ({len(records)} entries), skipped")
                continue
            number = (Edition.objects.filter(year=year).aggregate(value=Max("edition_number"))["value"] or 0) + 1
            edition = Edition.objects.create(
                year=year, edition_number=number,
                title=f"INDEX SEMINUM {year} (source archive)",
                profile_json=json.dumps(get_profile(), ensure_ascii=False),
                created_by_id=None, created_at=timezone.now(),
            )
            EditionItem.objects.bulk_create([
                EditionItem(edition=edition, source_harvest_id=None, sequence_no=sequence,
                            ipen=None, family=entry["family"], scientific_name=entry["scientific_name"],
                            synonyms="", quantity="", unit="")
                for sequence, entry in enumerate(records, 1)
            ])
        total += len(records)
        print(f"Imported {source_key}: {len(records)} archived seed-list entries")
    return total


def main() -> int:
    parser = argparse.ArgumentParser(description="Import the supplied botanic garden workbooks and historical Index Seminum examples.")
    parser.add_argument("--source-dir", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--data-dir", type=Path, default=Path(os.environ.get("DATA_DIR", Path(__file__).resolve().parent / "data")))
    parser.add_argument("--dry-run", action="store_true", help="Parse and count source records without writing to SQLite")
    args = parser.parse_args()
    directory = args.source_dir.resolve()
    data_dir = args.data_dir.resolve()
    sources = read_workbook_records(directory)
    indexes = read_historical_indexes(directory)
    print("Collection workbook rows:")
    for key, rows in sources:
        print(f"  {key}: {len(rows)}")
    print("Historical index rows:")
    for key, year, rows in indexes:
        print(f"  {key} ({year}): {len(rows)}")
    if args.dry_run:
        return 0

    data_dir.mkdir(parents=True, exist_ok=True)
    os.environ["DATA_DIR"] = str(data_dir)
    os.environ["DATABASE_PATH"] = str(data_dir / "botanical_garden.sqlite3")
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "garden_project.settings")
    import django
    django.setup()
    from django.core.management import call_command

    call_command("migrate", interactive=False, verbosity=0, fake_initial=True)
    imported = import_workbooks(directory, sources)
    archived = import_indexes(directory, indexes)
    print(f"Done: {imported} collection rows and {archived} historical Index Seminum entries imported.")
    print("Imported workbook rows have no IPEN code yet; enter the assigned BGCI garden code, then review origin and transfer restrictions before generating codes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
