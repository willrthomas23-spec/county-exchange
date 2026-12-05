# The County Exchange: where should a finance graduate live?

A Streamlit website that ranks US counties by how well each one fits what a finance graduate says matters to them.
Built for FINN 43203, Financial Data Analytics I, University of Arkansas (Sam M. Walton College of Business).

**Live site:** https://willrthomas23-spec-county-exchange-app-hqvttt.streamlit.app

## What the site does

- **Form.** Take a six-question quiz or move six sliders. Your answers become weights (points / total points), shown on the page and used exactly as shown.
- **Ranking.** A fit score from 0 to 100 for every county, a top-N table, and charts of the scores and what each score is made of. A region and state filter narrows the list (scores do not change). The site asks where your family lives only if living near family matters to you.
- **Compare.** Pick two counties and see every factor side by side.
- **Map.** Every ranked county shaded by fit score.
- **How this works.** Sources, dates, the scoring method, and the caveats.

## The six factors

| Factor | Better when | Source and date |
|---|---|---|
| Rent affordability (12 x rent / median household income) | lower | Zillow Observed Rent Index, September 2026; USDA ERS median household income, 2022 |
| Job outlook (% change in employed residents) | higher | USDA ERS, 2018 to 2023 |
| Disaster history (distinct federal declarations) | lower | FEMA, January 2015 to October 2026 |
| Education (% of adults 25 to 44 with some college) | higher | County Health Rankings & Roadmaps, 2025 release |
| Culture (arts, entertainment and recreation businesses per 10,000 residents) | higher | Census County Business Patterns 2023; Census population estimates, Vintage 2024 |
| Family nearby (miles to the visitor's family county) | lower | Census county gazetteer 2025 |

Education and culture are the two sources added to the course county table; both were joined by the five-digit county code (kept as text so `05007` keeps its zero).

## How the fit score works

1. Each factor becomes a 0 to 100 score: the best county with a value scores 100, the worst 0, the rest spread by rank (ties share a score).
2. The fit score is the weighted sum of those scores, using the visitor's weights. **Nothing is reweighted.**
3. A county is ranked only if it has a value for every factor the visitor weighted above 0. A blank is never treated as zero.

## Keeping the free site awake

Streamlit Community Cloud puts free apps to sleep after about 12 hours without a visitor. A GitHub Actions job (`.github/workflows/keep-awake.yml`, script `scripts/keep_awake.py`) opens the site in a headless browser every hour and clicks the wake-up button if the app was asleep. If you ever see a sleep screen, click "Yes, get this app back up!" and the app loads in under a minute.

## Run it locally

```
pip install -r requirements.txt
streamlit run app.py
```

## What is in this repository

| Path | What it is |
|---|---|
| `app.py`, `scoring.py` | the website and the scoring code |
| `data_clean/county_factors.csv` | the table the site reads: one row per county (3,222), one column per factor |
| `data_clean/county_boundaries.geojson` | county outlines for the map (Census 2023, 1:20,000,000) |
| `data_clean/county_table_week12.csv` | the course county table the factors were joined onto |
| `scripts/` | the scripts that built the table and boundaries, and a scoring check |
| `output/join_report.txt` | the report from each join (rows in and out, matched, unmatched) |

The raw downloads are not stored here. The build scripts read them from a `data_raw/` folder with the file names listed in the scripts.
