"""Shared paths, constants, measure catalogue and JSON writer for the Healthscape pipeline."""
from __future__ import annotations

import json
import os
from pathlib import Path

os.environ.setdefault("POLARS_MAX_THREADS", "4")  # shared machine: threads <= 4

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
MANIFESTS = ROOT / "data" / "manifests"
CONTRACTS = ROOT / "data" / "contracts"
PUBLIC = ROOT / "site" / "public" / "data"
LEDGER = MANIFESTS / "cleaning_ledger.json"
MANIFEST = MANIFESTS / "raw_manifest.json"
SCHEMA_VERSION = "v1"
PIPELINE_VERSION = "1.0.0"

# Pinned vintages. A re-run must not silently drift: NHSN is weekly, so the series is cut at NHSN_CUTOFF.
POS_URL = "https://data.cms.gov/sites/default/files/2026-07/7780b4e3-4c4b-4811-8884-65ca23b7a4e8/Hospital_and_other.DATA.Q2_2026.csv"
POS_LAYOUT_URL = "https://data.cms.gov/sites/default/files/2023-07/0ca58d5d-7914-4532-b22d-41741d3e6151/P.QWB.POSQ.OTHER.LAYOUT.MAR23.pdf"
PLACES_ID, NHSN_ID = "swc5-untb", "ua7e-t2fy"
PLACES_URL = f"https://data.cdc.gov/api/views/{PLACES_ID}/rows.csv?accessType=DOWNLOAD"
NHSN_URL = f"https://data.cdc.gov/api/views/{NHSN_ID}/rows.csv?accessType=DOWNLOAD"
PEP_URL = "https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv"
GEO_URL = "https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_county_20m.zip"
NHSN_CUTOFF = "2026-10-03"  # last week ending date included (latest at build time)
NHSN_BREAKS = [("2024-05-01", "Mandate lapsed; reporting voluntary"), ("2024-11-01", "Current CMS-mandated reporting begins")]

# Instability policy (our documented choice, not a PLACES rule). Sensitivity is published in facts.json.
POP_SUPPRESSED = 50      # PLACES suppresses estimates for population < 50 (its own footnote)
POP_VERY_SMALL = 1_000
POP_SMALL = 5_000
WIDE_CI_FACTOR = 2.0     # CI width > 2x the national median width for that measure/type => wide_ci flag

# Status codes in estimates/*.json
STATUS = {0: "published", 1: "suppressed", 2: "not_published"}

# POS provider subtype groups (codes verified against the POS layout MAR23, PRVDR_CTGRY_SBTYP_CD)
POS_GENERAL_ACUTE = ["01", "06", "11", "28"]   # short term, children's, critical access, rural emergency
POS_SPECIALTY = ["02", "03", "04", "05", "07", "20", "22", "23", "24", "25", "26", "27"]
# null subtype = VA / military / other federal hospitals (PRVDR_NUM suffix F or military): group "federal_unclassified"
POS_REMAP_FIPS = {"51515": "51019"}  # Bedford city merged into Bedford County, VA (2013); the only documented remap

CATEGORIES = {"HLTHOUT": "Health outcomes", "PREVENT": "Prevention", "RISKBEH": "Health risk behaviors", "DISABILT": "Disability",
              "HLTHSTAT": "Health status", "SOCLNEED": "Health-related social needs"}
# id -> (short label, polarity hint). polarity is a presentation hint only (colour direction), not a clinical judgement.
BEN, ADV, NEU = "higher_is_beneficial", "higher_is_adverse", "neutral"
MEASURES = {
    "ARTHRITIS": ("Arthritis", ADV), "BPHIGH": ("High blood pressure", ADV), "CANCER": ("Cancer (non-skin) or melanoma", ADV),
    "CASTHMA": ("Current asthma", ADV), "CHD": ("Coronary heart disease", ADV), "COPD": ("COPD", ADV), "DEPRESSION": ("Depression", ADV),
    "DIABETES": ("Diagnosed diabetes", ADV), "HIGHCHOL": ("High cholesterol", ADV), "OBESITY": ("Obesity", ADV), "STROKE": ("Stroke", ADV),
    "TEETHLOST": ("All teeth lost (65+)", ADV),
    "ACCESS2": ("Lack of health insurance (18-64)", ADV), "BPMED": ("Taking BP medicine", BEN), "CHECKUP": ("Routine checkup", BEN),
    "CHOLSCREEN": ("Cholesterol screening", BEN), "COLON_SCREEN": ("Colorectal screening (45-75)", BEN), "DENTAL": ("Dental visit", BEN),
    "MAMMOUSE": ("Mammography (women 50-74)", BEN),
    "BINGE": ("Binge drinking", ADV), "CSMOKING": ("Current smoking", ADV), "LPA": ("No leisure-time physical activity", ADV), "SLEEP": ("Short sleep", ADV),
    "COGNITION": ("Cognitive disability", ADV), "DISABILITY": ("Any disability", ADV), "HEARING": ("Hearing disability", ADV),
    "INDEPLIVE": ("Independent living disability", ADV), "MOBILITY": ("Mobility disability", ADV), "SELFCARE": ("Self-care disability", ADV), "VISION": ("Vision disability", ADV),
    "GHLTH": ("Fair or poor health", ADV), "MHLTH": ("Frequent mental distress", ADV), "PHLTH": ("Frequent physical distress", ADV),
    "EMOTIONSPT": ("Lack of social/emotional support", ADV), "FOODINSECU": ("Food insecurity", ADV), "FOODSTAMP": ("Received food stamps", NEU),
    "HOUSINSECU": ("Housing insecurity", ADV), "LACKTRPT": ("Lack of reliable transportation", ADV), "LONELINESS": ("Loneliness", ADV),
    "SHUTUTILITY": ("Utility shut-off threat", ADV),
}
MEASURE_IDS = sorted(MEASURES)
TYPES = ("crude", "age_adjusted")  # the two typed fields; they are never mixed (analytics/rates.py)
PLACES_TYPE = {"Crude prevalence": "crude", "Age-adjusted prevalence": "age_adjusted"}

# Verbatim from the Socrata dataset description (swc5-untb); checked for banned dashes by tests.
PLACES_CAVEAT_MODEL = "This dataset contains model-based county estimates."
PLACES_CAVEAT_NO_EVAL = ("Because the small area model cannot detect effects due to local interventions, users are cautioned against "
                         "using these estimates for program or policy evaluations.")


def write_json(path: Path, obj, compact: bool = True) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    s = json.dumps(obj, separators=(",", ":"), sort_keys=True, allow_nan=False) if compact else json.dumps(obj, indent=2, sort_keys=True, allow_nan=False)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(s + "\n")
    os.replace(tmp, path)
    return len(s) + 1
