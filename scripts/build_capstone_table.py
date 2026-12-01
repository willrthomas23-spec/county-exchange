"""Build data_clean/county_factors.csv, the table the website reads.

Spine: data_clean/county_table_week12.csv (3,222 counties, GEOID text). Every join is a left join onto the spine,
so all 3,222 rows survive. Joins, each with its join report:
  1. Census gazetteer 2025          latitude and longitude (family-distance factor)
  2. USDA ERS                       employed residents 2018 and 2023 -> job_outlook_pct
  3. County Health Rankings 2025    "Some College" -> education_pct              (new source)
  4. Census County Business Patterns 2023, NAICS 71 -> culture_per_10k           (new source)
A county with no culture row stays blank (the user's decision). A blank is never zero.
fema_distinct_disasters is blank for the counties FEMA never matched (they were filled with 0 in the Week 10 table).

Usage: python -I scripts/build_capstone_table.py
"""
import io, zipfile
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]
RAW = HERE / "data_raw"
t = pd.read_csv(HERE / "data_clean" / "county_table_week12.csv", dtype={"GEOID": str, "USPS": str, "NAME": str})
print(f"spine: {len(t)} rows, GEOID text, unique {t.GEOID.is_unique}")


def join(spine, other, left_on, right_on, name, validate="one_to_one"):
    print(f"\n== {name}")
    print(f"   key: spine {left_on!r} text, unique {spine[left_on].is_unique}; other {right_on!r} text, unique {other[right_on].is_unique}")
    out = spine.merge(other, left_on=left_on, right_on=right_on, how="left", validate=validate, indicator=True)
    matched = int((out["_merge"] == "both").sum())
    sp = out[out["_merge"] == "left_only"]
    ot = other[~other[right_on].isin(spine[left_on])]
    print(f"   rows in: spine {len(spine)}, other {len(other)}; rows out: {len(out)}; matched: {matched}")
    print(f"   unmatched spine rows: {len(sp)}; examples: {sp[['GEOID', 'USPS', 'NAME']].head(3).values.tolist()}")
    print(f"   unmatched other rows: {len(ot)}; examples: {ot[right_on].head(3).tolist()}")
    assert len(out) == len(spine)
    return out.drop(columns="_merge")


# 1. gazetteer: latitude and longitude
with zipfile.ZipFile(RAW / "2025_Gaz_counties_national_2026-10-22.zip") as z:
    gaz = pd.read_csv(io.BytesIO(z.read([n for n in z.namelist() if n.endswith(".txt")][0])), sep="|", dtype=str)
gaz.columns = [c.strip() for c in gaz.columns]
gaz = gaz[["GEOID", "INTPTLAT", "INTPTLONG"]].rename(columns={"GEOID": "gaz_GEOID", "INTPTLAT": "lat", "INTPTLONG": "lon"})
gaz[["lat", "lon"]] = gaz[["lat", "lon"]].apply(lambda s: pd.to_numeric(s.str.strip()))
t = join(t, gaz, "GEOID", "gaz_GEOID", "gazetteer latitude and longitude").drop(columns="gaz_GEOID")

# 2. USDA: employed 2018 and 2023
u = pd.read_excel(RAW / "Unemployment2023_2026-12-01.xlsx", sheet_name="Unemployment Med HH Income", header=4, dtype={"FIPS_Code": str})
before = len(u)
u = u[~u["FIPS_Code"].str.endswith("000")][["FIPS_Code", "Employed_2018", "Employed_2023"]].copy()
print(f"\nUSDA rows {before} -> county rows {len(u)} (United States and state rows set aside)")
u = u.rename(columns={"Employed_2018": "employed_2018", "Employed_2023": "employed_2023"})
t = join(t, u, "GEOID", "FIPS_Code", "USDA employed residents").drop(columns="FIPS_Code")
e18, e23 = pd.to_numeric(t.employed_2018), pd.to_numeric(t.employed_2023)
t["job_outlook_pct"] = ((e23 / e18 - 1) * 100).where(e18.notna() & e23.notna() & (e18 > 0))

# 3. County Health Rankings 2025: some college
c = pd.read_csv(RAW / "analytic_data2025_v2_2026-12-01.csv", dtype=str, keep_default_na=False, encoding="utf-8-sig")
c = c.iloc[1:]                                   # first data row holds short codes, not a county
rows_data = len(c)
c = c[c["County FIPS Code"] != "000"].copy()     # national and state rows
print(f"\nCHR data rows {rows_data} -> county rows {len(c)} ({rows_data - len(c)} national and state rows set aside)")
c["education_pct"] = pd.to_numeric(c["Some College raw value"].replace("", np.nan)) * 100
t = join(t, c[["5-digit FIPS Code", "education_pct"]], "GEOID", "5-digit FIPS Code", "County Health Rankings some college").drop(columns="5-digit FIPS Code")

# 4. County Business Patterns: arts, entertainment and recreation (NAICS 71)
with zipfile.ZipFile(RAW / "cbp23co_2026-12-01.zip") as z:
    d = pd.read_csv(io.BytesIO(z.read("cbp23co.txt")), dtype=str, keep_default_na=False)
before = len(d)
d = d[d["naics"] == "71----"].copy()             # one level: sector 71 of a file that mixes total, sector and detailed industry rows
print(f"\nCBP rows {before} -> sector 71 rows {len(d)}")
d["cbp_GEOID"] = d["fipstate"] + d["fipscty"]
d["culture_est"] = pd.to_numeric(d["est"])
t = join(t, d[["cbp_GEOID", "culture_est"]], "GEOID", "cbp_GEOID", "Business Patterns arts, entertainment, recreation").drop(columns="cbp_GEOID")
pop = pd.to_numeric(t.POPESTIMATE2024)
t["culture_per_10k"] = (t.culture_est / pop * 10000).where(t.culture_est.notna() & pop.notna() & (pop > 0))

# disaster history: a county FEMA never matched is unknown, not zero
t["fema_distinct_disasters"] = t["fema_distinct_disasters"].where(t["fema_declaration_rows"] > 0)

keep = ["GEOID", "USPS", "NAME", "POPESTIMATE2024", "lat", "lon", "Metropolitan/Micropolitan Statistical Area", "CBSA Title",
        "rent_2026_09", "Median_Household_Income_2022", "rent_share", "employed_2018", "employed_2023", "job_outlook_pct",
        "fema_distinct_disasters", "education_pct", "culture_est", "culture_per_10k"]
t = t[keep]
t.to_csv(HERE / "data_clean" / "county_factors.csv", index=False, encoding="utf-8")

chk = pd.read_csv(HERE / "data_clean" / "county_factors.csv", dtype={"GEOID": str})
print(f"\nsaved data_clean/county_factors.csv: {chk.shape[0]} rows, {chk.shape[1]} columns; GEOID all 5 characters: {bool(chk.GEOID.str.len().eq(5).all())}")
facs = ["rent_share", "job_outlook_pct", "fema_distinct_disasters", "education_pct", "culture_per_10k"]
print("\ncounties with a value, by column:")
for col in facs + ["lat"]:
    print(f"   {col}: {int(chk[col].notna().sum())} with a value, {int(chk[col].isna().sum())} blank")
print("   counties with a value in all five factors:", int(chk[facs].notna().all(axis=1).sum()))
b = chk[chk.GEOID == "05007"].iloc[0]
print("\nBenton County, Arkansas (05007):")
for k in keep[3:]:
    print(f"   {k}: {b[k]}")
