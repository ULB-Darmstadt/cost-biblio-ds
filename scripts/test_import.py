# scripts/test_import.py
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.database import SessionLocal
from src.importer import import_xml_file

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/test_import.py <path/to/file.xml>")
        sys.exit(1)
    
    db = SessionLocal()
    stats = import_xml_file(sys.argv[1], db)
    db.close()
    
    print(f"Imported {stats['inserted']} records from {sys.argv[1]}")