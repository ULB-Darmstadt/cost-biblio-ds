# scripts/create_tables.py
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


from src.database import engine
from src.models import Base

if __name__ == "__main__":
    # in scripts/create_tables.py
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("Tables created successfully!")