# cost-biblio-ds
A database compiled out of bibliographical datasets related to Central Europe (COST action)

[COST Action](https://img.shields.io/badge/COST-CA23137-blue)

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)

![Docker](https://img.shields.io/badge/Docker-20.10+-blue.svg)

![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-blue.svg)

This project collects, processes, and stores bibliographic metadata from Central European libraries as part of **COST Action CA23137 – *Print Culture and Public Spheres in Central Europe (1500–1800)* (PCPSce)**.

The pipeline uses Python for data processing, PostgreSQL for data storage, and Docker for easy deployment and reproducibility.

---

## Table of Contents

- [About the Project](https://app.notion.com/p/Central-European-Bibliographic-Data-Pipeline-3c2cba9302b280a69b91c73261add3b1?pvs=21)
- [Data Sources](https://app.notion.com/p/Central-European-Bibliographic-Data-Pipeline-3c2cba9302b280a69b91c73261add3b1?pvs=21)
- [Prerequisites](https://app.notion.com/p/Central-European-Bibliographic-Data-Pipeline-3c2cba9302b280a69b91c73261add3b1?pvs=21)
- [Setup](https://app.notion.com/p/Central-European-Bibliographic-Data-Pipeline-3c2cba9302b280a69b91c73261add3b1?pvs=21)
- [Project Structure](https://app.notion.com/p/Central-European-Bibliographic-Data-Pipeline-3c2cba9302b280a69b91c73261add3b1?pvs=21)
- [Data Preparation Pipeline (Stage 1)](https://app.notion.com/p/Central-European-Bibliographic-Data-Pipeline-3c2cba9302b280a69b91c73261add3b1?pvs=21)
- [Loading the Data (Stage 2)](https://app.notion.com/p/Central-European-Bibliographic-Data-Pipeline-3c2cba9302b280a69b91c73261add3b1?pvs=21)
- [Database Schema](https://app.notion.com/p/Central-European-Bibliographic-Data-Pipeline-3c2cba9302b280a69b91c73261add3b1?pvs=21)
- [Quick Start (Pre-loaded Dump)](https://app.notion.com/p/Central-European-Bibliographic-Data-Pipeline-3c2cba9302b280a69b91c73261add3b1?pvs=21)
- [Citation](https://app.notion.com/p/Central-European-Bibliographic-Data-Pipeline-3c2cba9302b280a69b91c73261add3b1?pvs=21)
- [Acknowledgments](https://app.notion.com/p/Central-European-Bibliographic-Data-Pipeline-3c2cba9302b280a69b91c73261add3b1?pvs=21)
- [License](https://app.notion.com/p/Central-European-Bibliographic-Data-Pipeline-3c2cba9302b280a69b91c73261add3b1?pvs=21)
- [Contact](https://app.notion.com/p/Central-European-Bibliographic-Data-Pipeline-3c2cba9302b280a69b91c73261add3b1?pvs=21)

---

## About the Project

COST Action CA23137 (2024–2028) investigates the interactions between the pre-modern media revolution through printing and the emergence of public spheres in Central Europe from 1500 to 1800.

This project contributes to the Action by:

- Collecting bibliographic metadata from Central European library catalogues
- Processing and normalising the data into a consistent format
- Reconciling place names against authority files (GeoNames)
- Loading the processed data into a PostgreSQL database for querying and analysis
- Making the collected dataset available to other researchers in the COST network

The dataset includes bibliographic records of early modern printed books, periodicals, and other material from the period **1500–1800**.

---

## Data Sources

The bibliographic data was collected from the following Central European libraries and catalogues:

| Library Code | Library Name | Data Format | Date Range |
| --- | --- | --- | --- |
| `LTNL` | Lithuanian National Library | CSV | 1501-1800 |
| `VD17` | VD17 (German 17th-century prints) | CSV | 1601–1700 |
| `SKC` | Slovak National Library | MARCXML | 1501-1800 |
| `NLL` | National Library of Latvia | MARCXML | 1501-1800 |
| `CNB` | Czech National Library | MARCXML | 1501-1800 |
| `SNK` | Slovak National Library | MARCXML | 1501-1800 |
| `ERARA` | e-rara is the portal for digitised printed works from Swiss libraries | MARCXML | 1501-1800 |

**Date of data collection:** `July 2026`

**Data access:** The raw data was exported from the respective libraries' catalogues. For reproduction, please contact the respective institutions or use their public API interfaces.

---

## Prerequisites

Before you begin, ensure you have the following installed:

- **Docker** (version 20.10 or later) and **Docker Compose** (version 2.0 or later)
- **Git** (for cloning the repository)
- **Python** 3.9 or higher (for running the processing and loading scripts)
- **PostgreSQL** 16 (provided by Docker – no local installation required)

---

## Setup

### 1. Clone the repository

```bash
git clone <https://github.com/ULB-Darmstadt/cost-biblio-ds.git>
cd cost-biblio-ds
```

### 2. Configure environment variables

Copy the example environment file and edit it with your desired credentials:

```bash
cp .env.example .env
```

Open `.env` and set the following variables:

```
# PostgreSQL Database
DB_USER=your_username
DB_PASSWORD=your_strong_password
DB_NAME=your_database_name
DB_PORT=5432

# pgAdmin (optional web interface)
PGADMIN_EMAIL=admin@example.com
PGADMIN_PASSWORD=your_admin_password
PGADMIN_PORT=8080
```

### 3. Start the database container

```bash
docker compose up -d
```

This will:

- Start a PostgreSQL 16 container with the credentials from your `.env` file
- Start a pgAdmin 4 container for web-based database management (accessible at `http://localhost:8080`)
- Create a Docker volume named `postgres_data` to persist your database

Wait for the health check to pass (this may take 10–15 seconds). You can verify the container is running:

```bash
docker compose ps
```

## Project Structure

```
library-db/
├── .vscode/                        # VS Code workspace settings
├── .env                            # Environment variables (excluded from Git)
├── .env.example                    # Template for environment variables
├── .gitignore                      # Files excluded from version control
├── collected_data.sql              # SQL dump with all harvested data (quick start)
├── docker-compose.yml              # Docker Compose configuration
├── requirements.txt                # Python dependencies
├── README.md                       # This file
│
├── data/                           # All data files
│   ├── authority/                  # Authority files for reconciliation
│   │   ├── authors_authority.csv
│   │   ├── authors_mapping.csv
│   │   ├── places_authority.csv
│   │   └── places_mapping.csv
│   │
│   ├── backup/                     # Source bibliographic data (original exports)
│   │   └── csv/
│   │       ├── lithuania.csv       (LTNL library)
│   │       └── VD17-Dump-csv.csv   (VD17 library)
│   │
│   ├── data_preparation/           # Data processing pipeline stages
│   │   ├── 01_input/               # Raw input files (MARCXML, CSV, etc.)
│   │   ├── 02_extracted/           # Extracted structured data
│   │   ├── 03_normalized/          # Normalized fields (titles, authors)
│   │   ├── 04_latin_mapping/       # Geographic mapping via Orbis Latinus
│   │   ├── 05_reconciled/          # Reconciled authorities (VIAF, etc.)
│   │   ├── 06_curated/             # Final curated, load-ready files
│   │   └── orbis_latinus/          # Orbis Latinus gazetteer data
│   │
│   └── xml/                        # MARCXML exports from various libraries
│       ├── skc/                    (SKC library - multiple XML files)
│       ├── skc_2/                  (SKC library - additional files)
│       ├── 40895279_filtered.xml   (NLL library)
│       ├── 40896840_filtered.xml   (NLL library)
│       ├── 40896946_filtered.xml   (NLL library)
│       ├── 41022883_filtered.xml   (NLL library)
│       ├── cnb.filtered.xml        (CNB library)
│       ├── erara_records.marcxml   (ERA collection)
│       └── export_filtered.xml     (SNK library)
│
├── migrations/                     # Database migration scripts
│
├── scripts/                        # Data processing scripts
│   ├── 01_extract_csv.py
│   ├── 01_extract.py
│   ├── 02_normalize.py
│   ├── 03_map_places_orbis_only.py
│   ├── 04_reconcile.py
│   ├── 05_generate_load_files.py
│   ├── 06_link_bibliographic_records.py
│   ├── create_tables.py            # Creates database schema
│   ├── insert_libraries.sql        # Inserts library metadata
│   ├── parse_orbis_latinus.py
│   └── test_import.py
│
├── src/                            # Database loading engine
│   ├── config.py                   # Configuration settings
│   ├── database.py                 # Database connection handler
│   ├── import_csv.py               # Load CSV files to database
│   ├── importer_marcxml.py         # Load MARCXML files
│   ├── importer_nkc.py             # Load NKC-specific data
│   ├── load_authorities.py         # Load authority records
│   ├── models.py                   # SQLAlchemy ORM models
│   ├── nkc_mappings.py             # NKC field mappings
│   └── setup_nkc.py                # NKC setup script
```

---

## Data Preparation Pipeline (Stage 1)

The `data_preparation/` folder contains the full processing history of your bibliographic data. Each numbered folder represents a stage in the transformation pipeline:

| Stage | Folder | Description |
| --- | --- | --- |
| 1 | `01_input/` | Raw data as exported from the source libraries (MARCXML, CSV, etc.). |
| 2 | `02_extracted/` | Structured data extracted from the raw files (e.g., parsed MARC into tabular format). |
| 3 | `03_normalized/` | Normalized fields: author names cleaned, titles normalised. |
| 4 | `04_latin_mapping/` | Geographic data enriched using Orbis Latinus gazetteer. |
| 5 | `05_reconciled/` | Authority reconciliation: places matched against GND/GeoNames. |
| 6 | `06_curated/` | **Final curated files**, ready to be loaded into the database. |

The processing pipeline is executed by the numbered scripts in the `scripts/` folder (e.g., `02_normalize.py` reads from `02_extracted/` and writes to `03_normalized/`).

---

## Loading the Data (Stage 2)

Once your database container is running (`docker compose up -d`), you can load the collected bibliographic data using the following steps.

### Step 1: Enable the PostgreSQL Trigram Extension

This extension enables fuzzy text search, essential for matching author and place names:

```bash
docker exec -it library-postgres psql -U library_admin -d library_db -c "CREATE EXTENSION IF NOT EXISTS pg_trgm;"
```

### Step 2: Create the Database Tables

```bash
python scripts/create_tables.py
```

### Step 3: Insert Library Metadata

This loads the list of contributing libraries into a reference table:

**Linux / macOS / Git Bash (WSL):**

```bash
docker exec -i library-postgres psql -U library_admin -d library_db < scripts/insert_libraries.sql
```

**Windows (Command Prompt / PowerShell):**

```bash
docker exec -i library-postgres psql -U library_admin -d library_db -f scripts/insert_libraries.sql
```

### Step 4: Load Authority Files (Authors & Places)

These files reconcile variant spellings and map them to canonical entries:

```bash
python -c "from src.load_authorities import *; load_authors_authority('data/authority/authors_authority.csv'); load_authors_mapping('data/authority/authors_mapping.csv'); load_places_authority('data/authority/places_authority.csv'); load_places_mapping('data/authority/places_mapping.csv')"
```

### Step 5: Import Bibliographic Records

The following commands import records using two parameters: the file directory and the code of the library that was previously inserted in Step 3. Run the following commands to load data from all contributing libraries:

**CSV Imports:**

```bash
python -m src.import_csv --file data/backup/csv/lithuania.csv --library LTNL --delimiter ";"
python -m src.import_csv --file data/backup/csv/VD17-Dump-csv.csv --library VD17
```

**MARCXML Imports (batch directories vs single files):**

```bash
# SKC (multiple XML files in a directory)
python -m src.importer_marcxml --data-dir data/xml/skc --library SKC

# NLL (single XML files)
python -m src.importer_marcxml --file data/xml/40895279_filtered.xml --library NLL
python -m src.importer_marcxml --file data/xml/40896840_filtered.xml --library NLL
python -m src.importer_marcxml --file data/xml/40896946_filtered.xml --library NLL
python -m src.importer_marcxml --file data/xml/41022883_filtered.xml --library NLL

# CNB (single XML file)
python -m src.importer_marcxml --file data/xml/cnb.filtered.xml --library CNB

# SNK (single XML file)
python -m src.importer_marcxml --file data/xml/export_filtered.xml --library SNK
```

---

## Database Schema

The database consists of 8 main tables that store bibliographic records, authority data, and mappings from raw strings to canonical entities.

### Entity-Relationship Diagram (Conceptual)

```mermaid
erDiagram
    SOURCE_LIBRARIES ||--o{ BIBLIOGRAPHIC_RECORDS : "provides"
    BIBLIOGRAPHIC_RECORDS }o--|| AUTHORITY_PLACES : "resolved_to"
    BIBLIOGRAPHIC_RECORDS }o--o{ AUTHORITY_AUTHORS : "has"
    BIBLIOGRAPHIC_RECORDS }o--o{ SUBJECTS : "categorised_by"

    AUTHORITY_AUTHORS ||--o{ AUTHOR_MAPPINGS : "maps"
    AUTHORITY_PLACES ||--o{ PLACE_MAPPINGS : "maps"

    SOURCE_LIBRARIES {
        int id PK
        text name
        string code UK
        text description
        text website
    }

    BIBLIOGRAPHIC_RECORDS {
        int id PK
        text title
        text subtitle
        text place_of_publication
        date publication_date
        string publication_date_string
        text language
        text edition
        string identifier
        text type_of_piece
        text other_people_mentioned
        text other_publication_info
        json raw_data
        int source_library_id FK
        int place_id FK
    }

    AUTHORITY_PLACES {
        int id PK
        string wikidata_id UK
        string geonames_id UK
        float latitude
        float longitude
        string country_qid
        text preferred_name_en
    }

    AUTHORITY_AUTHORS {
        int id PK
        string viaf_id UK
        text preferred_name_en
    }

    SUBJECTS {
        int id PK
        text subject UK
    }

    AUTHOR_MAPPINGS {
        int id PK
        text raw_string UK
        int author_id FK
    }

    PLACE_MAPPINGS {
        int id PK
        text raw_string UK
        int place_id FK
    }
```

### Table Descriptions

| Table | Description |
| --- | --- |
| **`source_libraries`** | Reference table for all contributing libraries. Contains name, code (e.g., `CNB`, `NLL`), description, and website URL. |
| **`bibliographic_records`** | Main table holding all bibliographic metadata. Each record represents a printed work (book, periodical, etc.) from the period 1500–1800. |
| **`authority_authors`** | Canonical author authority file. Contains VIAF ID and preferred English name for each unique author. |
| **`author_mappings`** | Maps raw author name strings (as they appear in source data) to canonical `authority_authors` entries. |
| **`authority_places`** | Canonical place authority file. Contains Wikidata ID, GeoNames ID, coordinates, and preferred English name for each unique place. |
| **`place_mappings`** | Maps raw place name strings (as they appear in source data) to canonical `authority_places` entries. |
| **`subjects`** | Subject authority file. Unique subject headings used across records. |
| **`record_subject_association`** | Many-to-many association table linking `bibliographic_records` to `subjects`. |
| **`record_author_association`** | Many-to-many association table linking `bibliographic_records` to `authority_authors`. |

### Key Fields in `bibliographic_records`

| Field | Type | Description |
| --- | --- | --- |
| `id` | Integer | Primary key |
| `title` | Text | Main title of the work (indexed for search) |
| `subtitle` | Text | Subtitle or additional title information |
| `authors` | Relationship | Many-to-many relationship to `authority_authors` via association table |
| `other_people_mentioned` | Text | Free-text field for other persons named in the record (e.g., dedicatees, printers) |
| `place_of_publication` | Text | Raw place string (e.g., "Praha", "Vienna") – mapped to `place_id` via `place_mappings` |
| `publication_date` | Date | Normalised publication date (indexed) |
| `publication_date_string` | String(100) | Original date string from source data |
| `other_publication_info` | Text | Additional publication information (e.g., printer, publisher) |
| `language` | String(20) | Language code (ISO 639) – indexed |
| `edition` | Text | Edition statement |
| `identifier` | String(100) | Source-specific identifier (e.g., NKC record ID) – indexed |
| `subjects` | Relationship | Many-to-many relationship to `subjects` via association table |
| `type_of_piece` | String(50) | Material type (e.g., "monograph", "periodical") |
| `source_library_id` | Integer(FK) | Foreign key to `source_libraries` |
| `place_id` | Integer(FK) | Foreign key to `authority_places` (resolved canonical place) |
| `raw_data` | JSON | Original raw metadata from source (for provenance and debugging) |

### Key Indexes

The following columns are indexed for query performance:

- `bibliographic_records.title`
- `bibliographic_records.publication_date`
- `bibliographic_records.language`
- `bibliographic_records.identifier`
- `bibliographic_records.source_library_id`
- `authority_authors.preferred_name_en`
- `authority_places.preferred_name_en`
- `subjects.subject`
- `author_mappings.raw_string`
- `place_mappings.raw_string`

### Example Queries

**Find all records published in Prague between 1600 and 1650:**

```sql
SELECT title, publication_date, place_of_publication
FROM bibliographic_records
WHERE publication_date BETWEEN '1600-01-01' AND '1650-12-31'
  AND place_id = (SELECT id FROM authority_places WHERE preferred_name_en = 'Prague');
```

**Find all works by a specific author:**

```sql
SELECT br.title, br.publication_date, sl.code as library
FROM bibliographic_records br
JOIN record_author_association raa ON br.id = raa.record_id
JOIN authority_authors aa ON raa.author_id = aa.id
JOIN source_libraries sl ON br.source_library_id = sl.id
WHERE aa.preferred_name_en ILIKE '%Comenius%';
```

**Count records by language:**

```sql
SELECT language, COUNT(*) as count
FROM bibliographic_records
GROUP BY language
ORDER BY count DESC;
```

---

## Quick Start (Pre-loaded Dump)

If you just want to query the final dataset **without running the entire processing pipeline**, import the pre-generated SQL dump:

```bash
# After starting Docker (docker compose up -d)
docker exec -i library-postgres psql -U library_admin -d library_db < collected_data.sql
```

This creates all tables and populates them with the complete bibliographic data from all Central European libraries.

---

## Acknowledgments

This project is part of **COST Action CA23137 – *Print Culture and Public Spheres in Central Europe (1500–1800)* (PCPSce)**.

The Action is supported by the European Cooperation in Science and Technology (COST), which is a funding agency for research and innovation networks.

We thank the following institutions for providing access to their bibliographic data:

- Lithuanian National Library
- National Library of Latvia
- Czech National Library
- Slovak National Library
- VD17 (German 17th-century prints project)

We also acknowledge the contributions of all COST Action CA23137 members and the open-source community.

---

## License

This project is licensed under the MIT License – see the [LICENSE](https://app.notion.com/p/LICENSE) file for details.

---

## Contact

For questions about the data, the code, or the COST Action:

- **Maintainer:** Prof. Dr. Thomas Stäcker
- **Email:** [direktion@ulb.tu-darmstadt.de](mailto:direktion@ulb.tu-darmstadt.de)
- **COST Action:** [https://www.cost.eu/actions/CA23137/](https://www.cost.eu/actions/CA23137/)