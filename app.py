"""The County Exchange: where should a finance graduate live?
A county ranking built on data_clean/county_factors.csv.

Run locally:  streamlit run app.py
"""
import html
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

import regions
import scoring as sc

st.set_page_config(page_title="The County Exchange: where should a finance graduate live?", page_icon="📈", layout="wide")

GREEN, RED, AMBER, BLUE = "#16c784", "#ea3943", "#f5a524", "#4c9aff"
FACTOR_COLORS = {"rent": GREEN, "jobs": BLUE, "disaster": RED, "education": AMBER, "culture": "#c084fc", "family": "#22d3ee"}
SHORT_UNIT = {"rent": "% of income", "jobs": "% change, 2018 to 2023", "disaster": "declarations, 2015 to 2026",
              "education": "% of adults 25 to 44", "culture": "per 10,000 residents", "family": "miles"}
NO_BAR = {"displayModeBar": False}

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&family=JetBrains+Mono:wght@500;700&display=swap');
    html, body, [class*="css"], .stMarkdown, .stTabs { font-family: 'Inter', sans-serif; }
    h1, h2, h3 { font-family: 'Inter', sans-serif; letter-spacing: -0.02em; font-weight: 800; }
    h2 { font-size: 1.45rem !important; margin-top: .4rem !important; }
    h3 { font-size: 1.15rem !important; }
    .block-container { padding-top: 2.2rem; max-width: 1400px; }
    @keyframes fade { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
    @keyframes tape { from { transform: translateX(0); } to { transform: translateX(-50%); } }
    .tape { overflow: hidden; white-space: nowrap; background: #0f1a2e; border: 1px solid #1f2d4a; border-radius: 10px; padding: .5rem 0; margin-bottom: .9rem; }
    .tape-inner { display: inline-block; animation: tape 90s linear infinite; font-family: 'JetBrains Mono', monospace; font-size: .85rem; color: #cbd5e1; }
    .tape-inner:hover { animation-play-state: paused; }
    .tk { margin: 0 1.6rem; }
    .tk b { color: #f8fafc; }
    .up { color: #16c784; } .dn { color: #ea3943; }
    .hero { animation: fade .8s ease; padding: 1.4rem 1.6rem; border-radius: 16px; margin-bottom: 1.1rem;
            background: radial-gradient(1200px 300px at 90% -20%, rgba(22,199,132,.28), transparent), linear-gradient(120deg, #0f1a2e 0%, #14233f 100%);
            border: 1px solid #1f2d4a; }
    .eyebrow { font-family: 'JetBrains Mono', monospace; letter-spacing: .25em; font-size: .75rem; color: #16c784; margin-bottom: .3rem; }
    .hero h1 { color: #f8fafc; margin: 0 0 .3rem 0; font-size: 2.1rem; line-height: 1.15; }
    .hero p { margin: 0; color: #94a3b8; }
    .kpis { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: .85rem; margin: .4rem 0 1.4rem; }
    .kpis.two { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    @media (max-width: 1000px) { .kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    .kpi { background: #131c2e; border: 1px solid #1f2d4a; border-left: 3px solid #16c784; border-radius: 12px; padding: .85rem 1.1rem; animation: fade .8s ease;
           display: flex; flex-direction: column; justify-content: space-between; min-height: 118px; }
    .kpi-label { font-size: .7rem; letter-spacing: .14em; text-transform: uppercase; color: #94a3b8; font-weight: 600; }
    .kpi-value { font-family: 'JetBrains Mono', monospace; font-size: 1.9rem; font-weight: 700; color: #f8fafc; line-height: 1.1; margin: .4rem 0 .3rem; }
    .kpi-value.name { font-family: 'Inter', sans-serif; font-size: 1.35rem; font-weight: 800; line-height: 1.2; letter-spacing: -0.01em; }
    .kpi-sub { font-size: .8rem; color: #94a3b8; }
    .kpi-sub .up { font-weight: 600; }
    .note { color: #94a3b8; font-size: .85rem; margin: -.2rem 0 .9rem; }
    .foot { margin-top: 2.2rem; padding-top: 1rem; border-top: 1px solid #1f2d4a; color: #64748b; font-size: .78rem; line-height: 1.5; }
    .stTabs [data-baseweb="tab"] { font-weight: 600; }
    section[data-testid="stSidebar"] h2 { font-size: 1.25rem !important; }
    section[data-testid="stSidebar"] h3 { font-size: 1rem !important; margin-top: .8rem !important; }
    .tbl-wrap { overflow-x: auto; border: 1px solid #1f2d4a; border-radius: 12px; background: #0f1729; margin: .3rem 0 .5rem; }
    table.tbl { border-collapse: collapse; width: 100%; font-size: .86rem; margin: 0; }
    .tbl th { text-align: left; font-size: .66rem; letter-spacing: .07em; text-transform: uppercase; color: #94a3b8; font-weight: 600; padding: .7rem .8rem;
              border-bottom: 1px solid #1f2d4a; background: #131c2e; vertical-align: bottom; line-height: 1.3; white-space: normal; }
    .tbl td { padding: .55rem .8rem; border-bottom: 1px solid #18233a; color: #e2e8f0; vertical-align: top; line-height: 1.4; }
    .tbl tr:last-child td { border-bottom: 0; }
    .tbl tbody tr:hover td { background: #16213a; }
    .tbl th.num { text-align: right; }
    .tbl td.num { text-align: right; font-family: 'JetBrains Mono', monospace; font-size: .8rem; white-space: nowrap; }
    .tbl .fit { color: #16c784; font-weight: 700; }
    .tbl-wrap.narrow { max-width: 440px; }
    .tbl .rank { color: #94a3b8; }
    .tbl .na { color: #475569; }
    .tbl .nw { white-space: nowrap; }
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
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter, sans-serif", size=12),
                      margin=dict(l=10, r=10, t=56, b=10), title=dict(font=dict(size=15), x=0, xanchor="left"))
    fig.update_xaxes(gridcolor="rgba(148,163,184,.15)", zeroline=False)
    fig.update_yaxes(gridcolor="rgba(148,163,184,.0)", zeroline=False, automargin=True)
    if height:
        fig.update_layout(height=height)
    return fig


def kpi(label, value, sub="", name=False):
    return (f'<div class="kpi"><div class="kpi-label">{html.escape(label)}</div>'
            f'<div class="kpi-value{" name" if name else ""}">{html.escape(str(value))}</div><div class="kpi-sub">{sub}</div></div>')


def kpis(cards, two=False):
    st.markdown(f'<div class="kpis{" two" if two else ""}">{"".join(cards)}</div>', unsafe_allow_html=True)


def num(v, d=1, prefix="", suffix=""):
    """Format a number for a table cell; None when the value is blank."""
    return None if v is None or pd.isna(v) else f"{prefix}{v:,.{d}f}{suffix}"


def table(headers, rows, kinds, narrow=False):
    """A styled HTML table. kinds per column: 'txt', 'nw' (text, no wrap), 'num', 'fit' (green number), 'rank'. A None cell shows a dash."""
    head = "".join(f'<th class="{"num" if k in ("num", "fit", "rank") else ""}">{html.escape(h)}</th>' for h, k in zip(headers, kinds))
    body = []
    for r in rows:
        cells = []
        for v, k in zip(r, kinds):
            if v is None:
                cells.append(f'<td class="{"num " if k in ("num", "fit", "rank") else ""}na">–</td>')
            else:
                cls = {"txt": "", "nw": "nw", "num": "num", "fit": "num fit", "rank": "num rank"}[k]
                cells.append(f'<td class="{cls}">{html.escape(str(v))}</td>')
        body.append("<tr>" + "".join(cells) + "</tr>")
    st.markdown(f'<div class="tbl-wrap{" narrow" if narrow else ""}"><table class="tbl"><thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>', unsafe_allow_html=True)


def ticker(label):
    name, state = label.rsplit(", ", 1)
    name = re.sub(r" (County|Parish|Borough|Census Area|Municipality|city|City and Borough)$", "", name)
    return f"{name.upper()} {state}"


base = load()
FACT = {f["key"]: f for f in sc.FACTORS}

# ------------------------------------------------------------------ the quiz: each answer is worth 10, 6, 3 or 0 points
ANSWERS = ["Top priority", "Very important", "Somewhat important", "Not important"]
LEVELS = [10, 6, 3, 0]
QUESTIONS = {
    "rent": "How important is low rent?",
    "jobs": "How important is a growing job market?",
    "disaster": "How important is a low disaster risk?",
    "education": "How important is a well-educated community?",
    "culture": "How important are arts and entertainment?",
    "family": "How important is living near your family?",
}
QUIZ_DEFAULT = {"rent": 0, "jobs": 1, "disaster": 2, "education": 1, "culture": 2, "family": 3}

st.sidebar.header("Build your portfolio")
st.sidebar.caption("Spread your priorities across six factors. Your answers become the weights shown on the page.")
mode = st.sidebar.radio("How do you want to tell us?", ["Take the quiz", "Use sliders"], horizontal=True)
ring = False
if mode == "Take the quiz":
    with st.sidebar.form("quiz", border=False):
        picked = {}
        for f in sc.FACTORS:
            picked[f["key"]] = st.selectbox(QUESTIONS[f["key"]], ANSWERS, index=QUIZ_DEFAULT[f["key"]], key=f"quiz_{f['key']}")
        sent = st.form_submit_button("Ring the opening bell", width="stretch", type="primary")
    if sent:
        st.session_state["quiz_points"] = {k: LEVELS[ANSWERS.index(a)] for k, a in picked.items()}
        ring = True
    raw = st.session_state.get("quiz_points", {k: LEVELS[i] for k, i in QUIZ_DEFAULT.items()})
else:
    defaults = dict(rent=8, jobs=6, disaster=3, education=4, culture=4, family=0)
    raw = {}
    for f in sc.FACTORS:
        help_text = ("Lower is better. " if not f["higher"] else "Higher is better. ") + f["unit"].capitalize() + "."
        raw[f["key"]] = st.sidebar.slider(f["label"], 0, 10, defaults[f["key"]], help=help_text)
    ring = st.sidebar.button("Ring the opening bell", width="stretch", type="primary")

HERO = """<div class="hero"><div class="eyebrow">THE COUNTY EXCHANGE</div><h1>Where should a finance graduate live?</h1>
    <p>Build your portfolio of priorities. We rank US counties by how well each one fits it.</p></div>"""
states = sorted(s for s in base.USPS.unique() if s != "PR")

# the family county is asked only when living near family matters (family points above 0), so every answer is used
fam_geoid, fam_name, fam_state = None, None, None
if raw["family"] > 0:
    st.sidebar.subheader("Where does your family live?")
    fam_state = st.sidebar.selectbox("State", sorted(base.USPS.unique()), index=None, placeholder="Choose a state",
                                     format_func=lambda s: regions.STATE_NAMES.get(s, s))
    if fam_state:
        fam_counties = base[base.USPS == fam_state].sort_values("NAME")
        fam_name = st.sidebar.selectbox("County", fam_counties.NAME.tolist(), index=None, placeholder="Choose a county")
        if fam_name:
            fam_geoid = fam_counties[fam_counties.NAME == fam_name].GEOID.iloc[0]

total = sum(raw.values())
if total == 0:
    st.markdown(HERO, unsafe_allow_html=True)
    st.warning("Every answer is worth 0 points. Choose at least one factor that matters to you to get a ranking.")
    st.stop()
weights = {k: v / total for k, v in raw.items()}      # the weights the fit score uses and the table below shows, never rescaled
if raw["family"] > 0 and fam_geoid is None:
    st.markdown(HERO, unsafe_allow_html=True)
    st.info("You said living near family matters to you. Choose the state and county where your family lives in the sidebar. "
            "Until you do, no county has a family-distance value, so none can be ranked. Nothing is guessed.")
    st.stop()

df = sc.add_distance(base, fam_geoid) if fam_geoid is not None else base.assign(family_distance=np.nan)   # no family county: blank, never zero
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
st.markdown(HERO, unsafe_allow_html=True)
if ring:
    st.balloons()
    st.audio(bell_wav(), format="audio/wav", autoplay=True)
    st.success(f"Markets open. Your top pick is {ranked.label.iloc[0]}, with a fit score of {ranked.fit.iloc[0]:.1f}.")

tab_rank, tab_compare, tab_map, tab_how = st.tabs(["Ranking", "Compare two counties", "Map", "How this works"])

# ------------------------------------------------------------------ ranking
with tab_rank:
    kpis([
        kpi("Top pick", ranked.label.iloc[0], f'<span class="up">▲ {ranked.fit.iloc[0]:.1f}</span> fit score', name=True),
        kpi("Counties ranked", f"{len(ranked):,}", "have every factor you weighted"),
        kpi("Counties not ranked", f"{len(df) - len(ranked):,}", "missing a factor you weighted"),
        kpi("Median fit score", f"{med_fit:.1f}", "across the ranked counties"),
    ])

    c1, c2 = st.columns([1.15, 1], gap="large")
    with c1:
        st.subheader("Your portfolio")
        wt = pd.DataFrame({
            "Factor": [FACT[k]["label"] for k in sc.KEYS],
            "Points": [raw[k] for k in sc.KEYS],
            "Weight (%)": [round(weights[k] * 100, 1) for k in sc.KEYS],
        })
        table(["Factor", "Better when", "Points (0 to 10)", "Weight (%)"],
              [[FACT[k]["label"], "higher" if FACT[k]["higher"] else "lower", raw[k], num(weights[k] * 100)] for k in sc.KEYS],
              ["txt", "txt", "num", "fit"])
        st.caption(f"Weight = your points / the sum of all points ({total}). The weights add to 100 percent and are used exactly as shown.")
    with c2:
        fw = px.bar(wt, x="Weight (%)", y="Factor", orientation="h", color="Factor", text="Weight (%)",
                    color_discrete_map={FACT[k]["label"]: FACTOR_COLORS[k] for k in sc.KEYS}, title="Your allocation")
        fw.update_traces(texttemplate="%{x:.1f}%", textposition="outside", cliponaxis=False)
        fw.update_layout(showlegend=False)
        fw.update_xaxes(range=[0, max(50, wt["Weight (%)"].max() + 12)], title="Weight (% of total)")
        fw.update_yaxes(categoryorder="array", categoryarray=wt.sort_values("Weight (%)")["Factor"].tolist(), title="Factor")
        st.plotly_chart(style(fw, 330), width="stretch", config=NO_BAR)
        st.caption((f"Family distance is measured from {fam_name}, {regions.STATE_NAMES.get(fam_state, fam_state)}. " if fam_geoid else "")
                   + "The axis starts at 0.")

    # ---- filter: narrow the list to a region or to certain states (scores do not change)
    st.subheader("Narrow the list")
    f1, f2 = st.columns(2, gap="large")
    reg_sel = f1.multiselect("Region", list(regions.REGIONS), placeholder="All regions")
    st_sel = f2.multiselect("State (overrides the region)", states, format_func=lambda s: regions.STATE_NAMES.get(s, s), placeholder="All states")
    if st_sel:
        allowed = set(st_sel)
    elif reg_sel:
        allowed = {s for r in reg_sel for s in regions.REGIONS[r]}
    else:
        allowed = None
    fr = (ranked if allowed is None else ranked[ranked.USPS.isin(allowed)]).reset_index(drop=True)
    fr.insert(0, "area_rank", np.arange(1, len(fr) + 1))
    area = "" if allowed is None else " in " + (", ".join(regions.STATE_NAMES[s] for s in st_sel) if st_sel else ", ".join(reg_sel))
    st.caption(f"{len(fr):,} ranked counties{area}" + ("" if allowed is None else f" (of {len(ranked):,} nationwide)")
               + ". The filter only narrows the list: every county's score still compares it with all counties in the country.")

    if len(fr) == 0:
        st.info("No county in this area has a value for every factor you weighted. Try another region or state, or give a factor with many blanks 0 points.")
    else:
        n_show = min(st.slider("How many counties to show", 5, 50, 20), len(fr))
        top = fr.head(n_show)
        st.subheader(f"Top {n_show} counties for you{area}")
        heads = ["Rank"] + ([] if allowed is None else ["US rank"]) + ["County", "Fit score (0-100)", "Rent share of income (%)", "Job growth 2018-23 (%)",
                 "Disaster declarations 2015-26", "Some college, ages 25-44 (%)", "Arts businesses per 10,000"] + (["Miles to family"] if fam_geoid else []) \
                + ["Median income, 2022 ($)", "Rent, Sept 2026 ($/month)"]
        kinds = ["rank"] + ([] if allowed is None else ["rank"]) + ["nw", "fit", "num", "num", "num", "num", "num"] + (["num"] if fam_geoid else []) + ["num", "num"]
        rows = []
        for r in top.itertuples():
            rows.append([int(r.area_rank)] + ([] if allowed is None else [int(r.rank)]) + [r.label, num(r.fit), num(r.rent_share), num(r.job_outlook_pct),
                         num(r.fema_distinct_disasters, 0), num(r.education_pct), num(r.culture_per_10k)] + ([num(r.family_distance, 0)] if fam_geoid else [])
                        + [num(r.Median_Household_Income_2022, 0, "$"), num(r.rent_2026_09, 0, "$")])
        table(heads, rows, kinds)
        st.caption("A blank cell means the source has no value for that county. Blanks are never counted as zero. "
                   + ("" if allowed is None else "Rank is the position in this list; US rank is the position among all ranked counties. ")
                   + "Sources and dates are on the How this works tab.")

        st.subheader("Charts")
        ch1, ch2 = st.columns(2, gap="large")
        with ch1:
            d = top.sort_values("fit")
            fig = px.bar(d, x="fit", y="label", orientation="h", color_discrete_sequence=[GREEN], text="fit",
                         title=f"Fit score of the top {n_show} counties{area}")
            fig.update_traces(texttemplate="%{x:.1f}", textposition="inside", insidetextanchor="end", textfont=dict(color="#06281c"))
            fig.update_xaxes(range=[0, 100], title="Fit score (0 to 100)")
            fig.update_yaxes(title="County", categoryorder="array", categoryarray=d["label"].tolist())
            st.plotly_chart(style(fig, max(400, 24 * n_show + 120)), width="stretch", config=NO_BAR)
            st.caption(f"Each bar is one county's fit score; the axis starts at 0. {len(fr):,} counties were ranked in this list. "
                       "Source: the fit score computed on the How this works tab.")
        with ch2:
            cn = contrib.loc[top["index"]].copy()
            cn.index = top["label"].values
            cn.columns = [FACT[k]["label"] for k in cn.columns]
            cl = cn.reset_index(names="County").melt(id_vars="County", var_name="Factor", value_name="Points")
            cl = cl[cl.Points.fillna(0) > 0]
            order = top["label"].tolist()[::-1]
            fig = px.bar(cl, x="Points", y="County", color="Factor", orientation="h", title="What each county's fit score is made of",
                         color_discrete_map={FACT[k]["label"]: FACTOR_COLORS[k] for k in sc.KEYS},
                         category_orders={"County": order, "Factor": [FACT[k]["label"] for k in sc.KEYS]})
            fig.update_xaxes(title="Points of the fit score", range=[0, 100])
            fig.update_yaxes(title="County")
            fig.update_layout(legend=dict(orientation="h", yanchor="top", y=-0.12, x=0, title_text=""))
            st.plotly_chart(style(fig, max(400, 24 * n_show + 130)).update_layout(margin=dict(b=110)), width="stretch", config=NO_BAR)
            st.caption("Each color is the points one factor adds to the fit score: your weight for the factor times the county's score "
                       "on it. The colors add up to the fit score.")

# ------------------------------------------------------------------ compare two counties
with tab_compare:
    st.subheader("Compare two counties side by side")
    labels = base.sort_values("label").label.tolist()
    ca, cb = st.columns(2, gap="large")
    la = ca.selectbox("First county", labels, index=labels.index("Benton County, AR"))
    lb = cb.selectbox("Second county", labels, index=labels.index("Washington County, AR"))
    ia, ib = df.index[df.label == la][0], df.index[df.label == lb][0]

    cards = []
    for name, idx in [(la, ia), (lb, ib)]:
        if pd.notna(df.loc[idx, "fit"]):
            hit = ranked.loc[ranked["index"] == idx, "rank"]
            cards.append(kpi(name, f"{df.loc[idx, 'fit']:.1f}", f"fit score · rank {int(hit.iloc[0]):,} of {len(ranked):,}"))
        else:
            missing = [FACT[k]["label"] for k in sc.KEYS if weights[k] > 0 and pd.isna(P.loc[idx, k])]
            cards.append(kpi(name, "Not ranked", "no value for " + ", ".join(missing).lower()))
    kpis(cards, two=True)

    shown = [f for f in sc.FACTORS if f["key"] != "family" or fam_geoid is not None]      # family only appears once a family county is chosen
    rows = []
    for f in shown:
        va, vb = df.loc[ia, f["col"]], df.loc[ib, f["col"]]
        sa, sb = P.loc[ia, f["key"]], P.loc[ib, f["key"]]
        d = 0 if f["key"] in ("disaster", "family") else 1
        rows.append([f["label"], SHORT_UNIT[f["key"]], "higher" if f["higher"] else "lower", num(va, d), num(vb, d), num(sa, 0), num(sb, 0)])
    table(["Factor", "Measured as", "Better when", la, lb, f"{la} score (0 to 100)", f"{lb} score (0 to 100)"], rows,
          ["txt", "txt", "txt", "num", "num", "fit", "fit"])
    st.caption("A blank means the source has no value for that county. Scores run from 0 (worst county with a value) to 100 (best)."
               + ("" if fam_geoid is not None else " Family distance is not shown because you did not say family matters to you."))
    fig = go.Figure()
    for name, idx, color in [(la, ia, GREEN), (lb, ib, AMBER)]:
        fig.add_bar(name=name, x=[f["label"] for f in shown], y=[P.loc[idx, f["key"]] for f in shown], marker_color=color)
    fig.update_layout(barmode="group", title="Factor scores, 0 (worst county) to 100 (best county)", legend=dict(orientation="h", yanchor="top", y=-0.1, x=0, title_text=""))
    fig.update_yaxes(title="Score (0 to 100)", range=[0, 100])
    fig.update_xaxes(title="Factor")
    st.plotly_chart(style(fig, 450).update_layout(margin=dict(b=70)), width="stretch", config=NO_BAR)
    st.caption("Each bar is a county's score on one factor; a missing bar means no value. The axis starts at 0. "
               "Sources and dates are on the How this works tab.")

# ------------------------------------------------------------------ map of fit scores
with tab_map:
    st.subheader("Map of fit scores")
    hover = [f"<b>{r.label}</b><br>Rank {r.rank:,} of {len(ranked):,}<br>Fit score {r.fit:.1f}" for r in ranked.itertuples()]
    fig = go.Figure(go.Choropleth(geojson=boundaries(), locations=ranked.GEOID, z=ranked.fit, zmin=0, zmax=100, colorscale="RdYlGn",
                                  text=hover, hoverinfo="text", marker_line_width=0.1, marker_line_color="#0b1220",
                                  colorbar=dict(title="Fit score<br>(0 to 100)", thickness=14, len=0.7)))
    fig.update_geos(scope="usa", projection_type="albers usa", showlakes=False, bgcolor="rgba(0,0,0,0)", showland=True, landcolor="#243049")
    fig.update_layout(title="Fit score by county, with your weights")
    st.plotly_chart(style(fig, 620), width="stretch", config=NO_BAR)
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
so the weights add to 100 percent. The Ranking tab shows the points and the weight each factor received. The site asks where your family
lives only if you give "living near family" more than 0 points, because that is the only place the answer is used: until you choose a
family county, no county has a family distance, so none can be ranked.

**2. Each factor becomes a score from 0 to 100.** For each factor the counties that have a value are ordered from worst to best,
using the direction in the table below. The best county scores 100, the worst scores 0, and the others are spread evenly by rank
(a percentile score). Counties tied on a value share the same score. A county's score says how it compares with the other counties,
not what the raw number is.

**3. The fit score is a weighted average.** Fit score = sum of (weight x score) over the factors. The weights are exactly the ones
shown on the Ranking tab, and they are never rescaled or adjusted.

**4. Counties with a missing value are left out, not guessed.** A county is ranked only if it has a value for **every factor you gave a
weight above 0**. A county with no value for one of those factors gets no fit score: a blank is never treated as zero, and its weight is
never moved to the other factors. A factor with weight 0 is ignored, so a county does not need a value for it. The more factors you
weight, the fewer counties can be ranked.

**The region and state filter.** On the Ranking tab you can narrow the list to one or more Census regions (Northeast, Midwest, South, West)
or to certain states. The filter only shortens the list and charts. Every county's score still compares it with all ranked counties in the
country, so a county's score does not change when you filter. The table shows both the rank within your filter and the US rank.

**The ticker at the top.** It shows the fit score of your 15 highest-ranked counties nationwide and how far each is above the median fit score
of all ranked counties (green means above the median).
"""
    )
    table(["Quiz answer", "Points"], [[a, p] for a, p in zip(ANSWERS, LEVELS)], ["txt", "num"], narrow=True)
    st.subheader("The six factors")
    table(["Factor", "Measured as", "Better when", "How it is computed", "Source and date", "Counties with a value"],
          [[f["label"], f["unit"], "higher" if f["higher"] else "lower", f["how"], f["source"],
            f"{int(base[f['col']].notna().sum()):,}" if f["col"] in base else f"{len(base):,}"] for f in sc.FACTORS],
          ["nw", "txt", "txt", "txt", "txt", "num"])
    st.caption("Family distance depends on the family county you choose, so once you choose one it has a value for every county (3,222). "
               "Files were downloaded between 22 October and 1 December 2026; each source's own date is in the table. "
               "The map also uses the Census Bureau's 2023 county boundary file (1:20,000,000 scale).")

    st.subheader("Worked example with your weights")
    ex = ranked.iloc[0]
    parts = []
    for k in [k for k in sc.KEYS if k != "family" or fam_geoid is not None]:
        p = P.loc[ex["index"], k]
        parts.append([FACT[k]["label"], num(p), num(weights[k] * 100), num(None if pd.isna(p) else weights[k] * p, 2)])
    table(["Factor", "Score (0 to 100)", "Your weight (%)", "Points (weight x score)"], parts, ["txt", "num", "num", "fit"])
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
- **Distance is a straight line between the Census internal (center) points of two counties,** not a driving distance.
- **The ranking is a guide, not advice.** It reflects the weights you chose and the data above; it does not know about taxes, schools, crime or climate.
"""
    )

st.markdown(
    '<div class="foot">Data: Zillow Observed Rent Index, USDA Economic Research Service, FEMA, County Health Rankings &amp; Roadmaps (2025), '
    'Census Bureau (County Business Patterns 2023, population estimates, gazetteer, boundaries). Files downloaded 22 October to 1 December 2026. '
    'Built for FINN 43203, Financial Data Analytics I, University of Arkansas. A guide to explore, not financial advice.</div>',
    unsafe_allow_html=True,
)
