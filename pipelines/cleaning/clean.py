"""Raw -> data/interim/*.parquet with an accounted ledger (data/manifests/cleaning_ledger.json).

Every dropped row is counted with a reason. Nothing is imputed: PLACES suppressed values stay null.
"""
from __future__ import annotations

import io
import zipfile

import polars as pl
import shapefile  # pyshp

from pipelines.common import (INTERIM, LEDGER, MEASURES, NHSN_CUTOFF, PLACES_TYPE, POS_GENERAL_ACUTE, POS_REMAP_FIPS, RAW, write_json)

POS_COLS = ["PRVDR_NUM", "PRVDR_CTGRY_CD", "PRVDR_CTGRY_SBTYP_CD", "PGM_TRMNTN_CD", "FAC_NAME", "STATE_CD", "FIPS_STATE_CD", "FIPS_CNTY_CD",
            "BED_CNT", "CRTFD_BED_CNT", "ST_ADR", "ZIP_CD"]
NHSN_COLS = {"Week Ending Date": "week", "Geographic aggregation": "region", "Number of Inpatient Beds": "beds", "Number of Inpatient Beds Occupied": "occupied",
             "Number of ICU Beds": "icu_beds", "Number of ICU Beds Occupied": "icu_occupied", "Number Hospitals Reporting Number of Inpatient Beds": "hospitals_reporting_beds"}
STATES51 = ("AK AL AR AZ CA CO CT DC DE FL GA HI IA ID IL IN KS KY LA MA MD ME MI MN MO MS MT NC ND NE NH NJ NM NV NY OH OK OR PA RI SC SD TN TX UT VA VT WA WI WV WY").split()
TERRITORIES = ["AS", "GU", "MP", "PR", "VI"]


def step(led, name, src, rows_in, rows_out, reason="", **extra):
    led.append({"step": name, "source": src, "rows_in": int(rows_in), "rows_out": int(rows_out), "dropped": int(rows_in - rows_out), "reason": reason, **extra})


def clean_places(led):
    p = pl.read_csv(RAW / "places/places_county_2025.csv", infer_schema_length=0)
    n0 = p.height
    us = p.filter(pl.col("LocationID") == "59")
    us.select(pl.col("MeasureId").alias("measure_id"), pl.col("Data_Value_Type").replace_strict(PLACES_TYPE).alias("type"), pl.col("Year").cast(pl.Int32).alias("year"),
              pl.col("Data_Value").cast(pl.Float64).alias("value"), "Data_Value_Footnote_Symbol", "Data_Value_Footnote").write_parquet(INTERIM / "places_us.parquet")
    p = p.filter(pl.col("LocationID") != "59")
    step(led, "places_drop_national_row", "places", n0, p.height, "LocationID 59 = US national row; kept separately for reconciliation only", us_rows=us.height)
    assert set(p["Data_Value_Type"].unique()) == set(PLACES_TYPE), "unknown Data_Value_Type"
    assert set(p["MeasureId"].unique()) == set(MEASURES), "measure catalogue mismatch"
    q = p.select(
        pl.col("LocationID").alias("fips"), pl.col("StateAbbr").alias("state"), pl.col("LocationName").alias("county"), pl.col("MeasureId").alias("measure_id"),
        pl.col("Data_Value_Type").replace_strict(PLACES_TYPE).alias("type"), pl.col("Year").cast(pl.Int32).alias("year"), pl.col("Data_Value").cast(pl.Float64).alias("value"),
        pl.col("Low_Confidence_Limit").cast(pl.Float64).alias("low"), pl.col("High_Confidence_Limit").cast(pl.Float64).alias("high"),
        pl.col("Data_Value_Footnote_Symbol").alias("symbol"), pl.col("Data_Value_Footnote").alias("footnote"),
        pl.col("TotalPopulation").cast(pl.Int64).alias("pop"), pl.col("TotalPop18plus").cast(pl.Int64).alias("pop18"), pl.col("Data_Value_Unit").alias("unit"))
    assert q["unit"].unique().to_list() == ["%"]
    assert q.select(pl.struct("fips", "measure_id", "type").is_duplicated().any()).item() is False, "duplicate (fips, measure, type)"
    nulls = q.filter(pl.col("value").is_null())
    assert (nulls["symbol"] == "*").all() and nulls.height == (q["symbol"] == "*").sum(), "null value must coincide with the '*' suppression footnote"
    assert q.filter(pl.col("value").is_not_null() & (pl.col("low").is_null() | pl.col("high").is_null())).height == 0
    assert q.filter(pl.col("value").is_not_null() & ((pl.col("value") < pl.col("low") - 1e-9) | (pl.col("value") > pl.col("high") + 1e-9))).height == 0, "value outside its own limits"
    assert q.group_by("fips").agg(pl.col("pop").n_unique()).get_column("pop").max() == 1
    q.write_parquet(INTERIM / "places.parquet")
    step(led, "places_typed", "places", q.height, q.height, "typed crude / age_adjusted; unit check; unique key; null<=>'*'; value within limits",
         suppressed_rows=nulls.height, suppressed_locations=sorted(nulls["fips"].unique().to_list()), counties=q["fips"].n_unique(),
         rows_by_type={t: int((q["type"] == t).sum()) for t in ("crude", "age_adjusted")})


def clean_pep(led):
    pe = pl.read_csv(RAW / "pep/co-est2025-alldata.csv", encoding="utf8-lossy", infer_schema_length=0,
                     columns=["SUMLEV", "STATE", "COUNTY", "STNAME", "CTYNAME", "POPESTIMATE2023", "POPESTIMATE2025"])
    c = pe.filter(pl.col("SUMLEV") == "050").select((pl.col("STATE") + pl.col("COUNTY")).alias("fips"), pl.col("STATE").alias("state_fips"), pl.col("STNAME").alias("state_name"),
                                                    pl.col("CTYNAME").alias("county_name"), pl.col("POPESTIMATE2023").cast(pl.Int64).alias("pop2023"), pl.col("POPESTIMATE2025").cast(pl.Int64).alias("pop2025"))
    s = pe.filter(pl.col("SUMLEV") == "040").select(pl.col("STATE").alias("state_fips"), pl.col("STNAME").alias("state_name"), pl.col("POPESTIMATE2023").cast(pl.Int64).alias("pop2023"), pl.col("POPESTIMATE2025").cast(pl.Int64).alias("pop2025"))
    assert c["fips"].is_unique().all() and c.height == 3144 and s.height == 51
    c.write_parquet(INTERIM / "pep_county.parquet")
    s.write_parquet(INTERIM / "pep_state.parquet")
    step(led, "pep_levels", "pep", pe.height, c.height + s.height, "kept SUMLEV 050 (county) and 040 (state); the file has no other levels", counties=c.height, states=s.height)


def clean_pos(led, valid_fips, fips_state):
    pos = pl.read_csv(RAW / "pos/Hospital_and_other.DATA.Q2_2026.csv", columns=POS_COLS, infer_schema_length=0, encoding="utf8-lossy")
    n0 = pos.height
    h = pos.filter(pl.col("PRVDR_CTGRY_CD") == "01")
    act = h.filter(pl.col("PGM_TRMNTN_CD") == "00").with_columns(
        beds=pl.col("BED_CNT").cast(pl.Int64, strict=False), cert=pl.col("CRTFD_BED_CNT").cast(pl.Int64, strict=False),
        fips=(pl.col("FIPS_STATE_CD") + pl.col("FIPS_CNTY_CD")).replace(POS_REMAP_FIPS), sub=pl.col("PRVDR_CTGRY_SBTYP_CD"))
    assert act["PRVDR_NUM"].is_unique().all()
    remapped = int((pl.Series((act["FIPS_STATE_CD"] + act["FIPS_CNTY_CD"]).to_list()).is_in(list(POS_REMAP_FIPS))).sum())
    foreign = act.filter(pl.col("STATE_CD").is_in(["CN", "MX"]))
    terr = act.filter(pl.col("STATE_CD").is_in(TERRITORIES))
    scope = act.filter(~pl.col("STATE_CD").is_in(["CN", "MX"] + TERRITORIES))
    assert set(scope["STATE_CD"].unique()) <= set(STATES51), sorted(set(scope["STATE_CD"].unique()) - set(STATES51))
    nb = int(scope["beds"].is_null().sum())
    scope = scope.with_columns(pl.col("beds").fill_null(0).alias("beds_f"), pl.col("cert").fill_null(0).alias("cert_f"))  # null bed field = no beds reported; counted in ledger
    scope = scope.with_columns(
        group=pl.when(pl.col("sub").is_in(POS_GENERAL_ACUTE)).then(pl.lit("general_acute")).when(pl.col("sub").is_null()).then(pl.lit("federal_unclassified")).otherwise(pl.lit("specialty")),
        county_ok=pl.col("fips").is_in(list(valid_fips)).fill_null(False))
    reasons = []
    un = scope.filter(~pl.col("county_ok"))
    for lab, expr in (("CT legacy county codes (09001-09015) vs planning regions", (pl.col("STATE_CD") == "CT")),
                      ("FIPS county code missing", pl.col("fips").is_null()),
                      ("county code not in the 3,144-county set (other)", ~(pl.col("STATE_CD") == "CT") & pl.col("fips").is_not_null())):
        u = un.filter(expr)
        reasons.append({"reason": lab, "hospitals": u.height, "beds": int(u["beds_f"].sum())})
    assert sum(r["hospitals"] for r in reasons) == un.height
    # the state of an unassigned hospital comes from STATE_CD (always present for in-scope rows)
    addr = scope.group_by(["ST_ADR", "ZIP_CD"]).agg(pl.len().alias("n"), pl.col("beds_f").sum().alias("b")).filter(pl.col("n") > 1)
    out = scope.select(pl.col("PRVDR_NUM").alias("ccn"), pl.col("STATE_CD").alias("state"), pl.when(pl.col("county_ok")).then(pl.col("fips")).otherwise(None).alias("fips"),
                       pl.col("sub"), "group", pl.col("beds_f").alias("beds"), pl.col("cert_f").alias("cert"))
    out.write_parquet(INTERIM / "pos_hospitals.parquet")
    led_pos = {
        "rows_in": n0, "hospital_rows": h.height, "active_hospitals": act.height,
        "excluded_foreign": foreign.height, "excluded_foreign_beds": int(foreign["beds"].fill_null(0).sum()),
        "excluded_territories": terr.height, "excluded_territory_beds": int(terr["beds"].fill_null(0).sum()),
        "in_scope_hospitals": scope.height, "in_scope_beds": int(scope["beds_f"].sum()), "remapped_fips": remapped,
        "assigned_to_county_hospitals": scope.height - un.height, "assigned_to_county_beds": int(scope["beds_f"].sum() - un["beds_f"].sum()),
        "unassigned_hospitals": un.height, "unassigned_beds": int(un["beds_f"].sum()), "unassigned_reasons": reasons,
        "null_bed_hospitals": nb, "multi_ccn_address_groups": addr.height, "multi_ccn_address_beds": int(addr["b"].sum()),
        "transplant_zero_bed_rows": int(((scope["sub"] == "20") & (scope["beds_f"] == 0)).sum()),
    }
    assert led_pos["assigned_to_county_beds"] + led_pos["unassigned_beds"] == led_pos["in_scope_beds"]
    step(led, "pos_scope", "pos", n0, scope.height, "kept PRVDR_CTGRY_CD 01 (hospital) with PGM_TRMNTN_CD 00 (active); dropped foreign (CN, MX) and US territories", pos_ledger=led_pos)


def clean_nhsn(led):
    n = pl.read_csv(RAW / "nhsn/nhsn.csv", infer_schema_length=0, columns=list(NHSN_COLS)).rename(NHSN_COLS)
    n0 = n.height
    geos = sorted(n["region"].unique().to_list())
    keep = STATES51 + ["USA"]
    dropped = [g for g in geos if g not in keep]
    n = n.filter(pl.col("region").is_in(keep) & (pl.col("week") <= NHSN_CUTOFF))
    n = n.with_columns([pl.col(c).cast(pl.Int64, strict=False) for c in NHSN_COLS.values() if c not in ("week", "region")])
    assert n.select(pl.struct("week", "region").is_duplicated().any()).item() is False
    n.write_parquet(INTERIM / "nhsn.parquet")
    step(led, "nhsn_scope", "nhsn", n0, n.height, f"kept 50 states + DC + USA, weeks <= {NHSN_CUTOFF}", dropped_geographies=dropped, weeks=n["week"].n_unique(),
         null_beds_rows=int(n["beds"].is_null().sum()))


def clean_geo(led):
    z = zipfile.ZipFile(RAW / "geo/cb_2024_us_county_20m.zip")
    r = shapefile.Reader(shp=io.BytesIO(z.read("cb_2024_us_county_20m.shp")), dbf=io.BytesIO(z.read("cb_2024_us_county_20m.dbf")), shx=io.BytesIO(z.read("cb_2024_us_county_20m.shx")))
    recs = [rec["GEOID"] for rec in r.records()]
    keep = [g for g in recs if g[:2] not in ("72", "66", "69", "78", "60")]
    step(led, "geo_scope", "geo", len(recs), len(keep), "dropped Puerto Rico / territories (PLACES does not cover them)")


def clean() -> None:
    INTERIM.mkdir(parents=True, exist_ok=True)
    led: list[dict] = []
    clean_places(led)
    clean_pep(led)
    valid = set(pl.read_parquet(INTERIM / "pep_county.parquet")["fips"])
    clean_pos(led, valid, None)
    clean_nhsn(led)
    clean_geo(led)
    write_json(LEDGER, {"steps": led}, compact=False)
    for s in led:
        print(f"{s['step']:28s} in {s['rows_in']:>7} out {s['rows_out']:>7} dropped {s['dropped']:>6}")


if __name__ == "__main__":
    clean()
