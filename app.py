"""The County Exchange: where should a finance graduate live?
A county ranking built on data_clean/county_factors.csv.

Run locally:  streamlit run app.py
"""
import io
import json
import re
import wave
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import scoring as sc

st.set_page_config(page_title="The County Exchange: where should a finance graduate live?", layout="wide")

GREEN, RED, AMBER, BLUE = "#16c784", "#ea3943", "#f5a524", "#4c9aff"
FACTOR_COLORS = {"rent": GREEN, "jobs": BLUE, "disaster": RED, "education": AMBER, "culture": "#c084fc", "family": "#22d3ee"}

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&family=JetBrains+Mono:wght@500;700&display=swap');
    html, body, [class*="css"], .stMarkdown, .stTabs, .stDataFrame { font-family: 'Inter', sans-serif; }
    h1, h2, h3 { font-family: 'Inter', sans-serif; letter-spacing: -0.02em; font-weight: 800; }
    @keyframes fade { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
    @keyframes tape { from { transform: translateX(0); } to { transform: translateX(-50%); } }
    .tape { overflow: hidden; white-space: nowrap; background: #0f1a2e; border: 1px solid #1f2d4a; border-radius: 10px; padding: .5rem 0; margin-bottom: .9rem; }
    .tape-inner { display: inline-block; animation: tape 90s linear infinite; font-family: 'JetBrains Mono', monospace; font-size: .85rem; color: #cbd5e1; }
    .tape-inner:hover { animation-play-state: paused; }
    .tk { margin: 0 1.6rem; }
    .tk b { color: #f8fafc; }
    .up { color: #16c784; } .dn { color: #ea3943; }
    .hero { animation: fade .8s ease; padding: 1.4rem 1.6rem; border-radius: 16px; margin-bottom: 1rem;
            background: radial-gradient(1200px 300px at 90% -20%, rgba(22,199,132,.28), transparent), linear-gradient(120deg, #0f1a2e 0%, #14233f 100%);
            border: 1px solid #1f2d4a; }
    .eyebrow { font-family: 'JetBrains Mono', monospace; letter-spacing: .25em; font-size: .75rem; color: #16c784; margin-bottom: .3rem; }
    .hero h1 { color: #f8fafc; margin: 0 0 .3rem 0; font-size: 2.1rem; }
    .hero p { margin: 0; color: #94a3b8; }
    div[data-testid="stMetric"] { background: #131c2e; border: 1px solid #1f2d4a; border-left: 3px solid #16c784; border-radius: 12px; padding: .7rem 1rem; animation: fade .8s ease; }
    div[data-testid="stMetricValue"] { font-family: 'JetBrains Mono', monospace; }
    div[data-testid="stMetricValue"] > div { white-space: normal !important; overflow: visible !important; text-overflow: clip !important; font-size: 1.6rem; line-height: 1.2; }
    .stTabs [data-baseweb="tab"] { font-weight: 600; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load():
    return sc.load()


@st.cache_resource
def boundaries():
    return json.loads((Path(__file__).parent / "data_clean" / "county_boundaries.geojson").read_text(encoding="utf-8"))


@st.cache_data
def bell_wav():
    """A short market-bell sound made from a few decaying tones; no sound file needed."""
    sr = 22050
    t = np.linspace(0, 1.8, int(sr * 1.8), endpoint=False)
    sig = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-d * t) for f, a, d in [(880, .5, 2.6), (1320, .3, 3.4), (1760, .2, 4.2), (2640, .1, 6.0)])
    sig = sig / np.abs(sig).max() * 0.6
    sig[:110] *= np.linspace(0, 1, 110)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((sig * 32767).astype("<i2").tobytes())
    return buf.getvalue()


def style(fig, height=None):
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter, sans-serif"),
                      margin=dict(l=10, r=10, t=50, b=10))
    if height:
        fig.update_layout(height=height)
    return fig


def ticker(label):
    name, state = label.rsplit(", ", 1)
    name = re.sub(r" (County|Parish|Borough|Census Area|Municipality|city|City and Borough)$", "", name)
    return f"{name.upper()} {state}"


base = load()
FACT = {f["key"]: f for f in sc.FACTORS}

# ------------------------------------------------------------------ the quiz: each answer is worth 0, 3, 6 or 10 points
LEVELS = [10, 6, 3, 0]
QUIZ = {
    "rent": ("When you picture paying rent, you want it to...",
             ["Take as little of my pay as possible", "Be reasonable, though I can stretch", "Be a small part of my decision", "Not matter to my decision"]),
    "jobs": ("How much do you want a growing job market?",
             ["It is essential", "It matters a lot", "It is a nice bonus", "I do not care"]),
    "disaster": ("How much do floods, storms and other disasters worry you?",
                 ["A lot: I want few disaster declarations", "Somewhat", "A little", "Not at all"]),
    "education": ("How much do you want a college-going community around you?",
                  ["It is essential", "It matters a lot", "It is a nice bonus", "I do not care"]),
    "culture": ("How much do you want arts, entertainment and recreation nearby?",
                ["A lot: I want plenty to do", "Quite a bit", "A little", "Not at all"]),
    "family": ("How close do you want to live to your family?",
               ["A short drive away", "Within a day's travel", "A flight is fine", "Distance does not matter"]),
}
QUIZ_DEFAULT = {"rent": 0, "jobs": 1, "disaster": 2, "education": 1, "culture": 2, "family": 3}

st.sidebar.header("Build your portfolio")
st.sidebar.caption("Spread your priorities across six factors. Your answers become the allocation shown on the page.")
mode = st.sidebar.radio("How do you want to tell us?", ["Take the quiz", "Use sliders"], horizontal=True)
ring = False
if mode == "Take the quiz":
    with st.sidebar.form("quiz"):
        picked = {}
        for f in sc.FACTORS:
            q, answers = QUIZ[f["key"]]
            picked[f["key"]] = st.selectbox(q, answers, index=QUIZ_DEFAULT[f["key"]], key=f"quiz_{f['key']}")
        sent = st.form_submit_button("Ring the opening bell", width="stretch")
    if sent:
        st.session_state["quiz_points"] = {k: LEVELS[QUIZ[k][1].index(a)] for k, a in picked.items()}
        ring = True
    raw = st.session_state.get("quiz_points", {k: LEVELS[i] for k, i in QUIZ_DEFAULT.items()})
else:
    defaults = dict(rent=8, jobs=6, disaster=3, education=4, culture=4, family=0)
    raw = {}
    for f in sc.FACTORS:
        help_text = ("Lower is better. " if not f["higher"] else "Higher is better. ") + f["unit"].capitalize() + "."
        raw[f["key"]] = st.sidebar.slider(f["label"], 0, 10, defaults[f["key"]], help=help_text)
    ring = st.sidebar.button("Ring the opening bell", width="stretch")

st.sidebar.subheader("Where does your family live?")
states = sorted(base.USPS.unique())
fam_state = st.sidebar.selectbox("State", states, index=states.index("AR"))
fam_counties = base[base.USPS == fam_state].sort_values("NAME")
default_name = "Benton County" if fam_state == "AR" else fam_counties.NAME.iloc[0]
fam_name = st.sidebar.selectbox("County", fam_counties.NAME.tolist(), index=fam_counties.NAME.tolist().index(default_name))
fam_geoid = fam_counties[fam_counties.NAME == fam_name].GEOID.iloc[0]
if raw["family"] == 0:
    st.sidebar.caption("Family distance has weight 0, so it does not affect the ranking.")

total = sum(raw.values())
if total == 0:
    st.warning("Every answer is worth 0 points. Choose at least one factor that matters to you to get a ranking.")
    st.stop()
weights = {k: v / total for k, v in raw.items()}      # the weights the fit score uses and the table below shows, never rescaled

df = sc.add_distance(base, fam_geoid)
P, fit, complete, contrib = sc.fit_scores(df, weights)
df["fit"] = fit
ranked = df[df.fit.notna()].sort_values("fit", ascending=False).reset_index()
ranked.insert(0, "rank", np.arange(1, len(ranked) + 1))
med_fit = float(ranked.fit.median())

# ------------------------------------------------------------------ header, ticker tape, opening bell
items = "".join(
    f'<span class="tk"><b>{ticker(r.label)}</b> {r.fit:.1f} <span class="{"up" if r.fit >= med_fit else "dn"}">'
    f'{"▲" if r.fit >= med_fit else "▼"} {r.fit - med_fit:+.1f}</span></span>'
    for r in ranked.head(15).itertuples()
)
st.markdown(f'<div class="tape"><div class="tape-inner">{items}{items}</div></div>', unsafe_allow_html=True)
st.markdown(
    """<div class="hero"><div class="eyebrow">THE COUNTY EXCHANGE</div><h1>Where should a finance graduate live?</h1>
    <p>Build your portfolio of priorities. We rank 3,000+ US counties by how well each one fits it.</p></div>""",
    unsafe_allow_html=True,
)
if ring:
    st.balloons()
    st.audio(bell_wav(), format="audio/wav", autoplay=True)
    st.success(f"Markets open. Your top pick is {ranked.label.iloc[0]}, with a fit score of {ranked.fit.iloc[0]:.1f}.")

tab_rank, tab_compare, tab_map, tab_how = st.tabs(["Ranking", "Compare two counties", "Map", "How this works"])

# ------------------------------------------------------------------ ranking
with tab_rank:
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Top pick", ranked.label.iloc[0], f"{ranked.fit.iloc[0]:.1f} fit score")
    m2.metric("Counties ranked", f"{len(ranked):,}", help="A county is ranked only if it has a value for every factor you gave a weight above 0.")
    m3.metric("Counties not ranked", f"{len(df) - len(ranked):,}", help="Each is missing a value for a factor you weighted. Nothing is guessed or set to zero.")
    m4.metric("Median fit score", f"{med_fit:.1f}")

    c1, c2 = st.columns([3, 2])
    with c1:
        st.subheader("Your portfolio: the weight each factor received")
        wt = pd.DataFrame({
            "Factor": [FACT[k]["label"] for k in sc.KEYS],
            "Better when": ["higher" if FACT[k]["higher"] else "lower" for k in sc.KEYS],
            "Your points (0 to 10)": [raw[k] for k in sc.KEYS],
            "Weight (percent of total)": [round(weights[k] * 100, 1) for k in sc.KEYS],
        })
        st.dataframe(wt, hide_index=True, width="stretch",
                     column_config={"Weight (percent of total)": st.column_config.NumberColumn(format="%.1f%%")})
        st.caption(f"Weight = your points / the sum of all points ({total}). The weights add to 100 percent and are used exactly as shown.")
    with c2:
        fw = px.bar(wt.sort_values("Weight (percent of total)"), x="Weight (percent of total)", y="Factor", orientation="h",
                    color="Factor", color_discrete_map={FACT[k]["label"]: FACTOR_COLORS[k] for k in sc.KEYS},
                    labels={"Weight (percent of total)": "Weight (percent of total)"}, title="Your allocation")
        fw.update_layout(showlegend=False)
        fw.update_xaxes(range=[0, max(60, wt["Weight (percent of total)"].max() + 5)])
        st.plotly_chart(style(fw, 300), width="stretch")
        st.caption(f"Family distance is measured from {fam_name}, {fam_state}. The axis starts at 0.")

    n_show = st.slider("How many counties to show", 5, 50, 20)
    top = ranked.head(n_show)
    st.subheader(f"Top {n_show} counties for you")
    show = pd.DataFrame({
        "Rank": top["rank"],
        "County": top["label"],
        "Fit score (0 to 100)": top["fit"].round(1),
        "Rent share of income (%)": top["rent_share"].round(1),
        "Job growth 2018 to 2023 (%)": top["job_outlook_pct"].round(1),
        "Disaster declarations 2015 to 2026": top["fema_distinct_disasters"],
        "Adults 25 to 44 with some college (%)": top["education_pct"].round(1),
        "Arts and recreation businesses per 10,000": top["culture_per_10k"].round(1),
        "Miles from family": top["family_distance"].round(0),
        "Median household income 2022 ($)": top["Median_Household_Income_2022"],
        "Rent, Sept 2026 ($ a month)": top["rent_2026_09"].round(0),
    })
    st.dataframe(show, hide_index=True, width="stretch",
                 column_config={"Median household income 2022 ($)": st.column_config.NumberColumn(format="$%d"),
                                "Rent, Sept 2026 ($ a month)": st.column_config.NumberColumn(format="$%d")})
    st.caption("A blank cell means the source has no value for that county. Blanks are never counted as zero. "
               "Sources and dates are on the How this works tab.")

    st.subheader("Charts")
    ch1, ch2 = st.columns(2)
    with ch1:
        d = top.sort_values("fit")
        fig = px.bar(d, x="fit", y="label", orientation="h", color_discrete_sequence=[GREEN],
                     labels={"fit": "Fit score (0 to 100)", "label": "County"}, title=f"Fit score of the top {n_show} counties")
        fig.update_xaxes(range=[0, 100])
        st.plotly_chart(style(fig, max(380, 22 * n_show + 120)), width="stretch")
        st.caption(f"Each bar is one county's fit score; the axis starts at 0. {len(ranked):,} counties were ranked. "
                   "Source: the fit score computed on the How this works tab.")
    with ch2:
        cn = contrib.loc[top["index"]].copy()
        cn.index = top["label"].values
        cn.columns = [FACT[k]["label"] for k in cn.columns]
        cl = cn.reset_index(names="County").melt(id_vars="County", var_name="Factor", value_name="Points")
        cl = cl[cl.Points.fillna(0) > 0]
        cl["County"] = pd.Categorical(cl["County"], categories=top["label"].tolist()[::-1], ordered=True)
        fig = px.bar(cl, x="Points", y="County", color="Factor", orientation="h",
                     labels={"Points": "Points of the fit score", "County": "County"}, title="What each county's fit score is made of",
                     color_discrete_map={FACT[k]["label"]: FACTOR_COLORS[k] for k in sc.KEYS})
        fig.update_layout(legend_title_text="Factor")
        st.plotly_chart(style(fig, max(380, 22 * n_show + 120)), width="stretch")
        st.caption("Each color is the points one factor adds to the fit score: your weight for the factor times the county's score "
                   "on it. The colors add up to the fit score.")

# ------------------------------------------------------------------ compare two counties
with tab_compare:
    st.subheader("Compare two counties side by side")
    labels = base.sort_values("label").label.tolist()
    ca, cb = st.columns(2)
    la = ca.selectbox("First county", labels, index=labels.index("Benton County, AR"))
    lb = cb.selectbox("Second county", labels, index=labels.index("Washington County, AR"))
    ia, ib = df.index[df.label == la][0], df.index[df.label == lb][0]
    rows = []
    for f in sc.FACTORS:
        va, vb = df.loc[ia, f["col"]], df.loc[ib, f["col"]]
        rows.append({"Factor": f["label"], "Measured as": f["unit"], "Better when": "higher" if f["higher"] else "lower",
                     la: None if pd.isna(va) else round(float(va), 1), lb: None if pd.isna(vb) else round(float(vb), 1),
                     f"{la} score (0 to 100)": None if pd.isna(P.loc[ia, f["key"]]) else round(float(P.loc[ia, f["key"]]), 0),
                     f"{lb} score (0 to 100)": None if pd.isna(P.loc[ib, f["key"]]) else round(float(P.loc[ib, f["key"]]), 0)})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    st.caption("A blank means the source has no value for that county. Scores compare a county with every county that has a value: "
               "100 is the best of them, 0 the worst.")
    k1, k2 = st.columns(2)
    for col, name, idx in [(k1, la, ia), (k2, lb, ib)]:
        if pd.notna(df.loc[idx, "fit"]):
            hit = ranked.loc[ranked["index"] == idx, "rank"]
            col.metric(f"{name}: fit score", f"{df.loc[idx, 'fit']:.1f}", help=f"Rank {int(hit.iloc[0]):,} of {len(ranked):,} with your weights.")
        else:
            missing = [FACT[k]["label"] for k in sc.KEYS if weights[k] > 0 and pd.isna(P.loc[idx, k])]
            col.metric(f"{name}: fit score", "not ranked", help="No value for: " + ", ".join(missing) + ". Each is a factor you weighted above 0.")
    fig = go.Figure()
    for name, idx, color in [(la, ia, GREEN), (lb, ib, AMBER)]:
        fig.add_bar(name=name, x=[f["label"] for f in sc.FACTORS], y=[P.loc[idx, k] for k in sc.KEYS], marker_color=color)
    fig.update_layout(barmode="group", title="Factor scores, 0 (worst county) to 100 (best county)", yaxis_title="Score (0 to 100)",
                      xaxis_title="Factor", yaxis_range=[0, 100], legend_title_text="County")
    st.plotly_chart(style(fig, 420), width="stretch")
    st.caption("Each bar is a county's score on one factor; a missing bar means no value. The axis starts at 0. "
               "Sources and dates are on the How this works tab.")

# ------------------------------------------------------------------ map of fit scores
with tab_map:
    st.subheader("Map of fit scores")
    hover = [f"<b>{r.label}</b><br>Rank {r.rank:,} of {len(ranked):,}<br>Fit score {r.fit:.1f}" for r in ranked.itertuples()]
    fig = go.Figure(go.Choropleth(geojson=boundaries(), locations=ranked.GEOID, z=ranked.fit, zmin=0, zmax=100, colorscale="RdYlGn",
                                  text=hover, hoverinfo="text", marker_line_width=0.1, marker_line_color="#0b1220",
                                  colorbar=dict(title="Fit score<br>(0 to 100)")))
    fig.update_geos(scope="usa", projection_type="albers usa", showlakes=False, bgcolor="rgba(0,0,0,0)", showland=True, landcolor="#243049")
    fig.update_layout(title="Fit score by county, with your weights")
    st.plotly_chart(style(fig, 620), width="stretch")
    st.caption(f"Green counties fit you best, red counties worst. Dark counties are not ranked ({len(df) - len(ranked):,} counties): each is missing a value for "
               "a factor you weighted. Puerto Rico is not drawn. Source: the fit score computed on the How this works tab; county boundaries, Census 2023.")

# ------------------------------------------------------------------ methodology
with tab_how:
    st.header("How this works")
    st.markdown(
        """
**The question.** Where in the United States is a home still affordable on a finance salary, and what does it cost to live there?
The site ranks US counties (3,222 counties and county equivalents) by how well each fits what you say matters to you. Think of it as
a portfolio: you split your priorities across six factors, and each county is "priced" by how well it matches.

**1. Your answers become weights.** You either take the quiz or move the sliders. In the quiz each answer is worth 10, 6, 3 or 0 points
(table below); with sliders you pick 0 to 10 points directly. A factor's weight is its points divided by the total points of all six factors,
so the weights add to 100 percent. The Ranking tab shows the points and the weight each factor received.

**2. Each factor becomes a score from 0 to 100.** For each factor the counties that have a value are ordered from worst to best,
using the direction in the table below. The best county scores 100, the worst scores 0, and the others are spread evenly by rank
(a percentile score). A county's score says how it compares with the other counties, not what the raw number is.

**3. The fit score is a weighted average.** Fit score = sum of (weight x score) over the factors. The weights are exactly the ones
shown on the Ranking tab, and they are never rescaled or adjusted.

**4. Counties with a missing value are left out, not guessed.** A county is ranked only if it has a value for **every factor you gave a
weight above 0**. A county with no value for one of those factors gets no fit score: a blank is never treated as zero, and its weight is
never moved to the other factors. A factor with weight 0 is ignored, so a county does not need a value for it. The more factors you
weight, the fewer counties can be ranked.
"""
    )
    st.dataframe(pd.DataFrame({"Answer, from strongest to weakest": ["First answer", "Second answer", "Third answer", "Fourth answer"], "Points": LEVELS}),
                 hide_index=True, width="stretch")
    ft = pd.DataFrame({
        "Factor": [f["label"] for f in sc.FACTORS],
        "Measured as": [f["unit"] for f in sc.FACTORS],
        "Better when": ["higher" if f["higher"] else "lower" for f in sc.FACTORS],
        "How it is computed": [f["how"] for f in sc.FACTORS],
        "Source and date": [f["source"] for f in sc.FACTORS],
        "Counties with a value": [int(base[f["col"]].notna().sum()) if f["col"] in base else len(base) for f in sc.FACTORS],
    })
    st.subheader("The six factors")
    st.dataframe(ft, hide_index=True, width="stretch")
    st.caption("Family distance depends on the family county you choose, so it has a value for every county (3,222). "
               "Data were pulled on 1 December 2026; each source's own date is in the table.")

    st.subheader("Worked example with your weights")
    ex = ranked.iloc[0]
    parts = []
    for k in sc.KEYS:
        p = P.loc[ex["index"], k]
        parts.append({"Factor": FACT[k]["label"], "Score (0 to 100)": None if pd.isna(p) else round(float(p), 1),
                      "Your weight (%)": round(weights[k] * 100, 1),
                      "Points (weight x score)": None if pd.isna(p) else round(float(weights[k] * p), 2)})
    st.dataframe(pd.DataFrame(parts), hide_index=True, width="stretch")
    pts = sum(weights[k] * P.loc[ex["index"], k] for k in sc.KEYS if weights[k] > 0)
    st.caption(f"{ex['label']} ranks first. Its fit score is the sum of the points column: {pts:.1f}. The weights add to "
               f"{sum(weights.values()) * 100:.0f} percent.")

    st.subheader("Caveats")
    blanks = {f["label"]: int(base[f["col"]].isna().sum()) for f in sc.FACTORS if f["col"] in base}
    st.markdown(
        f"""
- **Rent covers only {int(base.rent_share.notna().sum()):,} of {len(base):,} counties.** Zillow publishes a rent for the larger rental markets.
  While Rent affordability has a weight above 0, the {blanks['Rent affordability']:,} counties with no rent value are left out of the ranking.
  Give rent 0 points to rank them on the other factors. A blank never means low.
- **Other factors have blanks too:** job outlook {blanks['Job outlook']}, disaster history {blanks['Disaster history']},
  education {blanks['Education']}, culture {blanks['Culture']:,} counties. Culture is blank, not zero, for the {blanks['Culture']:,} counties with no
  arts, entertainment and recreation row in County Business Patterns. Each weighted factor removes the counties that are blank for it.
- **Counties left out of the ranking:** you see the number on the Ranking tab and the map. Puerto Rico's 78 municipios have no population, income or rent.
  Connecticut's planning regions have no rent or disaster record because Zillow and FEMA still use the old eight counties.
- **Rent share mixes years.** It divides a September 2026 rent by a 2022 income. Job outlook compares 2018 with 2023.
- **Percentile scores hide the size of a difference.** Two counties one rank apart can differ a lot or a little in the raw number. Check the values in the table.
- **Disaster history is a count, not a rate.** Large counties and counties in storm-prone states accumulate more declarations.
- **Distance is a straight line between county centers,** not a driving distance.
- **The ranking is a guide, not advice.** It reflects the weights you chose and the data above; it does not know about taxes, schools, crime or climate.
"""
    )
