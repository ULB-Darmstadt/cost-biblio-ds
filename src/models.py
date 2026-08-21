from sqlalchemy import JSON, Column, Integer, String, Text, Date, ForeignKey, Index, Boolean, Table, Float
from sqlalchemy.orm import relationship
from src.database import Base

# Association tables
record_author_association = Table(
    'record_author_association',
    Base.metadata,
    Column('record_id', Integer, ForeignKey('bibliographic_records.id')),
    Column('author_id', Integer, ForeignKey('authority_authors.id'))
)

record_subject_association = Table(
    'record_subject_association',
    Base.metadata,
    Column('record_id', Integer, ForeignKey('bibliographic_records.id')),
    Column('subject_id', Integer, ForeignKey('subjects.id'))
)

class SourceLibrary(Base):
    __tablename__ = "source_libraries"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(Text, unique=True, nullable=False)
    code = Column(String(20), unique=True, nullable=False)   # e.g., "NKC", "CNB"
    description = Column(Text)
    website = Column(Text)

    records = relationship("BibliographicRecord", back_populates="source_library")



class BibliographicRecord(Base):
    __tablename__ = "bibliographic_records"

    id = Column(Integer, primary_key=True, index=True)
    
    # Core metadata from CSV
    title = Column(Text, index=True)
    subtitle = Column(Text)
    authors = relationship("AuthorityAuthor", secondary=record_author_association, back_populates="records")
    other_people_mentioned = Column(Text)   # free text
    place_of_publication = Column(Text)     # raw string (will be mapped to place_id via mapping)
    publication_date = Column(Date, index=True)
    publication_date_string = Column(String(100))
    other_publication_info = Column(Text)   # "Other info about publications"
    language = Column(String(20), index=True)
    edition = Column(Text)
    identifier = Column(String(100), index=True)   # source identifier
    subjects = relationship("Subject", secondary=record_subject_association, back_populates="records")
    type_of_piece = Column(String(50))
    source_library_id = Column(Integer, ForeignKey("source_libraries.id"), index=True)
    source_library = relationship("SourceLibrary", back_populates="records")
    
    # Place authority (resolved after mapping)
    place_id = Column(Integer, ForeignKey("authority_places.id"))
    place = relationship("AuthorityPlace")

    # Provenance info (optional, but we can add later)
    raw_data = Column(JSON)


class Subject(Base):
    __tablename__ = "subjects"
    id = Column(Integer, primary_key=True, index=True)
    subject = Column(Text, unique=True, index=True)
    records = relationship("BibliographicRecord", secondary=record_subject_association, back_populates="subjects")


class AuthorityAuthor(Base):
    __tablename__ = "authority_authors"
    id = Column(Integer, primary_key=True, index=True)
    viaf_id = Column(String(50), unique=True)
    preferred_name_en = Column(Text, index=True)
    records = relationship("BibliographicRecord", secondary=record_author_association, back_populates="authors")


class AuthorMapping(Base):
    __tablename__ = "author_mappings"
    id = Column(Integer, primary_key=True)
    raw_string = Column(Text, unique=True, index=True)
    author_id = Column(Integer, ForeignKey("authority_authors.id"), index=True)
    author = relationship("AuthorityAuthor")


class AuthorityPlace(Base):
    __tablename__ = "authority_places"
    id = Column(Integer, primary_key=True, index=True)
    wikidata_id = Column(String(50), unique=True)
    geonames_id = Column(String(50), unique=True)
    latitude = Column(Float)
    longitude = Column(Float)
    country_qid = Column(String(50))
    preferred_name_en = Column(Text, index=True)
    # Relationship to records is via BibliographicRecord.place


class PlaceMapping(Base):
    __tablename__ = "place_mappings"
    id = Column(Integer, primary_key=True)
    raw_string = Column(Text, unique=True, index=True)
    place_id = Column(Integer, ForeignKey("authority_places.id"), index=True)
    place = relationship("AuthorityPlace")