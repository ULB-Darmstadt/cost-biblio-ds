#!/usr/bin/env python3
"""
Map place names using ORBIS LATINUS (exact + fuzzy) and output multiple candidates.
Reads places_norm.csv from 03_normalized/.
Outputs a candidate list like the reconciliation step:
  raw_string, norm_string, source_file, record_id,
  candidate_latin
Run: python scripts/03_map_places_orbis_only.py
"""

import csv
import re
from pathlib import Path
from collections import defaultdict
from rapidfuzz import fuzz, process

# ===== Configuration =====
INPUT_CSV = Path("data/data_preparation/03_normalized/places_norm.csv")
ORBIS_CSV = Path("data/data_preparation/orbis_latinus/orbis_latinus_all.csv")   # columns: latin_name_norm, modern_name
OUTPUT_CSV = Path("data/data_preparation/04_latin_mapping/places_orbis_mapping.csv")

# Fuzzy matching parameters
FUZZY_CUTOFF = 90          # minimum score to include a candidate (0-100)
TOP_CANDIDATES = 1         # number of top candidates to keep per norm_string


def ensure_directories():
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)


def load_orbis(csv_path):
    """
    Load ORBIS LATINUS CSV.
    Returns:
      - exact_lookup: dict {normalized_latin: modern_name}
      - latin_names: list of all normalized Latin names (for fuzzy matching)
      - modern_lookup: dict {normalized_modern: modern_name}
      - modern_names: list of all normalized modern names
      - latin_to_modern: dict {latin_norm: modern_name} (same as exact_lookup but with keys as original case)
    """
    exact_lookup = {}
    modern_lookup = {}
    latin_names = []
    modern_names = []
    latin_to_modern = {}

    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        if 'latin_name_norm' not in fieldnames or 'modern_name' not in fieldnames:
            raise ValueError(f"ORBIS CSV must have columns 'latin_name_norm' and 'modern_name'. Found: {reader.fieldnames}")

        for row in reader:
            latin_norm = row.get('latin_name_norm', '').strip()
            modern = row.get('modern_name', '').strip()
            if not latin_norm or not modern:
                continue
            # Store exact lookup with lowercased key for case‑insensitive matching
            exact_lookup[latin_norm.lower()] = modern
            latin_names.append(latin_norm)
            latin_to_modern[latin_norm] = modern

            # Normalize modern name for matching
            modern_norm = re.sub(r'[.,;:()\[\]\{\}]', '', modern)
            modern_norm = re.sub(r'\s+', ' ', modern_norm).strip().lower()
            if modern_norm:
                modern_lookup[modern_norm] = modern
                modern_names.append(modern_norm)

    print(f"Loaded {len(exact_lookup)} Latin entries and {len(modern_names)} modern entries.")
    return exact_lookup, latin_names, modern_lookup, modern_names, latin_to_modern


def get_candidates(norm_string, orbis_exact, latin_names, modern_lookup, modern_names, latin_to_modern, top_n=3, cutoff=60):
    """
    Return up to top_n candidate tuples (candidate_latin, candidate_modern, score, match_type)
    for the given norm_string, using exact and fuzzy matching.
    """
    norm_lower = norm_string.lower()
    candidates = []

    # 1. Exact Latin match
    if norm_lower in orbis_exact:
        modern = orbis_exact[norm_lower]
        candidates.append((norm_lower, modern, 100.0, "exact_latin"))

    # 3. Fuzzy Latin matches (if we still need more)
    if len(candidates) < top_n and latin_names:
        # Get top N from Latin names, but only include those above cutoff and not already in candidates
        latin_results = process.extract(norm_string, latin_names, scorer=fuzz.token_sort_ratio, limit=top_n)
        for matched_latin, score, _ in latin_results:
            if score < cutoff:
                continue
            if any(c[0] == matched_latin for c in candidates):
                continue
            modern = latin_to_modern[matched_latin]
            candidates.append((matched_latin, modern, score, "fuzzy_latin"))


    # Sort candidates by score descending, then by type (exact > fuzzy)
    # Already mostly ordered, but ensure exact (100) first
    candidates.sort(key=lambda x: (-x[2], x[3] != "exact_latin", x[3] != "exact_modern"))

    # Keep only top_n
    return candidates[:top_n]


def main():
    ensure_directories()

    if not INPUT_CSV.exists():
        print(f"Error: {INPUT_CSV} not found. Run Step 2 first.")
        return
    if not ORBIS_CSV.exists():
        print(f"Error: {ORBIS_CSV} not found. Please generate it first using the parsing script.")
        return

    # Load ORBIS data
    orbis_exact, latin_names, modern_lookup, modern_names, latin_to_modern = load_orbis(ORBIS_CSV)

    # Read places input
    print(f"Reading {INPUT_CSV}...")
    with open(INPUT_CSV, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        # Expect columns: raw_string, norm_string, source_file, record_id (maybe more)
        rows = list(reader)

    # Prepare output fieldnames (mimicking reconciliation output)
    fieldnames = [
        "raw_string",
        "norm_string",
        "source_file",
        "record_id"
    ]

    print(f"Processing {len(rows)} rows...")
    # Group by norm_string to avoid repeated matching
    groups = defaultdict(list)
    for row in rows:
        norm = row.get('norm_string', '').strip()
        if not norm:
            continue
        groups[norm].append(row)

    total = len(groups)
    processed = 0
    with open(OUTPUT_CSV, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for norm_str, group_rows in groups.items():
            processed += 1
            if processed % 100 == 0:
                print(f"  Processed {processed}/{total} unique norm_strings...")

            candidates = get_candidates(
                norm_str, orbis_exact, latin_names, modern_lookup, modern_names, latin_to_modern,
                top_n=TOP_CANDIDATES, cutoff=FUZZY_CUTOFF
            )

            # If no candidates, write one row with empty fields
            if not candidates:
                for row in group_rows:
                    outrow = {
                        "raw_string": row.get('raw_string', ''),
                        "norm_string": norm_str,
                        "source_file": row.get('source_file', ''),
                        "record_id": row.get('record_id', '')
                    }
                    writer.writerow(outrow)
            else:
                # For each candidate, write a row for each original raw_string in the group
                for rank, (latin, modern, score, _) in enumerate(candidates, start=1):
                    for row in group_rows:
                        outrow = {
                            "raw_string": row.get('raw_string', ''),
                            "norm_string": latin,
                            "source_file": row.get('source_file', ''),
                            "record_id": row.get('record_id', '')
                        }
                        writer.writerow(outrow)

    print(f"Done. Candidate list written to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()