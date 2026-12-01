"""Copy the source files the capstone table needs into this folder, byte for byte, and log them in data_raw/manifest.csv.

Raw files are copied from ../data_raw (same bytes, same names, SHA-256 checked against the original manifest).
The Week 12 county table is copied to data_clean/ as the spine input; it is a built table, not a raw file.
Usage: python -I scripts/stage_inputs.py
"""
import csv, hashlib, shutil
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SRC = HERE.parent
FILES = ["2025_Gaz_counties_national_2026-10-22.zip", "Unemployment2023_2026-12-01.xlsx",
         "analytic_data2025_v2_2026-12-01.csv", "cbp23co_2026-12-01.zip", "cb_2023_us_county_20m_2026-12-01.zip"]
orig = {r["file_name"]: r for r in csv.DictReader((SRC / "data_raw" / "manifest.csv").open(encoding="utf-8"))}
mf = HERE / "data_raw" / "manifest.csv"
fields = ["file_name", "url", "time_of_pull", "size_bytes", "sha256", "row_count"]
rows = []
for f in FILES:
    shutil.copyfile(SRC / "data_raw" / f, HERE / "data_raw" / f)
    h = hashlib.sha256((HERE / "data_raw" / f).read_bytes()).hexdigest()
    assert h == orig[f]["sha256"], f
    rows.append({k: orig[f][k] for k in fields})
with mf.open("w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
shutil.copyfile(SRC / "data_clean" / "county_table.csv", HERE / "data_clean" / "county_table_week12.csv")
print("staged", len(rows), "raw files and the spine table; hashes match the original manifest")
