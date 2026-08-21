import csv
import os
import glob
from datetime import datetime
from sqlalchemy.orm import Session
from src.database import SessionLocal
from src.models import BibliographicRecord, SourceLibrary, Subject, AuthorityAuthor, AuthorMapping, AuthorityPlace, PlaceMapping

def get_source_library_id(db, library_code):
    """Return the ID of the source library, or create it if not found."""
    if not library_code:
        return None
    lib = db.query(SourceLibrary).filter_by(code=library_code).first()
    if not lib:
        # Create a placeholder with the code as name
        lib = SourceLibrary(
            name=f"Library {library_code}",
            code=library_code,
            description="Auto-created from import"
        )
        db.add(lib)
        db.flush()
    return lib.id

# Helper to parse years_of_publication (could be just a year string)
def parse_publication_date(date_str):
    if not date_str or not date_str.strip():
        return None
    date_str = date_str.strip()
    # Try YYYY
    if len(date_str) == 4 and date_str.isdigit():
        try:
            return datetime(int(date_str), 1, 1).date()
        except:
            pass
    # Try YYYY-MM-DD or YYYY-MM
    for fmt in ("%Y-%m-%d", "%Y-%m"):
        try:
            return datetime.strptime(date_str, fmt).date()
        except ValueError:
            continue
    # Try with dateutil if available
    try:
        from dateutil import parser
        return parser.parse(date_str, fuzzy=True).date()
    except:
        return None

def get_or_create_subject(subject_text, db):
    if not subject_text:
        return None
    subj = db.query(Subject).filter_by(subject=subject_text).first()
    if not subj:
        subj = Subject(subject=subject_text)
        db.add(subj)
        db.flush()
    return subj.id

def safe_strip(value):
    return value.strip() if isinstance(value, str) else ''

def import_csv_file(filepath, db: Session, batch_size=500, library_code=None, delimiter=','):
    stats = {"processed": 0, "inserted": 0, "errors": 0}
    with open(filepath, 'r', encoding='utf-8-sig') as f:  # handle BOM
        reader = csv.DictReader(f, delimiter=delimiter)
        # Optionally print column names for debugging
        # print(reader.fieldnames)
        batch = []
        for row in reader:
    
            stats["processed"] += 1
            try:
                # Get place_id via mapping
                place_raw = safe_strip(row.get('Place of publication', ''))
                place_id = None
                if place_raw:
                    mapping = db.query(PlaceMapping).filter_by(raw_string=place_raw).first()
                    if mapping:
                        place_id = mapping.place_id
                    # else optionally create a new place? We'll leave as None.

                # Parse publication date
                pub_date_str = safe_strip(row.get('Years of publication', ''))
                pub_date = parse_publication_date(pub_date_str)

                source_lib_id = get_source_library_id(db, library_code)

                # Create record (without authors/subjects for now)
                record = BibliographicRecord(
                    title=safe_strip(row.get('Title', '')),
                    subtitle=safe_strip(row.get('Subtitle', '')),
                    other_people_mentioned=safe_strip(row.get('Other people mentioned', '')),
                    place_of_publication=place_raw,  # keep raw for reference
                    place_id=place_id,
                    publication_date=pub_date,
                    publication_date_string=pub_date_str,
                    other_publication_info=safe_strip(row.get('Other info about publications', '')),
                    language=safe_strip(row.get('Language', '')),
                    edition=safe_strip(row.get('Edition', '')),
                    identifier=safe_strip(row.get('Identifier', '')),
                    type_of_piece=safe_strip(row.get('Type', '')),
                    source_library_id=source_lib_id,
                    raw_data=dict(row)  # store whole row
                )
                db.add(record)
                db.flush()  # get record id

                # --- Process authors ---
                authors_raw = safe_strip(row.get('Authors', ''))
                if authors_raw:
                    for name in authors_raw.split(';'):
                        name = safe_strip(name)
                        if name:
                            # Find via mapping
                            mapping = db.query(AuthorMapping).filter_by(raw_string=name).first()
                            if mapping:
                                record.authors.append(mapping.author)
                            # else: optionally create new author? We'll skip.

                # --- Process subjects ---
                subjects_raw = safe_strip(row.get('Subjects', ''))
                if subjects_raw:
                    for subject in subjects_raw.split(';'):
                        subject = safe_strip(subject)
                        if subject:
                            subject_id = get_or_create_subject(subject, db)
                            if subject_id:
                                subj = db.query(Subject).get(subject_id)
                                if subj and subj not in record.subjects:
                                    record.subjects.append(subj)

                stats["inserted"] += 1
                batch.append(record)

                if len(batch) >= batch_size:
                    db.commit()
                    print(f"Committed {len(batch)} records")
                    batch = []

            except Exception as e:
                print(f"Error processing row: {e}")
                stats["errors"] += 1
                db.rollback()
                continue

        # Commit remaining
        if batch:
            db.commit()
            print(f"Committed final {len(batch)} records")

    db.close()
    return stats

def import_all_csv(data_dir="data/csv", library_code=None, delimiter=','):
    total_stats = {"processed": 0, "inserted": 0, "errors": 0}
    csv_files = glob.glob(os.path.join(data_dir, "*.csv"))
    if not csv_files:
        print(f"No CSV files found in {data_dir}")
        return total_stats
    for filepath in csv_files:
        print(f"Importing {filepath}...")
        db = SessionLocal()
        stats = import_csv_file(filepath, db, library_code=library_code, delimiter=delimiter)
        total_stats["processed"] += stats["processed"]
        total_stats["inserted"] += stats["inserted"]
        total_stats["errors"] += stats["errors"]
        db.close()
    return total_stats

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="data/csv")
    parser.add_argument("--file", help="Single file to import")
    parser.add_argument("--library", help="Source library code (e.g., NKC, CNB)")
    parser.add_argument("--delimiter", default=",", help="Delimiter used in CSV files (e.g., ',' or ';')")
    args = parser.parse_args()
    if args.file:
        db = SessionLocal()
        stats = import_csv_file(args.file, db, library_code=args.library, delimiter=args.delimiter)
        db.close()
    else:
        stats = import_all_csv(args.data_dir, library_code=args.library, delimiter=args.delimiter)
    print("\n=== Import Summary ===")
    print(f"Processed: {stats['processed']}")
    print(f"Inserted records: {stats['inserted']}")
    print(f"Errors: {stats['errors']}")