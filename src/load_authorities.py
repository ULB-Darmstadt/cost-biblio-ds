import csv
from src.database import SessionLocal
from src.models import AuthorityAuthor, AuthorMapping, AuthorityPlace, PlaceMapping

def load_authors_authority(filepath):
    db = SessionLocal()
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)  # columns: id, viaf_id, preferred_name_en
        for row in reader:
            author = AuthorityAuthor(
                id=int(row['id']),
                viaf_id=row['viaf_id'],
                preferred_name_en=row['preferred_name_en']
            )
            db.merge(author)
        db.commit()
    db.close()

def load_authors_mapping(filepath):
    db = SessionLocal()
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)  # columns: raw_string, author_id
        for row in reader:
            mapping = AuthorMapping(
                raw_string=row['raw_string'],
                author_id=int(row['author_id'])
            )
            db.merge(mapping)
        db.commit()
    db.close()

def load_places_authority(filepath):
    db = SessionLocal()
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)  # columns: id, wikidata_id, geonames_id, latitude, longitude, country_qid, preferred_name_en
        for row in reader:
            place = AuthorityPlace(
                id=int(row['id']),
                wikidata_id=row['wikidata_id'],
                geonames_id=row['geonames_id'],
                latitude=float(row['latitude']) if row['latitude'] else None,
                longitude=float(row['longitude']) if row['longitude'] else None,
                country_qid=row['country_qid'],
                preferred_name_en=row['preferred_name_en']
            )
            db.merge(place)
        db.commit()
    db.close()

def load_places_mapping(filepath):
    db = SessionLocal()
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)  # columns: raw_string, place_id
        for row in reader:
            mapping = PlaceMapping(
                raw_string=row['raw_string'],
                place_id=int(row['place_id'])
            )
            db.merge(mapping)
        db.commit()
    db.close()