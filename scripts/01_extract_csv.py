#!/usr/bin/env python3
"""
Step 1 (CSV version): Extract raw author and place strings from CSV files.
Appends to existing output files rather than overwriting them.

Assumes CSV files have columns:
    PPN, VDN, Type, Authors, Co Authors, Titel, Orte, Publishers,
    Jahr, Sprachen, Originalsprachen, Generic terms

Place this script in the 'scripts/' directory.
Run: python scripts/01_extract_from_csv.py
"""

import csv
from pathlib import Path

# ===== Configuration =====
INPUT_DIR = Path("data/data_preparation/01_input")
OUTPUT_DIR = Path("data/data_preparation/02_extracted")
AUTHORS_CSV = OUTPUT_DIR / "authors_raw.csv"
PLACES_CSV = OUTPUT_DIR / "places_raw.csv"

# Column names expected in the CSV (adjust if your header differs)
COL_PPN = "sourceIdentifiers"
COL_AUTHORS = "authors"
COL_COAUTHORS = "otherPeople"
COL_PLACES = "publicationPlace"


def ensure_directories():
    """Create output directory if it doesn't exist."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def write_header_if_needed(file_path, fieldnames):
    """
    Open the file in append mode; if the file is new or empty,
    write the header row first.
    Returns a file object opened for appending.
    """
    # Check if file exists and has content
    file_exists = file_path.exists()
    write_header = not file_exists or file_path.stat().st_size == 0

    f = open(file_path, 'a', newline='', encoding='utf-8')
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    if write_header:
        writer.writeheader()
    return f, writer


def extract_from_csv(csv_path, authors_writer, places_writer):
    """
    Parse a single CSV file and write raw strings to CSV writers.
    The file is assumed to have a header row.
    """
    try:
        # Try to detect delimiter: comma or tab
        with open(csv_path, 'r', encoding='utf-8') as f:
            sample = f.read(1024)
            sniffer = csv.Sniffer()
            delimiter = sniffer.sniff(sample).delimiter
            f.seek(0)
            reader = csv.DictReader(f, delimiter=delimiter)
            # Check required columns exist
            required = [COL_PPN, COL_AUTHORS, COL_COAUTHORS, COL_PLACES]
            if not all(col in reader.fieldnames for col in required):
                missing = [col for col in required if col not in reader.fieldnames]
                print(f"Skipping {csv_path.name}: missing columns {missing}")
                return
            for row in reader:
                record_id = row.get(COL_PPN, "").strip()
                if not record_id:
                    # If PPN is empty, use a fallback
                    record_id = f"rec_{csv_path.stem}_{reader.line_num}"

                # ---- Extract authors ----
                authors = row.get(COL_AUTHORS, "").strip()
                if authors:
                    authors_writer.writerow({
                        "raw_string": authors,
                        "source_file": csv_path.name,
                        "record_id": record_id,
                        "field_tag": "Authors"
                    })
                coauthors = row.get(COL_COAUTHORS, "").strip()
                if coauthors:
                    authors_writer.writerow({
                        "raw_string": coauthors,
                        "source_file": csv_path.name,
                        "record_id": record_id,
                        "field_tag": "CoAuthors"
                    })

                # ---- Extract places ----
                places = row.get(COL_PLACES, "").strip()
                if places:
                    places_writer.writerow({
                        "raw_string": places,
                        "source_file": csv_path.name,
                        "record_id": record_id
                    })
    except Exception as e:
        print(f"Error processing {csv_path.name}: {e}")


def main():
    ensure_directories()

    # Prepare output files (append mode, add header only if needed)
    author_fieldnames = ["raw_string", "source_file", "record_id", "field_tag"]
    place_fieldnames = ["raw_string", "source_file", "record_id"]

    af, authors_writer = write_header_if_needed(AUTHORS_CSV, author_fieldnames)
    pf, places_writer = write_header_if_needed(PLACES_CSV, place_fieldnames)

    try:
        # Process all CSV files in the input directory
        csv_files = list(INPUT_DIR.glob("*.csv"))
        if not csv_files:
            print(f"No CSV files found in {INPUT_DIR}. Please place your CSV files there.")
            return

        for csv_path in csv_files:
            print(f"Processing: {csv_path.name}")
            extract_from_csv(csv_path, authors_writer, places_writer)
    finally:
        af.close()
        pf.close()

    print(f"Extraction complete. Data appended to:\n  {AUTHORS_CSV}\n  {PLACES_CSV}")


if __name__ == "__main__":
    main()