# src/nkc_mappings.py
"""
Mappings from NKC codes to MARC21 fields and subfields
Based on Czech library standards (NKC, CNB, SKC, KKL, SLK, STT, AUT)
"""

NKC_MAPPINGS = {
    1: {
        'description': 'Personal name',
        'fields': ['100', '400', '600', '700', '800'],
        'subfields': ['a', 'b', 'c', 'd', 'q'],
        'database': 'ALL'
    },
    2: {
        'description': 'Corporate name',
        'fields': ['110', '410', '610', '710', '810'],
        'subfields': ['a', 'b', 'c', 'd'],
        'database': 'ALL'
    },
    3: {
        'description': 'Conference name',
        'fields': ['111', '411', '611', '711', '811'],
        'subfields': ['a', 'c', 'd', 'e'],
        'database': 'ALL'
    },
    4: {
        'description': 'Title',
        'fields': ['245', '246', '247', '730'],
        'subfields': ['a', 'b', 'n', 'p'],
        'database': 'ALL'
    },
    5: {
        'description': 'Title series',
        'fields': ['440', '490', '800', '810', '811', '830'],
        'subfields': ['a', 'v', 'x', 'y', 'z'],
        'database': 'ALL'
    },
    6: {
        'description': 'Unified title',
        'fields': ['240', '243', '730'],
        'subfields': ['a', 'd', 'f', 'h', 'l', 'm', 'n', 'p', 'r', 's', 't'],
        'database': 'AUT'
    },
    7: {
        'description': 'ISBN',
        'fields': ['020'],
        'subfields': ['a', 'z'],
        'database': 'ALL'
    },
    8: {
        'description': 'ISSN',
        'fields': ['022'],
        'subfields': ['a', 'l', 'y', 'z'],
        'database': 'ALL'
    },
    12: {
        'description': 'Control number - local',
        'fields': ['001', '035'],
        'subfields': ['a'],
        'database': 'ALL'
    },
    21: {
        'description': 'Subject heading',
        'fields': ['600', '610', '611', '630', '650', '651', '653', '654', '655', '656', '657', '658', '662'],
        'subfields': ['a', 'b', 'c', 'd', 'v', 'x', 'y', 'z'],
        'database': 'ALL'
    },
    30: {
        'description': 'Date',
        'fields': ['008'],
        'subfields': ['07-10', '11-14'],
        'database': 'ALL'
    },
    31: {
        'description': 'Date of publication',
        'fields': ['260', '264'],
        'subfields': ['c'],
        'database': 'ALL'
    },
    48: {
        'description': 'National bibliography number',
        'fields': ['015'],
        'subfields': ['a'],
        'database': 'ALL'
    },
    54: {
        'description': 'Code - language',
        'fields': ['008', '041'],
        'subfields': ['35-37', 'a'],
        'database': 'ALL'
    },
    58: {
        'description': 'Name geographic',
        'fields': ['043', '651'],
        'subfields': ['a', 'c', 'z'],
        'database': 'AUT'
    },
    59: {
        'description': 'Place of publication',
        'fields': ['260', '264'],
        'subfields': ['a'],
        'database': 'ALL'
    },
    1003: {
        'description': 'Author',
        'fields': ['100', '110', '111', '700', '710', '711'],
        'subfields': ['a', 'b', 'c', 'd'],
        'database': 'ALL'
    },
    1004: {
        'description': 'Author (personal name)',
        'fields': ['100', '700'],
        'subfields': ['a', 'b', 'c', 'd', 'q'],
        'database': 'ALL'
    },
    1005: {
        'description': 'Author (corporate name)',
        'fields': ['110', '710'],
        'subfields': ['a', 'b', 'c', 'd'],
        'database': 'ALL'
    },
    1006: {
        'description': 'Author (conference name)',
        'fields': ['111', '711'],
        'subfields': ['a', 'c', 'd', 'e'],
        'database': 'ALL'
    },
    1007: {
        'description': 'Identifier - standard',
        'fields': ['020', '022', '024', '028'],
        'subfields': ['a', 'b', 'z'],
        'database': 'ALL'
    },
    1018: {
        'description': 'Name of publisher',
        'fields': ['260', '264'],
        'subfields': ['b'],
        'database': 'ALL'
    },
    1032: {
        'description': 'System number',
        'fields': ['001', '035'],
        'subfields': ['a'],
        'database': 'ALL'
    },
    1035: {
        'description': 'Anywhere',
        'fields': ['ALL'],
        'subfields': ['ALL'],
        'database': 'ALL'
    },
    5001: {
        'description': 'Subject heading - English equivalent',
        'fields': ['650'],
        'subfields': ['a'],
        'database': 'NKC, AUT'
    },
    5010: {
        'description': 'Chronological term',
        'fields': ['648'],
        'subfields': ['a'],
        'database': 'AUT'
    },
    5011: {
        'description': 'Formal descriptor',
        'fields': ['655'],
        'subfields': ['a'],
        'database': 'NKC, AUT'
    }
}


# Helper function to get NKC codes for a MARC tag
def get_nkc_codes_for_tag(tag: str) -> list:
    """Return NKC codes that map to a given MARC tag"""
    codes = []
    for code, mapping in NKC_MAPPINGS.items():
        if tag in mapping['fields']:
            codes.append(code)
    return codes


# Helper function to get MARC tags for an NKC code
def get_marc_tags_for_code(code: int) -> list:
    """Return MARC tags that map to a given NKC code"""
    mapping = NKC_MAPPINGS.get(code)
    return mapping['fields'] if mapping else []