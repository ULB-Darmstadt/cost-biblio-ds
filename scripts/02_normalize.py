#!/usr/bin/env python3
"""
Step 2: Normalize and transliterate raw author/place strings.
Place this script in the 'scripts/' directory.
Run: python scripts/02_normalize.py
Dependencies: pip install unidecode
"""

import os
import re
import csv
from pathlib import Path
from unidecode import unidecode

# ===== Configuration =====
INPUT_DIR = Path("data/data_preparation/02_extracted")
OUTPUT_DIR = Path("data/data_preparation/03_normalized")
AUTHORS_INPUT = INPUT_DIR / "authors_raw.csv"
PLACES_INPUT = INPUT_DIR / "places_raw.csv"
AUTHORS_OUTPUT = OUTPUT_DIR / "authors_norm.csv"
PLACES_OUTPUT = OUTPUT_DIR / "places_norm.csv"

# Common publication/printing phrases to remove from place strings
# (case-insensitive, add more as needed for your languages)
PLACE_PREFIXES = re.compile(
    r'^(a |à |imprimé à |gedruckt zu |printed at |printed in |in |zu |chez |by |publié à |verlegt bei |verlegt in |gedruckt bey )',
    re.IGNORECASE
)

# Common suffixes/phrases that are not part of the city name
PLACE_SUFFIX_REMOVE = re.compile(
    r'[,;:!?]\s*(quay|street|strasse|rue|platz|square|gasse|avenue|boulevard|road|drive|place|gardens|street|press|verlag|editions|éditions|publishing|booksellers|librairie|buchhandlung|buchhandel).*$',
    re.IGNORECASE
)


def ensure_directories():
    """Create output directory if it doesn't exist."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def clean_author(raw):
    """
    Normalize author strings:
      - Lowercase
      - Remove parentheses and their contents (dates, affiliations)
      - Remove trailing commas, periods, semicolons
      - Transliterate to Latin script
    """
    if not raw:
        return ""

    # Lowercase
    text = raw.lower().strip()

    # Remove parentheses and everything inside them (e.g., "Smith, John (1942-2005)")
    text = re.sub(r'\([^)]*\)', '', text)

    # Remove square brackets and contents (e.g., "[editor]")
    text = re.sub(r'\[[^\]]*\]', '', text)

    # Remove trailing punctuation that is not part of the name
    text = re.sub(r'[,;:.!?]+$', '', text).strip()

    # Remove multiple spaces
    text = re.sub(r'\s+', ' ', text).strip()

    # Transliterate (diacritics + non-Latin scripts -> ASCII)
    text = unidecode(text)

    return text


def clean_place(raw):
    """
    Normalize place strings:
      - Lowercase
      - Remove publisher/printer phrases ('A', 'Gedruckt zu', etc.)
      - Remove square brackets and parentheses
      - Split on commas/semicolons and take the FIRST part (the city)
      - Remove street/address phrases after the city
      - Remove trailing punctuation
      - Transliterate to Latin script

    Examples:
      "A Paris, :"                -> "paris"
      "[Saint-Louis]? :"          -> "saint-louis"
      "Gedruckt zu Leipzig :"     -> "leipzig"
      "A Paris, Quay des Augustins :" -> "paris"
    """
    if not raw:
        return ""

    # Lowercase
    text = raw.lower().strip()

    # Remove common publication prefixes
    text = PLACE_PREFIXES.sub('', text)

    # Remove any remaining leading/trailing punctuation or question marks
    text = re.sub(r'^[ ,;:!?]+', '', text)
    text = re.sub(r'[ ,;:!?]+$', '', text)

    # Split on commas or semicolons and take the FIRST part (the city name)
    # This handles "A Paris, Quay des Augustins" -> take "paris"
    parts = re.split(r'[,;]', text)
    if parts:
        text = parts[0].strip()

    # Remove common street/address phrases that might follow the city
    text = PLACE_SUFFIX_REMOVE.sub('', text)

    # Remove trailing punctuation again
    text = re.sub(r'[ ,;:!?.]+$', '', text).strip()

    # Remove multiple spaces
    text = re.sub(r'\s+', ' ', text).strip()

    # Transliterate (diacritics + non-Latin scripts -> ASCII)
    text = unidecode(text)

    return text


def process_file(input_path, output_path, normalize_func, extra_fieldnames):
    """
    Generic CSV processor: reads input, applies normalization, writes output.
    extra_fieldnames: list of extra column names to carry over (e.g., ['source_file', 'record_id'])
    """
    if not input_path.exists():
        print(f"Input file not found: {input_path}. Skipping.")
        return

    with open(input_path, 'r', encoding='utf-8') as infile, \
         open(output_path, 'w', encoding='utf-8', newline='') as outfile:

        reader = csv.DictReader(infile)
        # Build output fieldnames: raw_string, norm_string, then the extras
        fieldnames = ['raw_string', 'norm_string'] + extra_fieldnames
        writer = csv.DictWriter(outfile, fieldnames=fieldnames)
        writer.writeheader()

        count = 0
        for row in reader:
            raw = row.get('raw_string', '')
            norm = normalize_func(raw)
            # Prepare output row
            out_row = {
                'raw_string': raw,
                'norm_string': norm
            }
            for key in extra_fieldnames:
                out_row[key] = row.get(key, '')
            writer.writerow(out_row)
            count += 1

        print(f"Processed {count} rows -> {output_path}")


def main():
    ensure_directories()

    print("Processing authors...")
    # For authors, carry over: source_file, record_id, field_tag
    process_file(
        AUTHORS_INPUT,
        AUTHORS_OUTPUT,
        clean_author,
        ['source_file', 'record_id', 'field_tag']
    )

    print("Processing places...")
    # For places, carry over: source_file, record_id
    process_file(
        PLACES_INPUT,
        PLACES_OUTPUT,
        clean_place,
        ['source_file', 'record_id']
    )

    print("Step 2 complete. Normalized files written to:", OUTPUT_DIR)


if __name__ == "__main__":
    main()