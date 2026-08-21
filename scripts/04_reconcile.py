#!/usr/bin/env python3
"""
Step 4: Query VIAF (authors) and GeoNames (places) for candidate IDs.
Reads normalized CSVs from 04_latin_mapping/, queries APIs, and writes candidate lists to 05_reconciled/.
Run: python scripts/04_reconcile.py
"""

import csv
import time
import json
from pathlib import Path
from collections import defaultdict
import requests

# ===== Configuration =====
INPUT_DIR = Path("data/data_preparation/04_latin_mapping")
OUTPUT_DIR = Path("data/data_preparation/05_reconciled")

PLACES_INPUT = INPUT_DIR / "places_orbis_mapping.csv"

PLACES_OUTPUT = OUTPUT_DIR / "places_candidates.csv"

# GeoNames requires a username; get one for free at https://www.geonames.org/login
GEONAMES_USERNAME = ""   # ← REPLACE with your own username!

# VIAF AutoSuggest endpoint
VIAF_URL = "https://viaf.org/viaf/AutoSuggest"
# GeoNames search endpoint
GEONAMES_URL = "http://api.geonames.org/searchJSON"

# Number of top candidates to retrieve
TOP_CANDIDATES = 3

# Delay between API requests (in seconds) to avoid rate limiting
REQUEST_DELAY = 0.5


def ensure_directories():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def query_viaf(norm_str: str, max_rows: int = 3):
    """
    Query VIAF AutoSuggest for a normalized string.
    Returns a list of tuples: (viaf_id, display_label, score)
    """
    if not norm_str:
        return []

    params = {
        "query": norm_str,
        "count": max_rows
    }
    try:
        resp = requests.get(VIAF_URL, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        candidates = []
        # VIAF AutoSuggest returns a "result" list
        for item in data.get("result", []):
            viaf_id = item.get("viafid")
            label = item.get("displayForm")
            score = item.get("score")
            if viaf_id and label:
                candidates.append((str(viaf_id), label, score))
        return candidates
    except Exception as e:
        print(f"Error querying VIAF for '{norm_str}': {e}")
        return []


def query_geonames(norm_str: str, max_rows: int = 3, username: str = GEONAMES_USERNAME):
    """
    Query GeoNames search for a normalized string.
    Returns a list of tuples: (geoname_id, name_with_context, score=1) 
    GeoNames doesn't provide a score, so we set rank by position.
    """
    if not norm_str or username == "demo":
        return []

    params = {
        "q": norm_str,
        "maxRows": max_rows,
        "username": username,
        "style": "full"   # Gives more context (country, admin codes)
    }
    try:
        resp = requests.get(GEONAMES_URL, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        candidates = []
        for idx, item in enumerate(data.get("geonames", []), start=1):
            geoname_id = item.get("geonameId")
            # Build a descriptive label: name, admin1, country
            name = item.get("name", "")
            admin = item.get("adminName1", "")
            country = item.get("countryName", "")
            label_parts = [name]
            if admin:
                label_parts.append(admin)
            if country:
                label_parts.append(country)
            label = ", ".join(label_parts)
            if geoname_id and label:
                # For score we use a descending rank (higher = better)
                score = max_rows - idx + 1
                candidates.append((str(geoname_id), label, score))
        return candidates
    except Exception as e:
        print(f"Error querying GeoNames for '{norm_str}': {e}")
        return []


def reconcile_entities(input_csv, output_csv, query_function, entity_type, fieldnames):
    """
    Generic reconciliation:
      - Read input CSV
      - Group rows by norm_string
      - For each unique norm_string, call query_function to get candidates
      - Write one row per (raw_string, candidate_rank) to output_csv
    """
    print(f"Processing {entity_type}...")

    # Read all rows, group by norm_string
    rows_by_norm = defaultdict(list)
    with open(input_csv, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            norm = row.get("norm_string", "").strip()
            rows_by_norm[norm].append(row)

    total_unique = len(rows_by_norm)
    print(f"  Found {total_unique} unique normalized strings.")

    # Prepare output writer
    with open(output_csv, 'w', encoding='utf-8', newline='') as outf:
        writer = csv.DictWriter(outf, fieldnames=fieldnames)
        writer.writeheader()

        processed = 0
        for norm_str, rows in rows_by_norm.items():
            processed += 1
            if processed % 10 == 0:
                print(f"  Processed {processed}/{total_unique} ...")
            # Query the API
            if entity_type == "author":
                candidates = query_viaf(norm_str, TOP_CANDIDATES)
            else:  # place
                candidates = query_geonames(norm_str, TOP_CANDIDATES)

            # If no candidates, still write rows with empty candidates (for later manual curation)
            if not candidates:
                for row in rows:
                    outrow = {k: row.get(k, "") for k in fieldnames}
                    outrow["candidate_id"] = ""
                    outrow["candidate_label"] = ""
                    outrow["score"] = ""
                    outrow["rank"] = ""
                    writer.writerow(outrow)
            else:
                # For each original row, write a separate row for each candidate rank
                for rank, (cand_id, label, score) in enumerate(candidates, start=1):
                    for row in rows:
                        outrow = {k: row.get(k, "") for k in fieldnames}
                        outrow["candidate_id"] = cand_id
                        outrow["candidate_label"] = label
                        outrow["score"] = score
                        outrow["rank"] = rank
                        writer.writerow(outrow)

            # Sleep to avoid hitting API limits
            time.sleep(REQUEST_DELAY)

    print(f"  Done. Output written to {output_csv}")


def main():
    ensure_directories()

    # Check input files exist
    if not PLACES_INPUT.exists():
        print(f"Error: {PLACES_INPUT} not found. Run Step 3 first.")
        return

    """     # Authors reconciliation
    author_fieldnames = [
        "raw_string", "norm_string", "source_file", "record_id", "field_tag",
        "candidate_id", "candidate_label", "score", "rank"
    ]
    reconcile_entities(
        input_csv=AUTHORS_INPUT,
        output_csv=AUTHORS_OUTPUT,
        query_function=query_viaf,
        entity_type="author",
        fieldnames=author_fieldnames
    ) """

    # Places reconciliation
    place_fieldnames = [
        "raw_string", "norm_string", "source_file", "record_id",
        "candidate_id", "candidate_label", "score", "rank"
    ]
    reconcile_entities(
        input_csv=PLACES_INPUT,
        output_csv=PLACES_OUTPUT,
        query_function=query_geonames,
        entity_type="place",
        fieldnames=place_fieldnames
    )

    print("Step 4 complete.")


if __name__ == "__main__":
    main()