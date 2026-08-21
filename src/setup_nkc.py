# scripts/setup_nkc.py
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.database import engine
from src.models import Base
from src.nkc_mappings import NKC_MAPPINGS

def setup_nkc_database():
    """Create tables and load NKC mappings"""
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("Tables created successfully!")
    
    print("\nNKC Code Mappings loaded:")
    for code, mapping in NKC_MAPPINGS.items():
        print(f"  {code}: {mapping['description']}")
    
    print(f"\nTotal: {len(NKC_MAPPINGS)} NKC codes mapped")

if __name__ == "__main__":
    setup_nkc_database()