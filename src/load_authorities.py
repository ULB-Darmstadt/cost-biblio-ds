import csv
from src.database import SessionLocal
from src.models import AuthorityAuthor, AuthorMapping, AuthorityPlace, PlaceMapping


def _clean_str(val):
    if val is None:
        return None
    cleaned = val.strip()
    return cleaned if cleaned else None


def load_authors_authority(filepath):
    db = SessionLocal()
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)  # columns: id, viaf_id, preferred_name_en
            for row in reader:
                author = AuthorityAuthor(
                    id=int(row["id"]),
                    viaf_id=_clean_str(row.get("viaf_id")),
                    preferred_name_en=_clean_str(row.get("preferred_name_en")),
                )
                db.merge(author)
            db.commit()
    finally:
        db.close()


def load_authors_mapping(filepath):
    db = SessionLocal()
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)  # columns: raw_string, author_id
            for row in reader:
                mapping = AuthorMapping(
                    raw_string=row["raw_string"],
                    author_id=int(row["author_id"]),
                )
                db.merge(mapping)
            db.commit()
    finally:
        db.close()


def load_places_authority(filepath):
    db = SessionLocal()
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            reader = csv.DictReader(
                f
            )  # columns: id, wikidata_id, geonames_id, latitude, longitude, country_qid, preferred_name_en
            for row in reader:
                lat = _clean_str(row.get("latitude"))
                lon = _clean_str(row.get("longitude"))
                place = AuthorityPlace(
                    id=int(row["id"]),
                    wikidata_id=_clean_str(row.get("wikidata_id")),
                    geonames_id=_clean_str(row.get("geonames_id")),
                    latitude=float(lat) if lat is not None else None,
                    longitude=float(lon) if lon is not None else None,
                    country_qid=_clean_str(row.get("country_qid")),
                    preferred_name_en=_clean_str(row.get("preferred_name_en")),
                )
                db.merge(place)
            db.commit()
    finally:
        db.close()


def load_places_mapping(filepath):
    db = SessionLocal()
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)  # columns: raw_string, place_id
            for row in reader:
                mapping = PlaceMapping(
                    raw_string=row["raw_string"],
                    place_id=int(row["place_id"]),
                )
                db.merge(mapping)
            db.commit()
    finally:
        db.close()
