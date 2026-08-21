#!/usr/bin/env python3
"""
Step 5: Generate authority and mapping files for PostgreSQL.
Reads curated CSVs from 06_curated/, deduplicates by external ID,
and writes load-ready CSVs to data/authority.
Run: python scripts/05_generate_load_files.py
"""

import csv
import sys
from pathlib import Path
from collections import defaultdict

# ===== Configuration =====
INPUT_DIR = Path("data/data_preparation/06_curated")
OUTPUT_DIR = Path("data/authority")

AUTHORS_INPUT = INPUT_DIR / "authors_final.csv"
PLACES_INPUT = INPUT_DIR / "places_final.csv"

AUTHORS_AUTHORITY_OUT = OUTPUT_DIR / "authors_authority.csv"
AUTHORS_MAPPING_OUT = OUTPUT_DIR / "authors_mapping.csv"
PLACES_AUTHORITY_OUT = OUTPUT_DIR / "places_authority.csv"
PLACES_MAPPING_OUT = OUTPUT_DIR / "places_mapping.csv"


start_id   = 0


def ensure_directories():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def read_curated_csv(filepath):
    """Read the curated CSV and return a list of dicts."""
    rows = []
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows


def build_authority_and_mapping(rows, id_column, label_column, entity_type, extra_fields=None):
    """
    Build authority and mapping from curated rows.

    Args:
        rows: list of dicts from curated CSV
        id_column: name of the external ID column (e.g., 'candidate_id')
        label_column: name of the preferred label column (e.g., 'candidate_label')
        entity_type: 'author' or 'place' – determines mapping key name
        extra_fields: list of other column names to keep in authority

    Returns:
        authority_records: list of dicts with local 'id' and other fields
        mapping_records: list of dicts with 'raw_string' and '{entity}_id'
    """
    # Group rows by external ID; if missing, treat each raw_string as its own group
    groups = defaultdict(list)
    for row in rows:
        ext_id = row.get(id_column, '').strip()
        if not ext_id:
            # Use the raw_string as a unique key for unmatched entries
            key = f"UNMATCHED_{row['raw_string']}"
        else:
            key = ext_id
        groups[key].append(row)

    sorted_keys = sorted(groups.keys())

    authority_records = []
    mapping_records = []
    local_id = start_id + 1
    mapping_key = f"{entity_type}_id"   # 'author_id' or 'place_id'

    for key in sorted_keys:
        group_rows = groups[key]
        first_row = group_rows[0]

        # Build authority record
        auth = {"id": local_id}

        # External ID
        ext_id = first_row.get(id_column, '').strip()
        auth["wikidata_id"] = ext_id if ext_id else None

        # Preferred label
        auth["preferred_name_en"] = first_row.get(label_column, '').strip()
        if not auth["preferred_name_en"]:
            auth["preferred_name_en"] = first_row.get('norm_string', '') or first_row.get('raw_string', '')

        # Add extra fields (e.g., viaf_id, geonames_id)
        if extra_fields:
            for field in extra_fields:
                auth[field] = first_row.get(field, '').strip() or None

        authority_records.append(auth)

        # Create mapping for every raw string in this group
        for row in group_rows:
            mapping = {
                "raw_string": row.get('raw_string', '').strip(),
                mapping_key: local_id
            }
            mapping_records.append(mapping)

        local_id += 1

    return authority_records, mapping_records


def write_csv(filepath, records, fieldnames):
    """Write a list of dicts to a CSV file."""
    if not records:
        print(f"Warning: No records to write to {filepath}")
        return
    with open(filepath, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)
    print(f"  Wrote {len(records)} rows to {filepath}")


def main():
    ensure_directories()

    # ---- Process Authors ----
    print("\n=== Processing Authors ===")
    if not AUTHORS_INPUT.exists():
        print(f"Error: {AUTHORS_INPUT} not found. Run Step 4 first.")
        sys.exit(1)

    author_rows = read_curated_csv(AUTHORS_INPUT)
    print(f"Read {len(author_rows)} curated author rows.")

    auth_records, map_records = build_authority_and_mapping(
        author_rows,
        id_column="candidate_id",
        label_column="candidate_label",
        entity_type="author",
        extra_fields=["viaf_id", "isni", "orcid"]
    )

    write_csv(AUTHORS_AUTHORITY_OUT, auth_records,
              fieldnames=["id", "wikidata_id", "viaf_id", "isni", "orcid", "preferred_name_en"])
    write_csv(AUTHORS_MAPPING_OUT, map_records,
              fieldnames=["raw_string", "author_id"])

    # ---- Process Places ----
    print("\n=== Processing Places ===")
    if not PLACES_INPUT.exists():
        print(f"Error: {PLACES_INPUT} not found. Run Step 4 first.")
        sys.exit(1)

    place_rows = read_curated_csv(PLACES_INPUT)
    print(f"Read {len(place_rows)} curated place rows.")

    auth_records, map_records = build_authority_and_mapping(
        place_rows,
        id_column="candidate_id",
        label_column="candidate_label",
        entity_type="place",
        extra_fields=["geonames_id", "latitude", "longitude", "country_qid"]
    )

    write_csv(PLACES_AUTHORITY_OUT, auth_records,
              fieldnames=["id", "wikidata_id", "geonames_id", "latitude", "longitude", "country_qid", "preferred_name_en"])
    write_csv(PLACES_MAPPING_OUT, map_records,
              fieldnames=["raw_string", "place_id"])

    print("\n✅ Step 5 complete. Files are ready in '07_load/'.")


if __name__ == "__main__":
    main()