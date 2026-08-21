#!/usr/bin/env python3
"""
Step 6: Link bibliographic records to authority IDs.
Reads MARCXML files from 01_input/, extracts metadata,
looks up author and place IDs from mapping CSVs (from Step 5),
and writes a final CSV ready for PostgreSQL import.

Run: python scripts/06_link_bibliographic_records.py
"""

import csv
import re
import unicodedata
from pathlib import Path
from collections import defaultdict
from pymarc import parse_xml_to_array  # pip install pymarc
from unidecode import unidecode       # pip install unidecode

# ===== Configuration =====
INPUT_DIR = Path("01_input")                 # where your MARCXML files live
MAPPING_DIR = Path("data/authority")         # where mapping CSVs from Step 5 are
OUTPUT_CSV = Path("data/authority/books_final.csv") # final CSV for bibliography table

AUTHORS_MAPPING = MAPPING_DIR / "authors_mapping.csv"
PLACES_MAPPING = MAPPING_DIR / "places_mapping.csv"

# Field tags for extraction
TITLE_TAGS = {"245"}
AUTHOR_TAGS = {"100", "700", "110", "710"}   # main + added authors
PLACE_TAGS_260 = {"260"}                     # subfield a
PLACE_TAGS_264 = {"264"}                     # subfield a
PLACE_TAG_752 = "752"                        # hierarchical place (subfields a,b,c,d)


# ===== Normalization (same as in Step 2) =====
def normalize_string(raw_str: str) -> str:
    """
    Apply the same normalization as in Step 2:
      - strip, remove accents, transliterate to ASCII, lowercase,
      - remove trailing punctuation, collapse spaces.
    """
    if not raw_str or not isinstance(raw_str, str):
        return ""

    s = raw_str.strip()
    # Remove diacritics (accents)
    s = unicodedata.normalize('NFD', s)
    s = ''.join(c for c in s if not unicodedata.combining(c))
    # Transliterate to ASCII
    s = unidecode(s)
    # Lowercase
    s = s.lower()
    # Remove trailing punctuation and brackets
    s = re.sub(r'[.,;:()\[\]\{\}]+$', '', s)
    # Collapse spaces
    s = re.sub(r'\s+', ' ', s).strip()
    return s


# ===== Load mapping files =====
def load_mapping(csv_path):
    """Load a mapping CSV (raw_string -> id) into a dict, keyed by normalized raw string."""
    mapping = {}
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        # Determine the ID column name (either 'author_id' or 'place_id')
        id_col = [col for col in reader.fieldnames if col.endswith('_id')]
        if not id_col:
            raise ValueError(f"No *_id column found in {csv_path}")
        id_col = id_col[0]
        for row in reader:
            raw = row.get('raw_string', '').strip()
            if raw:
                # Normalize the raw string for look-up (same as extraction)
                norm = normalize_string(raw)
                mapping[norm] = row[id_col]
    return mapping

print("Loading author mapping...")
AUTHOR_MAP = load_mapping(AUTHORS_MAPPING)
print(f"  Loaded {len(AUTHOR_MAP)} author mappings.")

print("Loading place mapping...")
PLACE_MAP = load_mapping(PLACES_MAPPING)
print(f"  Loaded {len(PLACE_MAP)} place mappings.")


# ===== Extraction functions =====
def get_title(record):
    """Extract title from 245 subfield a (and b if present)."""
    title = ""
    field = record.get_fields('245')
    if field:
        f = field[0]
        a = f.get_subfields('a')
        b = f.get_subfields('b')
        if a:
            title = a[0].strip()
            if b:
                title += " " + b[0].strip()
    return title


def get_authors(record):
    """Extract author names from AUTHOR_TAGS (subfield a). Returns a list."""
    authors = []
    for tag in AUTHOR_TAGS:
        for field in record.get_fields(tag):
            name = field.get_subfields('a')
            if name:
                authors.append(name[0].strip())
    return authors


def get_place(record):
    """
    Extract place name from:
      - 260 subfield a
      - 264 subfield a
      - 752 subfield a,b,c,d (concatenated)
    Returns the first found place string, or None.
    """
    # Try 260 first
    for field in record.get_fields('260'):
        place = field.get_subfields('a')
        if place:
            return place[0].strip()
    # Try 264
    for field in record.get_fields('264'):
        place = field.get_subfields('a')
        if place:
            return place[0].strip()
    # Try 752 (hierarchical)
    for field in record.get_fields('752'):
        parts = []
        for subfield in ['a', 'b', 'c', 'd']:
            vals = field.get_subfields(subfield)
            if vals:
                parts.append(vals[0].strip())
        if parts:
            return " ".join(parts)
    return None


def get_publication_year(record):
    """Extract publication year from 260/264 subfield c."""
    for tag in ['260', '264']:
        for field in record.get_fields(tag):
            year = field.get_subfields('c')
            if year:
                # Try to extract a 4-digit year
                match = re.search(r'\b(19|20)\d{2}\b', year[0])
                if match:
                    return match.group(0)
    return None


def get_isbn(record):
    """Extract ISBN from 020 subfield a, cleaned of hyphens/spaces."""
    for field in record.get_fields('020'):
        isbn = field.get_subfields('a')
        if isbn:
            # Clean: remove hyphens and spaces
            isbn_clean = re.sub(r'[-\s]', '', isbn[0])
            if isbn_clean:
                return isbn_clean
    return None


# ===== Main processing =====
def main():
    if not INPUT_DIR.exists():
        print(f"Error: {INPUT_DIR} does not exist.")
        return

    # Collect all MARCXML files
    xml_files = list(INPUT_DIR.glob("*.marcxml")) + list(INPUT_DIR.glob("*.xml"))
    if not xml_files:
        print(f"No MARCXML files found in {INPUT_DIR}.")
        return

    print(f"Found {len(xml_files)} MARCXML files.")

    # Prepare output CSV
    fieldnames = [
        "record_id", "title", "author_id", "place_id",
        "publication_year", "isbn", "source_file"
    ]

    with open(OUTPUT_CSV, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        total_records = 0
        for xml_path in xml_files:
            print(f"Processing {xml_path.name}...")
            try:
                records = parse_xml_to_array(str(xml_path))
            except Exception as e:
                print(f"  Error parsing {xml_path.name}: {e}")
                continue

            for record in records:
                total_records += 1
                # Use 001 or fallback to a generated ID
                record_id = record.get('001')
                if not record_id:
                    record_id = f"rec_{total_records}"

                title = get_title(record)

                # ---- Authors ----
                authors = get_authors(record)
                author_id = None
                if authors:
                    # Try the first author
                    norm_author = normalize_string(authors[0])
                    author_id = AUTHOR_MAP.get(norm_author)
                    # If not found, try all authors in order
                    if not author_id:
                        for a in authors[1:]:
                            norm = normalize_string(a)
                            if norm in AUTHOR_MAP:
                                author_id = AUTHOR_MAP[norm]
                                break
                    # If still none, leave as None

                # ---- Place ----
                place_raw = get_place(record)
                place_id = None
                if place_raw:
                    norm_place = normalize_string(place_raw)
                    place_id = PLACE_MAP.get(norm_place)

                # ---- Other metadata ----
                year = get_publication_year(record)
                isbn = get_isbn(record)

                writer.writerow({
                    "record_id": record_id,
                    "title": title,
                    "author_id": author_id or "",
                    "place_id": place_id or "",
                    "publication_year": year or "",
                    "isbn": isbn or "",
                    "source_file": xml_path.name
                })

    print(f"\n✅ Done. Processed {total_records} records.")
    print(f"Output written to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()