import os
import glob
import csv
from bs4 import BeautifulSoup, Tag

def split_latin_names(text):
    """
    Split the comma-separated list of Latin names.
    Return a list of cleaned individual names.
    """
    if not text:
        return []
    # Split by commas, but also handle semicolons just in case
    parts = [p.strip() for p in text.replace(';', ',').split(',')]
    # Remove empty strings and trailing punctuation (.,;)
    cleaned = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        # Remove trailing punctuation that is not part of the name
        while p and p[-1] in ',.;:':
            p = p[:-1].strip()
        if p:
            cleaned.append(p)
    return cleaned

def parse_orbis_file(filepath):
    """
    Parse a single Orbis Latinus HTML file and return a list of tuples
    (latin_name_norm, modern_name).
    Each tuple represents one distinct Latin name variant.
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        html = f.read()

    soup = BeautifulSoup(html, 'html.parser')
    rows = []

    # Find all <b> tags that contain an <a> with a 'name' attribute
    for b_tag in soup.find_all('b'):
        # find <a> tag that has a 'name' attribute
        a_name = b_tag.find('a', attrs={'name': True})
        if not a_name:
            continue   # skip navigation bars

        # Raw content inside the <b> tag (including the <a>)
        latin_raw = b_tag.decode_contents().strip()

        # Full normalized text of the Latin name section
        latin_full_norm = b_tag.get_text(' ', strip=True)

        # Split into individual names
        variants = split_latin_names(latin_full_norm)

        # Collect modern name: everything after </b> until the next <p>
        modern_parts = []
        sibling = b_tag.next_sibling
        while sibling:
            # stop at next paragraph tag
            if isinstance(sibling, Tag) and sibling.name == 'p':
                break
            if isinstance(sibling, str):
                text = sibling.strip()
                if text:
                    modern_parts.append(text)
            else:
                # other tags (e.g., <a>, <br>)
                text = sibling.get_text(' ', strip=True)
                if text:
                    modern_parts.append(text)
            sibling = sibling.next_sibling

        modern_name = ' '.join(modern_parts).strip()

        # If no variants were found, still create one row with the full text
        if not variants:
            variants = [latin_full_norm]

        for variant in variants:
            rows.append((variant, modern_name))

    return rows

def process_folder(folder_path, output_csv):
    """
    Process all *.html files in folder_path and write a combined CSV.
    """
    pattern = os.path.join(folder_path, '*.html')
    html_files = glob.glob(pattern)

    if not html_files:
        print(f"No HTML files matching '*.html' found in {folder_path}")
        return

    all_rows = []
    for filepath in sorted(html_files):
        print(f"Processing {filepath}...")
        rows = parse_orbis_file(filepath)
        all_rows.extend(rows)

    # Write CSV
    with open(output_csv, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['latin_name_norm', 'modern_name'])
        writer.writerows(all_rows)

    print(f"CSV written to {output_csv} with {len(all_rows)} entries.")

if __name__ == '__main__':
    # Process the folder containing Orbis Latinus HTML files
    process_folder('orbis_latinus', 'orbis_latinus/orbis_latinus_all.csv')