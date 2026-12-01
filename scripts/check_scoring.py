"""Check the scoring against an independent calculation, and run the app headless to catch errors.

Usage: python -I scripts/check_scoring.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
import scoring as sc

df = sc.add_distance(sc.load(), "05007")
raw = dict(rent=8, jobs=6, disaster=3, education=4, culture=4, family=0)
w = {k: v / sum(raw.values()) for k, v in raw.items()}
P, fit, complete, contrib = sc.fit_scores(df, w)
print("weights as given:", {k: round(v, 3) for k, v in w.items()}, "sum", round(sum(w.values()), 6))
print("ranked:", int(fit.notna().sum()), "of", len(df), "| fit range", round(fit.min(), 1), "to", round(fit.max(), 1))
# a county missing a weighted factor has no fit score; a county with every weighted factor has one
need = [k for k in sc.KEYS if w[k] > 0]
print("every ranked county has all weighted factors:", bool(df.loc[fit.notna(), [sc.COLS[k] for k in need]].notna().all().all()))
print("no unranked county has all weighted factors:", not bool(df.loc[fit.isna(), [sc.COLS[k] for k in need]].notna().all(axis=1).any()))
print("contributions add to fit:", bool(np.allclose(contrib.sum(axis=1)[fit.notna()], fit[fit.notna()])))
for gid in ["05007", "05143", df.loc[fit.idxmax(), "GEOID"]]:
    i = df.index[df.GEOID == gid][0]
    tot = 0
    for f in sc.FACTORS:
        if w[f["key"]] == 0:
            continue
        col = df[f["col"]].dropna()
        v = df.loc[i, f["col"]]
        better = (col < v).sum() if f["higher"] else (col > v).sum()
        p = (better + ((col == v).sum() - 1) / 2) / (len(col) - 1) * 100
        tot += w[f["key"]] * p
    print(f"{df.loc[i, 'label']}: app fit {fit[i]:.3f}, independent {tot:.3f}, same {abs(fit[i] - tot) < 1e-9}")
print(df.assign(fit=fit).sort_values("fit", ascending=False).head(5)[["label", "fit"]].round(1).to_string(index=False))
raw0 = dict(raw, rent=0)
w0 = {k: v / sum(raw0.values()) for k, v in raw0.items()}
print("rent weight 0 -> ranked", int(sc.fit_scores(df, w0)[1].notna().sum()))

import re, time
from streamlit.testing.v1 import AppTest


def cards(at):
    """The numbers on the summary cards, read from the page."""
    md = " ".join(m.value for m in at.markdown)
    return re.findall(r'kpi-label">([^<]+)</div><div class="kpi-value[^"]*">([^<]+)', md)


def weights_table(at):
    """Factor, points and weight from the first table on the page (the portfolio table)."""
    md = " ".join(m.value for m in at.markdown)
    first = re.search(r'<table class="tbl">(.*?)</table>', md, re.S).group(1)
    rows = re.findall(r"<tr>(.*?)</tr>", first.split("<tbody>")[1], re.S)
    return [re.findall(r">([^<]*)</td>", r) for r in rows]


t0 = time.time()
at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=180).run()
print(f"quiz mode (default): exceptions {[e.value for e in at.exception]} | run time {time.time() - t0:.1f}s")
print("   cards:", cards(at))
print("   points and weights:", [(r[0], r[2], r[3]) for r in weights_table(at)])
at.sidebar.selectbox[0].set_value(at.sidebar.selectbox[0].options[3])      # rent: "Not important"
at.sidebar.button[0].click().run()
print("   after the quiz is submitted: exceptions", len(at.exception), "| bell message:", [x.value for x in at.success],
      "| rent points:", weights_table(at)[0][2])
at.sidebar.radio[0].set_value("Use sliders").run()
print("sliders mode: exceptions", len(at.exception), "| sliders:", len(at.sidebar.slider), "| cards:", cards(at)[:3])
at.sidebar.slider[0].set_value(0).run()
print("rent slider 0: exceptions", len(at.exception), "| cards:", cards(at)[1:3])
for s_ in at.sidebar.slider:
    s_.set_value(0)
at.run()
print("all sliders 0: warning:", [x.value for x in at.warning])
