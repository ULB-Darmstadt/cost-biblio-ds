# src/importer_nkc.py
import os
import glob
import logging
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from pymarc import Record, Field, Subfield

import pymarc
from sqlalchemy.orm import Session

from src.database import SessionLocal
from src.models import (
    BibliographicRecord, MARCField, MARCSubfield, 
    Author, Subject, NKCCodeMapping,
    ChronologicalTerm, FormalDescriptor
)
from src.nkc_mappings import NKC_MAPPINGS, get_nkc_codes_for_tag

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class NKCImporter:
    """MARCXML importer with NKC code support"""
    
    def __init__(self, db_session: Session, batch_size: int = 500):
        self.db = db_session
        self.batch_size = batch_size
        self.stats = {
            "processed": 0,
            "inserted": 0,
            "skipped": 0,
            "errors": 0
        }
    
    def extract_nkc_codes(self, record: Record) -> Dict[int, list]:
        """
        Extract NKC codes from a MARC record.
        Returns a dict: {nkc_code: [values]}
        """
        nkc_data = {code: [] for code in NKC_MAPPINGS.keys()}
        
        for field in record.fields:
            tag = field.tag
            
            # Skip control fields (00X)
            if tag.startswith('00'):
                continue
            
            # Get NKC codes for this tag
            nkc_codes = get_nkc_codes_for_tag(tag)
            
            if nkc_codes:
                # Extract values
                for code in nkc_codes:
                    mapping = NKC_MAPPINGS.get(code)
                    if not mapping:
                        continue
                    
                    # Get the appropriate subfields
                    subfield_codes = mapping.get('subfields', ['a'])
                    
                    for sf_code in subfield_codes:
                        if sf_code in ['ALL']:
                            # For "Anywhere" search, collect all text
                            values = [sf.value for sf in field.subfields if sf.value]
                            nkc_data[code].extend(values)
                        elif sf_code in ['07-10', '11-14', '35-37']:
                            # Handle fixed fields (008)
                            if tag == '008' and len(field.value()) > int(sf_code.split('-')[1]):
                                start, end = map(int, sf_code.split('-'))
                                nkc_data[code].append(field.value()[start:end+1])
                        else:
                            # Regular subfield
                            values = field.get_subfields(sf_code)
                            nkc_data[code].extend(values)
        
        # Remove empty entries
        return {code: values for code, values in nkc_data.items() if values}
    
    def import_record(self, record: Record) -> Optional[int]:
        """Process a single MARC record with NKC code extraction"""
        try:
            control_number = record.get_fields('001')
            control_number = control_number[0].value() if control_number else None
            
            if not control_number:
                logger.warning("Skipping record without 001")
                return None
            
            # Check for duplicates
            existing = self.db.query(BibliographicRecord).filter(
                BibliographicRecord.control_number == control_number
            ).first()
            if existing:
                logger.debug(f"Record {control_number} already exists")
                return existing.id
            
            # Extract NKC codes
            nkc_data = self.extract_nkc_codes(record)
            
            # --- Create the main record ---
            db_record = BibliographicRecord(
                control_number=control_number,
                leader=record.leader if record.leader else "",
                
                # Title (Code 4)
                title=self._get_nkc_value(nkc_data, 4, first=True),
                
                # Title series (Code 5)
                title_series=self._get_nkc_value(nkc_data, 5, first=True),
                
                # Uniform title (Code 6)
                uniform_title=self._get_nkc_value(nkc_data, 6, first=True),
                
                # Publication date (Codes 30, 31)
                publication_date=self._parse_date(
                    self._get_nkc_value(nkc_data, 31, first=True) or 
                    self._get_nkc_value(nkc_data, 30, first=True)
                ),
                publication_date_string=self._get_nkc_value(nkc_data, 31, first=True),
                
                # Publisher (Code 1018)
                publisher=self._get_nkc_value(nkc_data, 1018, first=True),
                
                # Place of publication (Code 59)
                place_of_publication=self._get_nkc_value(nkc_data, 59, first=True),
                
                # ISBN (Code 7)
                isbn=self._get_nkc_value(nkc_data, 7, first=True),
                
                # ISSN (Code 8)
                issn=self._get_nkc_value(nkc_data, 8, first=True),
                
                # National bibliography number (Code 48)
                national_bibliography_number=self._get_nkc_value(nkc_data, 48, first=True),
                
                # Language (Code 54)
                language_code=self._get_nkc_value(nkc_data, 54, first=True),
                
                # Geographic name (Code 58)
                geographic_name=self._get_nkc_value(nkc_data, 58, first=True),
                
                raw_marc_json=record.as_dict()
            )
            
            self.db.add(db_record)
            self.db.flush()
            
            # --- Process MARC fields with NKC codes ---
            for field in record.fields:
                if field.tag.startswith('00'):
                    continue
                
                nkc_codes = get_nkc_codes_for_tag(field.tag)
                
                db_field = MARCField(
                    record_id=db_record.id,
                    tag=field.tag,
                    ind1=field.indicator1 if hasattr(field, 'indicator1') else ' ',
                    ind2=field.indicator2 if hasattr(field, 'indicator2') else ' ',
                    nkc_codes=nkc_codes
                )
                self.db.add(db_field)
                self.db.flush()
                
                for code, value in field.subfields:
                    if value and value.strip():
                        db_subfield = MARCSubfield(
                            field_id=db_field.id,
                            code=code,
                            value=value.strip()
                        )
                        self.db.add(db_subfield)
            
            # --- Process authors (Codes 1, 2, 3, 1003, 1004, 1005, 1006) ---
            author_codes = {
                1: 'personal_name',
                2: 'corporate_name',
                3: 'conference_name'
            }
            
            for code, attr in author_codes.items():
                values = nkc_data.get(code, [])
                for value in values:
                    author_type = 'personal' if code == 1 else 'corporate' if code == 2 else 'conference'
                    db_author = Author(
                        record_id=db_record.id,
                        name=value,
                        author_type=author_type,
                        **{attr: value}
                    )
                    self.db.add(db_author)
            
            # --- Process subject headings (Codes 21, 5001) ---
            for value in nkc_data.get(21, []):
                db_subject = Subject(
                    record_id=db_record.id,
                    subject=value,
                    is_english_equivalent=False
                )
                self.db.add(db_subject)
            
            # English subject equivalents (Code 5001)
            for value in nkc_data.get(5001, []):
                db_subject = Subject(
                    record_id=db_record.id,
                    subject=value,
                    is_english_equivalent=True,
                    language='eng'
                )
                self.db.add(db_subject)
            
            # --- Process chronological terms (Code 5010) ---
            for value in nkc_data.get(5010, []):
                db_term = ChronologicalTerm(
                    record_id=db_record.id,
                    term=value
                )
                self.db.add(db_term)
            
            # --- Process formal descriptors (Code 5011) ---
            for value in nkc_data.get(5011, []):
                db_descriptor = FormalDescriptor(
                    record_id=db_record.id,
                    descriptor=value
                )
                self.db.add(db_descriptor)
            
            return db_record.id
            
        except Exception as e:
            logger.error(f"Error processing record: {e}")
            self.db.rollback()
            return None
    
    def _get_nkc_value(self, nkc_data: dict, code: int, first: bool = False) -> Optional[str]:
        """Get value(s) for an NKC code"""
        values = nkc_data.get(code, [])
        if not values:
            return None
        return values[0] if first else values
    
    def _parse_date(self, date_str: Optional[str]) -> Optional[datetime]:
        """Parse date string to datetime"""
        if not date_str:
            return None
        
        date_str = date_str.strip()
        
        # Try common patterns
        if len(date_str) == 4 and date_str.isdigit():
            try:
                return datetime(int(date_str), 1, 1)
            except ValueError:
                pass
        
        if len(date_str) == 6 and date_str.isdigit():
            try:
                return datetime(int(date_str[:4]), int(date_str[4:6]), 1)
            except ValueError:
                pass
        
        if len(date_str) == 8 and date_str.isdigit():
            try:
                return datetime(int(date_str[:4]), int(date_str[4:6]), int(date_str[6:8]))
            except ValueError:
                pass
        
        try:
            from dateutil import parser
            return parser.parse(date_str, fuzzy=True)
        except (ImportError, ValueError):
            logger.warning(f"Could not parse date: '{date_str}'")
            return None
    
    def import_file(self, filepath: str) -> Dict[str, int]:
        """Import a single MARCXML file"""
        logger.info(f"Starting import of {filepath}")
        
        try:
            records = pymarc.parse_xml_to_array(filepath)
            
            for record in records:
                self.stats["processed"] += 1
                record_id = self.import_record(record)
                
                if record_id:
                    self.stats["inserted"] += 1
                else:
                    self.stats["skipped"] += 1
                
                if self.stats["processed"] % self.batch_size == 0:
                    self.db.commit()
                    logger.info(f"Processed {self.stats['processed']}, inserted {self.stats['inserted']}")
            
            self.db.commit()
            logger.info(f"Completed {filepath}: {self.stats}")
            
        except Exception as e:
            logger.error(f"Error importing {filepath}: {e}")
            self.db.rollback()
            self.stats["errors"] += 1
        
        return self.stats


def import_nkc_xml_files(data_dir: str = "data/xml") -> Dict[str, int]:
    """Import all XML files with NKC support"""
    total_stats = {"processed": 0, "inserted": 0, "skipped": 0, "errors": 0}
    
    xml_files = glob.glob(os.path.join(data_dir, "*.xml"))
    
    if not xml_files:
        logger.warning(f"No XML files found in {data_dir}")
        return total_stats
    
    logger.info(f"Found {len(xml_files)} XML files to import")
    
    db = SessionLocal()
    importer = NKCImporter(db)
    
    for filepath in xml_files:
        stats = importer.import_file(filepath)
        for key in total_stats:
            total_stats[key] += stats[key]
    
    db.close()
    return total_stats


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Import MARCXML with NKC code support")
    parser.add_argument("--file", help="Single file to import")
    parser.add_argument("--data-dir", default="data/xml", help="Directory containing XML files")
    parser.add_argument("--batch-size", type=int, default=500, help="Batch size")
    
    args = parser.parse_args()
    
    if args.file:
        db = SessionLocal()
        importer = NKCImporter(db, args.batch_size)
        stats = importer.import_file(args.file)
        db.close()
    else:
        stats = import_nkc_xml_files(args.data_dir)
    
    print("\n=== NKC Import Summary ===")
    print(f"Total processed: {stats['processed']}")
    print(f"Successfully inserted: {stats['inserted']}")
    print(f"Skipped: {stats['skipped']}")
    print(f"Errors: {stats['errors']}")