# src/import_marcxml.py
import os
import glob
import logging
from datetime import datetime
from typing import Optional, List
import pymarc
from sqlalchemy.orm import Session

from src.database import SessionLocal
from src.models import (
    BibliographicRecord,
    SourceLibrary,
    Subject,
    AuthorityAuthor,
    AuthorMapping,
    AuthorityPlace,
    PlaceMapping,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


# ---------- Helper functions ----------
def get_first_subfield(record, tag, subfield):
    """Return the first subfield value from a given tag."""
    fields = record.get_fields(tag)
    if not fields:
        return None
    vals = fields[0].get_subfields(subfield)
    return vals[0].strip() if vals else None


def get_all_subfields(record, tag, subfield):
    """Return a list of all values of a subfield across all occurrences of tag."""
    result = []
    for field in record.get_fields(tag):
        vals = field.get_subfields(subfield)
        result.extend(v.strip() for v in vals if v.strip())
    return result


def get_author_fullname(field):
    """Build a full name from a MARC author field (100, 700, etc.)."""
    parts = []
    for sf in ['a', 'b', 'c', 'd']:
        vals = field.get_subfields(sf)
        if vals:
            parts.extend(v.strip() for v in vals if v.strip())
    return ' '.join(parts) if parts else None


def parse_publication_date(date_str):
    """Parse various date formats."""
    if not date_str or not date_str.strip():
        return None
    date_str = date_str.strip()
    # Try YYYY
    if len(date_str) == 4 and date_str.isdigit():
        try:
            return datetime(int(date_str), 1, 1).date()
        except:
            pass
    # YYYY-MM-DD or YYYY-MM
    for fmt in ("%Y-%m-%d", "%Y-%m"):
        try:
            return datetime.strptime(date_str, fmt).date()
        except ValueError:
            continue
    # Try fuzzy
    try:
        from dateutil import parser
        return parser.parse(date_str, fuzzy=True).date()
    except:
        return None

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


def get_or_create_subject(subject_text, db):
    """Find or create a subject and return its id."""
    if not subject_text:
        return None
    subj = db.query(Subject).filter_by(subject=subject_text).first()
    if not subj:
        subj = Subject(subject=subject_text)
        db.add(subj)
        db.flush()
    return subj.id


# ---------- Main importer ----------
def import_marcxml_file(filepath: str, db: Session, batch_size: int = 500, library_code=None):
    """Import a MARCXML file and map to the new schema."""
    stats = {"processed": 0, "inserted": 0, "skipped": 0, "errors": 0}
    logger.info(f"Starting import of {filepath}")

    try:
        records = pymarc.parse_xml_to_array(filepath)
        batch = []

        for record in records:
            stats["processed"] += 1
            # --- Extract fields ---
            # Title and subtitle
            title = get_first_subfield(record, '245', 'a') or ""
            subtitle = get_first_subfield(record, '245', 'b') or ""

            # Authors: from 100, 110, 111, 700, 710, 711
            author_tags = ['100', '110', '111', '700', '710', '711']
            author_names = []
            for tag in author_tags:
                for field in record.get_fields(tag):
                    name = get_author_fullname(field)
                    if name:
                        author_names.append(name)

            # Place of publication: 260$a or 264$a
            place_raw = get_first_subfield(record, '260', 'a') or get_first_subfield(record, '264', 'a') or ""

            # Publisher: 260$b or 264$b
            publisher = get_first_subfield(record, '260', 'b') or get_first_subfield(record, '264', 'b') or ""

            # Publication date: 260$c or 264$c
            date_raw = get_first_subfield(record, '260', 'c') or get_first_subfield(record, '264', 'c') or ""
            pub_date = parse_publication_date(date_raw)

            # Other publication info: we can store notes from 500 or 520? We'll leave blank or combine.
            other_info = ""

            # Language: from 008 (positions 35-37) or 041$a
            lang = None
            # Try 041 first
            lang_fields = record.get_fields('041')
            if lang_fields:
                langs = lang_fields[0].get_subfields('a')
                if langs:
                    lang = langs[0][:3]  # first 3 chars
            if not lang and len(record.leader) > 37:
                lang = record.leader[35:38]  # 008 positions

            # Edition: 250$a
            edition = get_first_subfield(record, '250', 'a') or ""

            # Identifier: use 001 as source identifier, or 020 if present.
            identifier = None
            control = record.get_fields('001')
            if control:
                identifier = control[0].value()
            if not identifier:
                # fallback to ISBN
                isbn = get_first_subfield(record, '020', 'a')
                if isbn:
                    identifier = isbn

            # Subjects: extract from 6XX fields (600, 610, 611, 630, 650, 651, 653, 654, 655, 656, 657, 658, 662)
            subject_tags = ['600', '610', '611', '630', '650', '651', '653', '654', '655', '656', '657', '658', '662']
            subject_list = []
            for tag in subject_tags:
                for field in record.get_fields(tag):
                    # Build subject string from subfields a, b, c, d, v, x, y, z
                    parts = []
                    for sf in ['a', 'b', 'c', 'd', 'v', 'x', 'y', 'z']:
                        vals = field.get_subfields(sf)
                        if vals:
                            parts.extend(v.strip() for v in vals if v.strip())
                    if parts:
                        subject_list.append(' -- '.join(parts))

            # Type of piece: infer from leader (type) or default to "book"
            type_of_piece = "book"
            if len(record.leader) > 6:
                leader_type = record.leader[6]
                type_map = {
                    'a': 'language material', 'c': 'music score', 'd': 'music score',
                    'e': 'cartographic material', 'f': 'cartographic material',
                    'g': 'projected medium', 'i': 'sound recording', 'j': 'music recording',
                    'k': 'image', 'm': 'computer file', 'o': 'kit', 'p': 'mixed materials',
                    'r': 'object', 't': 'manuscript'
                }
                type_of_piece = type_map.get(leader_type, 'book')

            # --- Look up authority IDs ---
            # Place
            place_id = None
            if place_raw:
                mapping = db.query(PlaceMapping).filter_by(raw_string=place_raw).first()
                if mapping:
                    place_id = mapping.place_id
                else:
                    logger.debug(f"Place not found in mapping: '{place_raw}'")

            source_lib_id = get_source_library_id(db, library_code)

            # Create BibliographicRecord object
            record_obj = BibliographicRecord(
                title=title,
                subtitle=subtitle,
                other_people_mentioned="",  # could populate from 500 if needed
                place_of_publication=place_raw,
                place_id=place_id,
                publication_date=pub_date,
                publication_date_string=date_raw,
                other_publication_info=other_info,
                language=lang,
                edition=edition,
                identifier=identifier,
                type_of_piece=type_of_piece,
                source_library_id=source_lib_id,
                raw_data=record.as_dict() if False else None  # optionally store
            )
            db.add(record_obj)
            db.flush()  # to get record id

            # --- Link authors ---
            for name in author_names:
                if not name:
                    continue
                mapping = db.query(AuthorMapping).filter_by(raw_string=name).first()
                if mapping:
                    author = db.query(AuthorityAuthor).get(mapping.author_id)
                    if author and author not in record_obj.authors:
                        record_obj.authors.append(author)
                else:
                    logger.debug(f"Author not found in mapping: '{name}'")

            # --- Link subjects ---
            for subject_text in subject_list:
                if not subject_text:
                    continue
                subj_id = get_or_create_subject(subject_text, db)
                if subj_id:
                    subj = db.query(Subject).get(subj_id)
                    if subj and subj not in record_obj.subjects:
                        record_obj.subjects.append(subj)

            stats["inserted"] += 1
            batch.append(record_obj)

            if len(batch) >= batch_size:
                db.commit()
                logger.info(f"Committed {len(batch)} records")
                batch = []

        # Commit remaining
        if batch:
            db.commit()
            logger.info(f"Committed final {len(batch)} records")

    except Exception as e:
        logger.error(f"Error importing {filepath}: {e}")
        db.rollback()
        stats["errors"] += 1

    return stats


def import_marcxml_dir(data_dir: str = "data/xml"):
    """Import all MARCXML files in a directory."""
    total_stats = {"processed": 0, "inserted": 0, "skipped": 0, "errors": 0}
    xml_files = glob.glob(os.path.join(data_dir, "*.xml"))
    if not xml_files:
        logger.warning(f"No XML files found in {data_dir}")
        return total_stats
    for filepath in xml_files:
        db = SessionLocal()
        stats = import_marcxml_file(filepath, db)
        db.close()
        for key in total_stats:
            total_stats[key] += stats[key]
    return total_stats


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", help="Single MARCXML file")
    parser.add_argument("--data-dir", default="data/xml", help="Directory with MARCXML files")
    parser.add_argument("--batch-size", type=int, default=500)
    parser.add_argument("--library", help="Source library code (e.g., NKC, CNB)")
    args = parser.parse_args()

    if args.file:
        db = SessionLocal()
        stats = import_marcxml_file(args.file, db, args.batch_size, library_code=args.library)
        db.close()
    else:
        stats = import_marcxml_dir(args.data_dir)

    print("\n=== MARCXML Import Summary ===")
    print(f"Processed: {stats['processed']}")
    print(f"Inserted: {stats['inserted']}")
    print(f"Skipped (duplicates): {stats['skipped']}")
    print(f"Errors: {stats['errors']}")