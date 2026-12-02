"""Scoring for the "Where should a finance graduate live?" website.

Reads data_clean/county_factors.csv (one row per county, built by scripts/build_capstone_table.py).

Percentile score: for each factor, a county's score runs from 0 (worst county with a value) to 100 (best county with a value),
using the factor's direction. A county with no value for a factor has no score for it (a blank is never zero).
Fit score: the weighted average of a county's percentile scores, using exactly the visitor's weights (they add to 1). Nothing is
reweighted. A county is ranked only if it has a value for every factor the visitor weighted above 0; a county missing one of those
values is left out of the ranking, never scored with a zero or with shifted weights.
"""
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).parent / "data_clean" / "county_factors.csv"

# key, short label, column in the table, unit text, True when higher is better, source and date
FACTORS = [
    dict(key="rent", label="Rent affordability", col="rent_share", unit="rent as % of income", higher=False,
         source="Zillow Observed Rent Index, county file, September 2026 (rent) and USDA Economic Research Service, median household income 2022",
         how="12 x monthly rent / median household income, in percent"),
    dict(key="jobs", label="Job outlook", col="job_outlook_pct", unit="% change in employed residents, 2018 to 2023", higher=True,
         source="USDA Economic Research Service, county employment 2018 and 2023 (data as of 31 January 2025)",
         how="(employed in 2023 / employed in 2018 - 1) x 100"),
    dict(key="disaster", label="Disaster history", col="fema_distinct_disasters", unit="federal disaster declarations, 2015 to 2026", higher=False,
         source="FEMA disaster declarations, January 2015 to October 2026 (pulled 1 December 2026)",
         how="number of distinct disasters declared for the county"),
    dict(key="education", label="Education", col="education_pct", unit="% of adults 25 to 44 with some education after high school", higher=True,
         source="County Health Rankings & Roadmaps, 2025 release (Some College)",
         how="share of adults aged 25 to 44, in percent"),
    dict(key="culture", label="Culture", col="culture_per_10k", unit="arts, entertainment and recreation businesses per 10,000 residents", higher=True,
         source="Census Bureau County Business Patterns 2023 (NAICS 71) and Census population estimates, Vintage 2024",
         how="establishments in NAICS 71 / 2024 population x 10,000"),
    dict(key="family", label="Family nearby", col="family_distance", unit="miles from the family county", higher=False,
         source="Census Bureau county gazetteer 2025 (internal point of each county)",
         how="straight-line (great-circle) distance between the two counties' internal points"),
]
KEYS = [f["key"] for f in FACTORS]
COLS = {f["key"]: f["col"] for f in FACTORS}


def load():
    df = pd.read_csv(DATA, dtype={"GEOID": str, "USPS": str, "NAME": str})
    df["label"] = df["NAME"] + ", " + df["USPS"]
    return df


def haversine_miles(lat1, lon1, lat2, lon2):
    p1, p2 = np.radians(lat1), np.radians(lat2)
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(np.radians(lon2 - lon1) / 2) ** 2
    return 2 * 3958.7613 * np.arcsin(np.sqrt(a))


def add_distance(df, family_geoid):
    """Miles from the visitor's family county. With no family county chosen the column is blank for every county."""
    out = df.copy()
    if family_geoid is None:
        out["family_distance"] = np.nan
        return out
    f = df[df.GEOID == family_geoid].iloc[0]
    out["family_distance"] = haversine_miles(out["lat"], out["lon"], f["lat"], f["lon"])
    return out


STATE_NAMES = dict(AL="Alabama", AK="Alaska", AZ="Arizona", AR="Arkansas", CA="California", CO="Colorado", CT="Connecticut", DE="Delaware",
                   DC="District of Columbia", FL="Florida", GA="Georgia", HI="Hawaii", ID="Idaho", IL="Illinois", IN="Indiana", IA="Iowa",
                   KS="Kansas", KY="Kentucky", LA="Louisiana", ME="Maine", MD="Maryland", MA="Massachusetts", MI="Michigan", MN="Minnesota",
                   MS="Mississippi", MO="Missouri", MT="Montana", NE="Nebraska", NV="Nevada", NH="New Hampshire", NJ="New Jersey",
                   NM="New Mexico", NY="New York", NC="North Carolina", ND="North Dakota", OH="Ohio", OK="Oklahoma", OR="Oregon",
                   PA="Pennsylvania", RI="Rhode Island", SC="South Carolina", SD="South Dakota", TN="Tennessee", TX="Texas", UT="Utah",
                   VT="Vermont", VA="Virginia", WA="Washington", WV="West Virginia", WI="Wisconsin", WY="Wyoming", PR="Puerto Rico")

# the four US Census Bureau regions
REGIONS = {
    "Northeast": ["CT", "ME", "MA", "NH", "RI", "VT", "NJ", "NY", "PA"],
    "Midwest": ["IL", "IN", "MI", "OH", "WI", "IA", "KS", "MN", "MO", "NE", "ND", "SD"],
    "South": ["DE", "DC", "FL", "GA", "MD", "NC", "SC", "VA", "WV", "AL", "KY", "MS", "TN", "AR", "LA", "OK", "TX"],
    "West": ["AZ", "CO", "ID", "MT", "NV", "NM", "UT", "WY", "AK", "CA", "HI", "OR", "WA"],
}


def percentile_scores(df):
    """0 to 100 per factor, 100 for the best county with a value; NaN where the county has no value."""
    P = pd.DataFrame(index=df.index)
    for f in FACTORS:
        s = df[f["col"]]
        n = s.notna().sum()
        rank = s.rank(method="average", ascending=f["higher"])   # rank 1 = worst, rank n = best
        P[f["key"]] = (rank - 1) / (n - 1) * 100
    return P


def fit_scores(df, weights):
    """weights: dict key -> share (sum 1), used as given.
    Returns the percentile frame, the fit score, a True/False column saying the county has every weighted factor, and the
    contribution of each factor in score points (weight x score). A county missing a value for a factor with weight above 0
    has no fit score."""
    P = percentile_scores(df)
    w = pd.Series({k: weights.get(k, 0.0) for k in KEYS})
    needed = [k for k in KEYS if w[k] > 0]
    complete = P[needed].notna().all(axis=1)
    contrib = P.fillna(0).mul(w, axis=1)          # a factor with weight 0 adds nothing, whether or not it has a value
    fit = contrib.sum(axis=1).where(complete)
    contrib = contrib.where(complete)
    return P, fit, complete, contrib
