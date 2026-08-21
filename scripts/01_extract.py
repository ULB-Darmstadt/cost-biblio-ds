#!/usr/bin/env python3
"""
Step 1: Extract raw author and place strings from MARCXML files.
Place this script in the 'scripts/' directory.
Run: python scripts/01_extract.py
"""

import os
import csv
from pathlib import Path
from pymarc import parse_xml_to_array  # or use iterparse for large files

# ===== Configuration =====
INPUT_DIR = Path("data/data_preparation/01_input")
OUTPUT_DIR = Path("data/data_preparation/02_extracted")
AUTHORS_CSV = OUTPUT_DIR / "authors_raw.csv"
PLACES_CSV = OUTPUT_DIR / "places_raw.csv"

# MARC field tags for authors (personal and corporate)
AUTHOR_TAGS = {"100", "110", "111", "700", "710", "711"}   # 100/700 = personal, 110/710 = corporate
# MARC field tags for places (publication/production)
PLACE_TAGS = {"260", "264"}                  # subfield 'a' for place
PLACE_ADDITIONAL_TAG = "752"                 # added entry for place (subfield 'a')


def ensure_directories():
    """Create output directory if it doesn't exist."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def extract_from_file(xml_path, authors_writer, places_writer):
    """
    Parse a single MARCXML file and write raw strings to CSV writers.
    """
    try:
        # Parse all records from the file (for large files, consider iterparse)
        records = parse_xml_to_array(str(xml_path))
    except Exception as e:
        print(f"Error parsing {xml_path.name}: {e}")
        return

    for record in records:
        record_id = record.get('001')  # MARC control number, may be None
        if not record_id:
            # Fallback: use a combination of fields to create a unique ID
            record_id = f"rec_{id(record)}"

        # ---- Extract authors ----
        for field in record.get_fields():
            if field.tag in AUTHOR_TAGS:
                # Get subfield 'a' (primary name)
                name = field.get_subfields('a')
                if name:
                    raw_string = name[0].strip()
                    if raw_string:
                        authors_writer.writerow({
                            "raw_string": raw_string,
                            "source_file": xml_path.name,
                            "record_id": record_id,
                            "field_tag": field.tag
                        })
                # Optionally, also extract subfield 'b' for additional name parts?
                # We'll keep it simple with just 'a'.

        # ---- Extract places ----
        # From 260/264 subfield 'a'
        for field in record.get_fields():
            if field.tag in PLACE_TAGS:
                place = field.get_subfields('a')
                if place:
                    raw_string = place[0].strip()
                    if raw_string:
                        places_writer.writerow({
                            "raw_string": raw_string,
                            "source_file": xml_path.name,
                            "record_id": record_id
                        })
            # Also check 752 (hierarchical place name)
            if field.tag == PLACE_ADDITIONAL_TAG:
                # 752 often has subfield 'a' for country, 'b' for state, 'c' for city, etc.
                # We'll concatenate subfields with a space to capture the full place.
                place_parts = []
                for subfield_code in ['a', 'b', 'c', 'd']:  # common order
                    parts = field.get_subfields(subfield_code)
                    if parts:
                        place_parts.append(parts[0].strip())
                if place_parts:
                    raw_string = " ".join(place_parts)
                    places_writer.writerow({
                        "raw_string": raw_string,
                        "source_file": xml_path.name,
                        "record_id": record_id
                    })


def main():
    ensure_directories()

    # Open CSV writers
    with open(AUTHORS_CSV, 'w', newline='', encoding='utf-8') as af, \
         open(PLACES_CSV, 'w', newline='', encoding='utf-8') as pf:

        # Define CSV columns
        author_fieldnames = ["raw_string", "source_file", "record_id", "field_tag"]
        place_fieldnames = ["raw_string", "source_file", "record_id"]

        authors_writer = csv.DictWriter(af, fieldnames=author_fieldnames)
        places_writer = csv.DictWriter(pf, fieldnames=place_fieldnames)

        # Write headers
        authors_writer.writeheader()
        places_writer.writeheader()

        # Process each MARCXML file in the input directory
        xml_files = list(INPUT_DIR.glob("*.marcxml")) + list(INPUT_DIR.glob("*.xml"))
        if not xml_files:
            print(f"No MARCXML files found in {INPUT_DIR}. Please place your files there.")
            return

        for xml_path in xml_files:
            print(f"Processing: {xml_path.name}")
            extract_from_file(xml_path, authors_writer, places_writer)

    print(f"Extraction complete. Output written to:\n  {AUTHORS_CSV}\n  {PLACES_CSV}")


if __name__ == "__main__":
    main()