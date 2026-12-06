"""Commodity exposure dashboard (Streamlit).

Run locally:  streamlit run app.py
Data: data.csv (exported from commodity_dataset_2000_2026.xlsx, summary sheet).
"""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

HERE = Path(__file__).parent
st.set_page_config(page_title="Commodity Exposure Explorer", layout="wide")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Roboto+Condensed:ital,wght@0,400;0,600;0,700;1,400&display=swap');
/* Look of the figures in the IMF World Economic Outlook: condensed sans, blue bold titles,
   italic blue unit lines, black footnotes. Colours sampled from WEO October 2026 figures. */
html, body, p, li, label, input, textarea, h1, h2, h3, h4, h5, h6,
[data-testid="stMarkdownContainer"], [data-testid="stCaptionContainer"],
[data-baseweb="select"] div, [data-testid="stWidgetLabel"], button p {
  font-family: 'Avenir Next Condensed', 'Roboto Condensed', 'Arial Narrow', Arial, sans-serif !important; }
header[data-testid="stHeader"] { display: none; }
.block-container { padding-top: 2.2rem !important; max-width: 1100px; }
.doc-title { color: #005DA6; font-size: 1.75rem; font-weight: 700; margin: 0; line-height: 1.25; }
.doc-sub { color: #222; font-size: .95rem; margin: .35rem 0 .9rem; padding-bottom: .9rem; border-bottom: 1px solid #BFBFBF; }
.fig-title { color: #005DA6; font-size: 1.2rem; font-weight: 700; margin: 2rem 0 0; line-height: 1.3; }
.fig-sub { color: #005DA6; font-style: italic; font-size: .9rem; margin: .1rem 0 .3rem; }
.ctl-head { color: #000; font-weight: 700; font-size: .9rem; margin: .3rem 0 0; }
.st-key-srcnote p, .st-key-srcnote li, .st-key-srcnote2 p { font-size: 0.78rem !important; color: #222; line-height: 1.4; margin-bottom: .2rem; }
.st-key-srcnote ul { margin-top: 0; padding-left: 1rem; }
[data-testid="stCaptionContainer"] p { color: #555; font-size: .8rem; }
.legend { display: flex; flex-wrap: wrap; gap: .6rem 2.2rem; margin: -.4rem 0 1rem; font-size: .85rem; color: #000; }
.lg-head { font-weight: 700; margin-bottom: .2rem; }
.lg-item { display: inline-flex; align-items: center; gap: .3rem; margin-right: 1rem; line-height: 1.9; }
@media (max-width: 640px) {
  .block-container { padding-top: 1.2rem !important; }
  .doc-title { font-size: 1.35rem; } .doc-sub { font-size: .85rem; } .fig-title { font-size: 1.02rem; }
}
</style>""", unsafe_allow_html=True)

# ---------------------------------------------------------------- data
df = pd.read_csv(HERE / "data.csv")
EA = set(pd.read_csv(HERE / "euro_area_members.csv").iso)
df.loc[df.imf == "Not classified", "imf"] = np.nan   # treated as missing, as in the workbook
NAME = dict(zip(df.iso, df.name))

WDI = "https://data.worldbank.org/indicator/"
BACI = ("CEPII BACI (HS1992, V202601), https://www.cepii.fr/CEPII/en/bdd_modele/bdd_modele_item.asp?id=37 ; "
        "HS6 products mapped to SITC Rev.4 with the World Bank WITS concordance H0→S4 "
        "(https://wits.worldbank.org/product_concordance.html). Net exports = exports − imports (USD), "
        "divided by nominal GDP (World Bank WDI NY.GDP.MKTP.CD). 2024. Euro area = trade with non-members only.")
CPI = ("Weights actually used in each country's latest CPI (year differs by country; see the 'year' column in the table). "
       "Weights follow the price index the central bank targets (e.g. HICP for the euro area, national CPI for Poland and Romania). ")

NUM = {  # key: (label, kind, source)
    "nx_tot": ("Commodity net exports / GDP (%)", "zero",
               BACI + " Commodities = UNCTAD primary commodities, SITC 0+1+2+3+4+68 (excl. gold and gems)."),
    "nx_en": ("Energy net exports / GDP (%)", "zero", BACI + " Energy = SITC 3."),
    "nx_food": ("Food net exports / GDP (%)", "zero", BACI + " Food = SITC 0+1+22+4."),
    "nx_min": ("Non-energy minerals net exports / GDP (%)", "zero", BACI + " Ores and metals = SITC 27+28+68."),
    "cpi_en": ("CPI energy weight (%)", "median",
               CPI + "Energy = COICOP 04.5 (electricity, gas, other fuels) + 07.2.2 (fuels for personal transport). "
               "Source priority: OECD > Eurostat > national statistics office / central bank."),
    "cpi_food": ("CPI food weight (%)", "median",
                 CPI + "Food = COICOP 01 (food and non-alcoholic beverages). "
                 "Source priority: IMF CPI dataset > OECD > Eurostat > national statistics office / central bank."),
    "rgdp": ("Real GDP, PPP (constant 2021 intl $, bn)", "median",
             f"World Bank WDI NY.GDP.MKTP.PP.KD, 2024 ({WDI}NY.GDP.MKTP.PP.KD). Euro area = sum of 21 members."),
    "rgdppc": ("Real GDP per capita, PPP (constant 2021 intl $)", "median",
               f"World Bank WDI NY.GDP.PCAP.PP.KD, 2024 ({WDI}NY.GDP.PCAP.PP.KD). "
               "Euro area = real GDP sum ÷ population sum."),
    "ngdp": ("Nominal GDP (USD bn)", "median",
             f"World Bank WDI NY.GDP.MKTP.CD, 2024 ({WDI}NY.GDP.MKTP.CD). Euro area = sum of 21 members."),
    "pop": ("Population (million)", "median",
            f"World Bank WDI SP.POP.TOTL, 2024 ({WDI}SP.POP.TOTL). Euro area = sum of 21 members."),
}
CAT = {
    "imf": ("IMF country group (Fiscal Monitor, 3 groups)",
            "IMF Fiscal Monitor, April 2026, Methodological and Statistical Appendix, Table A "
            "(https://www.imf.org/en/Publications/FM)."),
    "regime": ("Exchange rate arrangement (IMF AREAER, de facto)",
               "IMF Annual Report 2026, Appendix II, preliminary de facto classification of exchange rate "
               "arrangements (https://www.imf.org/annual-report/2026/pdfs/imf-annual-report-2026-appendices.pdf)."),
    "region": ("Region (Energy Institute, CIS merged into Europe)",
               "Energy Institute, Statistical Review of World Energy, regional definitions "
               "(https://www.energyinst.org/__data/assets/pdf_file/0009/1658142/Definitions-2025.pdf). "
               "Seven EI regions with the CIS merged into Europe; Mexico moved from North America to Latin America (South & Central America). North Africa is in Africa; "
               "Afghanistan and Pakistan in Asia Pacific; Israel in the Middle East."),
}
LABEL = {**{k: v[0] for k, v in NUM.items()}, **{k: v[0] for k, v in CAT.items()}}
SOURCE = {**{k: v[2] for k, v in NUM.items()}, **{k: v[1] for k, v in CAT.items()}}
NONE = "(none)"
SYMBOLS = ["circle", "square", "diamond", "triangle-up", "triangle-down", "cross", "x", "star",
           "pentagon", "hexagon", "hourglass", "triangle-left"]
# Report-figure palette (navy first; red reserved for highlighting)
# Colours sampled from WEO October 2026 figures (blue, dark red, gold, green, lavender, light blue)
COLORS = ["#005DA6", "#A81828", "#F0B848", "#487030", "#8098C8", "#74A7CE", "#8C8C8C",
          "#C88078", "#98A880", "#404040", "#C0D8E8", "#5878B8"]
GROUP_STYLE = {  # WEO convention: advanced economies red squares, emerging/developing gold diamonds
    "Advanced Economies": ("square", "#A81828"),
    "Middle-income EMDE": ("diamond", "#F0B848"),
    "Low-income developing countries": ("circle", "#005DA6"),
}
# AREAER categories from hardest peg to freest float, coloured red (pegs) -> gold/green (soft) -> blue (floats)
REGIME_STYLE = {
    "No separate legal tender": "#6E0F1A", "Currency board": "#A81828", "Conventional peg": "#C88078",
    "Stabilized arrangement": "#F0B848", "Crawling peg": "#B8860B", "Crawl-like arrangement": "#487030",
    "Pegged exchange rate within horizontal bands": "#98A880", "Other managed arrangement": "#8C8C8C",
    "Floating": "#74A7CE", "Free floating": "#005DA6",
}
REGION_STYLE = {
    "North America": "#005DA6", "Latin America": "#487030", "Europe & CIS": "#8098C8",
    "Middle East": "#F0B848", "Africa": "#A81828", "Asia Pacific": "#74A7CE",
}
HL = "#000000"   # highlighted economies: black outline and black label
NAVY = "#005DA6"
GRID = "#D9D9D9"
AXIS = "#000000"
FONT = '"Avenir Next Condensed", "Roboto Condensed", "Arial Narrow", Arial, sans-serif'

if "sel" not in st.session_state:
    st.session_state.sel = []


def fmt(v, k):
    if pd.isna(v):
        return "n/a"
    if k in ("rgdppc",):
        return f"{v:,.0f}"
    if k in ("rgdp", "ngdp"):
        return f"{v:,.1f}"
    return f"{v:,.2f}"


def cat_values(key, mask):
    """Return (series of category labels, description) for the colour or shape variable.
    The median is taken over the economies in the selected sample (mask) that have data."""
    if key in CAT:
        return df[key], None
    v = df[key]
    if NUM[key][1] == "zero":
        lab = np.where(v.isna(), None, np.where(v > 0, "> 0 (net exporter)", "≤ 0 (net importer)"))
        return pd.Series(lab, index=df.index), "split at zero"
    base = v[mask].dropna()
    med = base.median()
    lab = np.where(v.isna(), None, np.where(v > med, f"Above median ({fmt(med, key)})",
                                              f"At or below median ({fmt(med, key)})"))
    return pd.Series(lab, index=df.index), f"split at the median of the {len(base)} economies in the sample with data"


# ---------------------------------------------------------------- controls
st.markdown(
    '<div class="doc-title">Commodity Exposure across Economies</div>'
    '<div class="doc-sub">Net commodity trade and CPI basket weights for 197 economies (World Bank list; the euro area '
    'is treated as one unit of 21 members). Data are for 2024, except CPI weights, which are each economy\'s latest '
    'weights in use.</div>', unsafe_allow_html=True)


def fig_title(num, title, sub=None):
    st.markdown(f'<div class="fig-title"><span class="num">{num}.</span> {title}</div>'
                + (f'<div class="fig-sub">{sub}</div>' if sub else ""), unsafe_allow_html=True)

# ---- sample filter
with st.container(key="controls"):
    st.markdown('<div class="ctl-head">Sample</div>', unsafe_allow_html=True)
    IMF_OPTS = ["Advanced Economies", "Middle-income EMDE", "Low-income developing countries", "Not classified"]
    REG_NONE = "No IMF classification"
    REG_OPTS = sorted(df.regime.dropna().unique()) + [REG_NONE]
    NX_KEYS = ["nx_tot", "nx_en", "nx_food", "nx_min"]
    NX_SHORT = {"nx_tot": "commodities", "nx_en": "energy", "nx_food": "food", "nx_min": "non-energy minerals"}
    NX_OPTS = ["All"] + [f"{k}|{c}" for k in NX_KEYS for c in ("exp", "imp")]
    mode = st.radio("Sample", ["All economies", "Choose a subset"], horizontal=True, label_visibility="collapsed")
    if mode == "All economies":
        imf_pick, reg_pick, nx_pick = IMF_OPTS, REG_OPTS, "All"
    else:
        f1, f2, f3 = st.columns([2, 2, 1.4])
        imf_pick = f1.multiselect("IMF country group", IMF_OPTS, default=IMF_OPTS)
        reg_pick = f2.multiselect("Exchange rate arrangement", REG_OPTS, default=REG_OPTS)
        nx_pick = f3.selectbox("Net trade position", NX_OPTS, format_func=lambda o: "All economies" if o == "All" else
                               (f"Net exporters of {NX_SHORT[o.split('|')[0]]} (> 0)" if o.endswith("exp")
                                else f"Net importers of {NX_SHORT[o.split('|')[0]]} (≤ 0)"))
    samp = df.imf.fillna("Not classified").isin(imf_pick) & df.regime.fillna(REG_NONE).isin(reg_pick)
    samp_desc = []
    if set(imf_pick) != set(IMF_OPTS):
        samp_desc.append("IMF group: " + ", ".join(imf_pick))
    if set(reg_pick) != set(REG_OPTS):
        samp_desc.append("exchange rate arrangement: " + ", ".join(reg_pick))
    if nx_pick != "All":
        k, c = nx_pick.split("|")
        samp &= (df[k] > 0) if c == "exp" else (df[k] <= 0)
        samp_desc.append(f"net {'exporters' if c == 'exp' else 'importers'} of {NX_SHORT[k]} ({LABEL[k]} "
                         f"{'> 0' if c == 'exp' else '≤ 0'})")

    st.markdown('<div class="ctl-head">Variables</div>', unsafe_allow_html=True)
    num_keys = list(NUM)
    all_keys = num_keys + list(CAT)
    c1, c2, c3, c4, c5 = st.columns(5)
    xk = c1.selectbox("Horizontal axis", num_keys, index=num_keys.index("nx_en"), format_func=LABEL.get)
    yk = c2.selectbox("Vertical axis", num_keys, index=num_keys.index("cpi_en"), format_func=LABEL.get)
    sk = c3.selectbox("Point size", [NONE] + num_keys, index=1 + num_keys.index("rgdp"),
                      format_func=lambda k: LABEL.get(k, k))
    ck = c4.selectbox("Point colour", [NONE] + all_keys, index=1 + all_keys.index("regime"),
                      format_func=lambda k: LABEL.get(k, k))
    hk = c5.selectbox("Point shape", [NONE] + all_keys, index=1 + all_keys.index("imf"),
                      format_func=lambda k: LABEL.get(k, k))
    x_pos = (df[xk].dropna() > 0).all()
    y_pos = (df[yk].dropna() > 0).all()
    s_pos = sk != NONE and (df[sk].dropna().abs() > 0).all()
    l1, l2, l3, _ = st.columns([1, 1, 1, 1])
    xlog = l1.checkbox("Log scale (horizontal)", value=False, disabled=not x_pos,
                       help="Available only when every value is positive.")
    ylog = l2.checkbox("Log scale (vertical)", value=False, disabled=not y_pos,
                       help="Available only when every value is positive.")
    slog = l3.checkbox("Log scale (size)", value=True, disabled=not s_pos,
                       help="Point diameter grows with the logarithm of the size variable, so small and large "
                            "economies are both visible. Available only when every value is non-zero.") and s_pos

chosen = [("Horizontal axis", xk), ("Vertical axis", yk)]
if sk != NONE:
    chosen.append(("Point size", sk))
if ck != NONE:
    chosen.append(("Point colour", ck))
if hk != NONE:
    chosen.append(("Point shape", hk))

ALL = pd.Series(["All economies"] * len(df), index=df.index)
colour, colour_note = cat_values(ck, samp) if ck != NONE else (ALL, None)
shape, shape_note = cat_values(hk, samp) if hk != NONE else (ALL, None)

ok = samp & df[xk].notna() & df[yk].notna() & shape.notna() & colour.notna()
if sk != NONE:
    ok &= df[sk].notna()
plot = df[ok].copy()
plot["shape"] = shape[ok]
plot["colour"] = colour[ok]

# ---------------------------------------------------------------- selection helpers
def to_unit(iso):
    return "EA21" if iso in EA else iso


def set_sel_from_event(key, field):
    ev = st.session_state.get(key)
    if not ev:
        return
    pts = ev.get("selection", {}).get("points", [])
    isos = []
    for p in pts:
        v = p.get(field)
        if isinstance(v, list):
            v = v[0]
        if v:
            isos.append(to_unit(v))
    if isos:
        st.session_state.sel = sorted(set(isos))


def on_scatter():
    set_sel_from_event("scatter", "customdata")


def on_map():
    set_sel_from_event("map", "location")


def on_table():
    ev = st.session_state.get("table")
    rows = ev.get("selection", {}).get("rows", []) if ev else []
    if rows:
        st.session_state.sel = sorted(set(st.session_state.table_isos[r] for r in rows))


sel = set(st.session_state.sel)

# ---------------------------------------------------------------- scatter
fig = go.Figure()


def ordered(series, key):
    vals = series.dropna().unique()
    if key == "regime":
        return [c for c in REGIME_STYLE if c in set(vals)]
    if key == "imf":
        return [c for c in GROUP_STYLE if c in set(vals)]
    if key == "region":
        return [c for c in REGION_STYLE if c in set(vals)]
    return sorted(vals, key=str)


ccats = ordered(plot["colour"], ck)
hcats = ordered(plot["shape"], hk)
if ck == NONE:
    cmap = {"All economies": COLORS[0]}
elif ck == "imf":
    cmap = {c: GROUP_STYLE[c][1] for c in ccats}
elif ck == "regime":
    cmap = {c: REGIME_STYLE[c] for c in ccats}
elif ck == "region":
    cmap = {c: REGION_STYLE[c] for c in ccats}
else:
    cmap = {c: COLORS[i % len(COLORS)] for i, c in enumerate(ccats)}
if hk == NONE:
    smap = {"All economies": "circle"}
elif hk == "imf":
    smap = {c: GROUP_STYLE[c][0] for c in hcats}
else:
    smap = {c: SYMBOLS[i % len(SYMBOLS)] for i, c in enumerate(hcats)}
def diam(v):
    """Point diameter in pixels.
    Linear: area proportional to |value| (largest point 46 px).
    Log: diameter grows linearly with log10(|value|), from 4 px (smallest in the plot) to 26 px (largest)."""
    v = np.abs(np.asarray(v, dtype=float))
    if slog:
        return 4 + 22 * (np.log10(v) - LMIN) / max(LMAX - LMIN, 1e-9)
    return np.maximum(4, 46 * np.sqrt(v / VMAX))


if sk != NONE:
    raw_s = plot[sk].abs()
    VMAX = raw_s.max() if raw_s.max() > 0 else 1
    if slog:
        LMIN, LMAX = np.log10(raw_s.min()), np.log10(raw_s.max())
    sv = pd.Series(diam(plot[sk]), index=plot.index)
hover = (
    "<b>%{text}</b><br>" + f"{LABEL[xk]}: " + "%{customdata[1]}<br>" + f"{LABEL[yk]}: " + "%{customdata[2]}"
    + (f"<br>{LABEL[sk]}: " + "%{customdata[3]}" if sk != NONE else "")
    + (f"<br>{LABEL[ck]}: " + "%{customdata[4]}" if ck != NONE else "")
    + (f"<br>{LABEL[hk]}: " + "%{customdata[5]}" if hk != NONE else "") + "<extra></extra>"
)
for cc in ccats:
    for hc in hcats:
        d = plot[(plot["colour"] == cc) & (plot["shape"] == hc)]
        if d.empty:
            continue
        cd = np.stack([d.iso, d[xk].map(lambda v: fmt(v, xk)), d[yk].map(lambda v: fmt(v, yk)),
                       d[sk].map(lambda v: fmt(v, sk)) if sk != NONE else d.iso,
                       d["colour"].astype(str), d["shape"].astype(str)], axis=1)
        is_sel = d.iso.isin(sel)
        fig.add_trace(go.Scatter(
            x=d[xk], y=d[yk], mode="markers", name=f"{cc} / {hc}", text=d.name, customdata=cd,
            hovertemplate=hover, showlegend=False,
            marker=dict(
                symbol=smap[hc], color=cmap[cc],
                size=(sv[d.index] if sk != NONE else 11), sizemode="diameter",
                opacity=np.where(is_sel, 1.0, 0.4 if sel else 0.85).tolist(),
                line=dict(color=np.where(is_sel, HL, "white").tolist(),
                          width=np.where(is_sel, 2.5, 0.6).tolist()),
            ),
        ))
# labels for highlighted points
hs = plot[plot.iso.isin(sel)]
if len(hs):
    fig.add_trace(go.Scatter(x=hs[xk], y=hs[yk], mode="text", text=hs.name, textposition="top center",
                             textfont=dict(color=HL, size=13, family=FONT, weight="bold"), hoverinfo="skip", showlegend=False))
fig.update_layout(
    height=600, margin=dict(l=10, r=10, t=10, b=10), template="simple_white",
    plot_bgcolor="white", paper_bgcolor="white",
    font=dict(family=FONT, size=13, color="#1A1A1A"),
    xaxis=dict(title=dict(text=LABEL[xk], font=dict(size=13)), type="log" if xlog else "linear",
               zeroline=NUM[xk][1] == "zero", showgrid=False, showline=True, linecolor=AXIS, linewidth=1,
               mirror=False, ticks="outside", ticklen=4, tickcolor=AXIS,
               zerolinecolor="#000000", zerolinewidth=1),
    yaxis=dict(title=dict(text=LABEL[yk], font=dict(size=13)), type="log" if ylog else "linear",
               zeroline=NUM[yk][1] == "zero", showgrid=False,
               showline=False, mirror="ticks", ticks="inside", ticklen=6, tickcolor=AXIS,
               zerolinecolor="#000000", zerolinewidth=1),
    showlegend=False,
    hoverlabel=dict(bgcolor="white", bordercolor="#000000", font=dict(family=FONT, size=12, color="#1A1A1A")),
    clickmode="event+select", dragmode="zoom",
)
# reference lines: net exports at zero (axis zero line), other variables at the sample median.
# Drawn as line traces in data units so they also show on log axes.
ref_notes = []
xs, ys = plot[xk].astype(float), plot[yk].astype(float)
for axis, k in (("x", xk), ("y", yk)):
    if NUM[k][1] != "median":
        continue
    base = df.loc[samp, k].dropna()
    med = base.median()
    other = ys if axis == "x" else xs
    lo, hi = other.min(), other.max()
    if (ylog if axis == "x" else xlog):
        pad = (hi / lo) ** 0.04
        lo, hi = lo / pad, hi * pad
    else:
        pad = 0.04 * (hi - lo)
        lo, hi = lo - pad, hi + pad
    seg = dict(x=[med, med], y=[lo, hi]) if axis == "x" else dict(x=[lo, hi], y=[med, med])
    fig.add_trace(go.Scatter(**seg, mode="lines", line=dict(color="#000000", width=1.2),
                             hoverinfo="skip", showlegend=False))
    ax_ = med if axis == "x" else hi
    ay_ = hi if axis == "x" else med
    # annotations on a log axis take log10 coordinates
    fig.add_annotation(x=np.log10(ax_) if xlog else ax_, y=np.log10(ay_) if ylog else ay_,
                       xref="x", yref="y", text=f"median {fmt(med, k)}", showarrow=False,
                       xanchor="left" if axis == "x" else "right", yanchor="top" if axis == "x" else "bottom",
                       font=dict(size=12, color="#000000", family=FONT))
    ref_notes.append(f"Black line on the {'horizontal' if axis == 'x' else 'vertical'} axis = median of "
                     f"{LABEL[k]} across the {len(base)} economies in the sample with data ({fmt(med, k)}).")

def bare(k):
    """Label without the trailing unit in brackets."""
    return LABEL[k].rsplit(" (", 1)[0]


def lower1(t):
    """Lower-case the first letter unless it starts an acronym (CPI, GDP)."""
    return t if t[:2].isupper() else t[:1].lower() + t[1:]


def unit(k):
    return LABEL[k].rsplit(" (", 1)[1].rstrip(")") if " (" in LABEL[k] else ""


fig_title("Figure 1", f"{bare(yk)} and {lower1(bare(xk))}",
          f"({unit(yk)}, vertical axis; {unit(xk)}, horizontal axis; "
          + ("CPI weights latest in use, other data 2024)" if "cpi" in xk + yk else "2024)"))
st.caption(f"{len(plot)} of {int(samp.sum())} economies in the selected sample shown ({len(df)} in total). "
           + (("Point diameter grows with the logarithm of the size variable. " if slog else
               "Point area is proportional to the absolute value of the size variable. ") if sk != NONE else "")
           + "Hover (or tap on a phone) for the country name; click a point (Shift+click for several) to highlight it in the map and table. "
           "Drag a box to zoom (or use the + / − buttons at the top right); double-click or press the home button to reset.")
st.plotly_chart(fig, width="stretch", key="scatter", on_select=on_scatter,
                selection_mode=("points",),
                config={"scrollZoom": False, "displayModeBar": True, "displaylogo": False,
                        "modeBarButtons": [["zoom2d", "pan2d", "zoomIn2d", "zoomOut2d", "resetScale2d"]]})


# ---- legend: one block each for colour, shape and size (drawn in HTML so it wraps on phones)
def svg_symbol(sym, color, d=13):
    """Small inline SVG of a marker symbol, matching the plotly symbol names in SYMBOLS."""
    r, c = d / 2, d / 2
    pts = {
        "square": [(1, 1), (d - 1, 1), (d - 1, d - 1), (1, d - 1)],
        "diamond": [(c, 0), (d, c), (c, d), (0, c)],
        "triangle-up": [(c, 0.5), (d - 0.5, d - 1), (0.5, d - 1)],
        "triangle-down": [(0.5, 1), (d - 0.5, 1), (c, d - 0.5)],
        "triangle-left": [(0.5, c), (d - 1, 0.5), (d - 1, d - 0.5)],
        "pentagon": [(c + r * np.sin(2 * np.pi * k / 5), c - r * np.cos(2 * np.pi * k / 5)) for k in range(5)],
        "hexagon": [(c + r * np.cos(np.pi * k / 3), c + r * np.sin(np.pi * k / 3)) for k in range(6)],
        "star": [(c + (r if k % 2 == 0 else r * 0.45) * np.sin(np.pi * k / 5),
                  c - (r if k % 2 == 0 else r * 0.45) * np.cos(np.pi * k / 5)) for k in range(10)],
        "hourglass": [(1, 1), (d - 1, 1), (1, d - 1), (d - 1, d - 1)],
        "cross": [(c - 2, 0), (c + 2, 0), (c + 2, c - 2), (d, c - 2), (d, c + 2), (c + 2, c + 2), (c + 2, d),
                  (c - 2, d), (c - 2, c + 2), (0, c + 2), (0, c - 2), (c - 2, c - 2)],
    }
    if sym == "x":
        shape_ = (f'<path d="M1,1 L{d-1},{d-1} M{d-1},1 L1,{d-1}" stroke="{color}" stroke-width="3"/>')
    elif sym in pts:
        shape_ = '<polygon points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts[sym]) + f'" fill="{color}"/>'
    else:
        shape_ = f'<circle cx="{c}" cy="{c}" r="{r - 0.5}" fill="{color}"/>'
    return f'<svg width="{d}" height="{d}" viewBox="0 0 {d} {d}" style="vertical-align:middle">{shape_}</svg>'


def nice(v):
    if v <= 0:
        return v
    mag = 10 ** np.floor(np.log10(v))
    return float(np.round(v / mag) * mag)


blocks = []
if ck != NONE:
    items = "".join(f'<span class="lg-item">{svg_symbol("square", cmap[c])} {c}</span>' for c in ccats)
    blocks.append(f'<div class="lg-block"><div class="lg-head">Colour: {LABEL[ck]}'
                  + (f" ({colour_note})" if colour_note else "") + f'</div>{items}</div>')
if hk != NONE:
    items = "".join(f'<span class="lg-item">{svg_symbol(smap[c], "#595959")} {c}</span>' for c in hcats)
    blocks.append(f'<div class="lg-block"><div class="lg-head">Shape: {LABEL[hk]}'
                  + (f" ({shape_note})" if shape_note else "") + f'</div>{items}</div>')
if sk != NONE and sv.max() > 0:
    raw = plot[sk].abs()
    if slog:   # spread reference values evenly in logs: largest, middle, smallest
        refs = sorted({nice(raw.max()), nice(10 ** np.log10(raw).median()), nice(raw.min())}, reverse=True)
    else:
        refs = sorted({nice(raw.max()), nice(raw.quantile(0.9)), nice(raw.median())}, reverse=True)
    items = ""
    for v in refs:
        dia = float(np.clip(diam([v])[0], 3, 48))
        num = f"{v:,.0f}" if v >= 10 else f"{v:,.2g}"
        items += (f'<span class="lg-item"><svg width="{dia + 2:.0f}" height="{dia + 2:.0f}" style="vertical-align:middle">'
                  f'<circle cx="{dia / 2 + 1:.1f}" cy="{dia / 2 + 1:.1f}" r="{dia / 2:.1f}" fill="none" '
                  f'stroke="#595959" stroke-width="1"/></svg> {num}</span>')
    blocks.append(f'<div class="lg-block"><div class="lg-head">Size: {LABEL[sk]}'
                  + (" (log scale)" if slog else "") + f'</div>{items}</div>')
if blocks:
    st.markdown('<div class="legend">' + "".join(blocks) + "</div>", unsafe_allow_html=True)

def clear_sel():
    st.session_state.sel = []


b1, b2 = st.columns([4, 1])
b1.multiselect("Highlighted economies", options=sorted(df.iso, key=lambda i: NAME[i]),
               key="sel", format_func=lambda i: NAME[i])
b2.button("Clear highlight", on_click=clear_sel)

# ---------------------------------------------------------------- map
map_title = st.empty()
mk = st.selectbox("Map colour", num_keys, index=num_keys.index(yk), format_func=LABEL.get)
with map_title.container():
    fig_title("Figure 2", f"{bare(mk)} across economies", f"({unit(mk)}; " +
              ("latest weights in use)" if mk.startswith("cpi") else "2024)"))
mp = df[df.iso != "EA21"][["iso", "name", mk]].copy()
ea_val = df.loc[df.iso == "EA21", mk].iloc[0]
mp = pd.concat([mp, pd.DataFrame({"iso": sorted(EA), "name": [f"Euro area (member: {i})" for i in sorted(EA)],
                                  mk: ea_val})])
mp = mp[mp[mk].notna()]
v = mp[mk]
if NUM[mk][1] == "zero":
    lim = np.nanpercentile(v.abs(), 95)
    # diverging: net importers red, net exporters blue, white at zero
    cs = [[0, "#A81828"], [0.25, "#C88078"], [0.5, "#F5F5F5"], [0.75, "#74A7CE"], [1, "#005DA6"]]
    zmin, zmax, zmid = -lim, lim, 0
else:
    cs = [[0, "#D0E0F0"], [0.35, "#90B8D8"], [0.7, "#4088B8"], [1, "#005DA6"]]
    zmin, zmax, zmid = np.nanpercentile(v, 2), np.nanpercentile(v, 98), None
mfig = go.Figure(go.Choropleth(
    locations=mp.iso, z=v, text=mp.name, colorscale=cs, zmin=zmin, zmax=zmax, zmid=zmid,
    marker_line_color="white", marker_line_width=0.4,
    colorbar=dict(title=dict(text=LABEL[mk], side="top", font=dict(size=12, color="#000000")), orientation="h", thickness=10,
                  outlinewidth=0, tickfont=dict(size=11),
                  len=0.6, x=0.5, xanchor="center", y=-0.02, yanchor="top"),
    hovertemplate="<b>%{text}</b><br>%{z:,.2f}<extra></extra>",
))
sel_map = sorted({i for s in sel for i in (EA if s == "EA21" else [s])})
if sel_map:
    mfig.add_trace(go.Choropleth(
        locations=sel_map, z=[1] * len(sel_map), colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]],
        showscale=False, marker_line_color="#000000", marker_line_width=2.2, hoverinfo="skip"))
mfig.update_geos(showframe=False, showcoastlines=False, projection_type="natural earth",
                 projection_rotation=dict(lon=0), lataxis_range=[-58, 85],
                 showcountries=True, countrycolor="#FFFFFF", landcolor="#D9D9D9", showland=True)
mfig.update_layout(height=430, margin=dict(l=0, r=0, t=0, b=60), font=dict(family=FONT, size=12))
st.plotly_chart(mfig, width="stretch", key="map", on_select=on_map, selection_mode=("points",),
                config={"scrollZoom": False, "displayModeBar": False})
# ---------------------------------------------------------------- table
fig_title("Table 1", "Data for all economies and variables", "(Values for 2024; CPI weights latest in use, with year)")
cols = ["name", "iso", "region", "imf", "regime", "rgdp", "rgdppc", "ngdp", "pop", "nx_tot", "nx_en", "nx_food", "nx_min",
        "cpi_food", "cpi_food_yr", "cpi_en", "cpi_en_yr"]
heads = {"name": "Economy", "iso": "ISO3", "cpi_food_yr": "CPI food weight: year", "cpi_en_yr": "CPI energy weight: year",
         **LABEL}
tab = df[cols].copy()
tab["_sel"] = tab.iso.isin(sel)
tab = tab.sort_values(["_sel", "name"], ascending=[False, True]).reset_index(drop=True)
st.session_state.table_isos = list(tab.iso)
show = tab.drop(columns="_sel").rename(columns=heads)
for c in ["CPI food weight: year", "CPI energy weight: year"]:
    show[c] = show[c].astype("Int64")
for c in ["IMF country group (Fiscal Monitor, 3 groups)", "Exchange rate arrangement (IMF AREAER, de facto)"]:
    show[c] = show[c].fillna("")
styled = show.style.apply(
    lambda r: ["background-color: #D0E0F0; font-weight: 700" if tab.loc[r.name, "_sel"] else "" for _ in r], axis=1
).format(precision=2, na_rep="")
st.caption("Highlighted economies are listed first. Click a row to highlight it.")
st.dataframe(styled, width="stretch", height=520, hide_index=True, key="table",
             column_config={"Economy": st.column_config.TextColumn(pinned=True, width="medium")},
             on_select=on_table, selection_mode="multi-row")

# ---------------------------------------------------------------- sources & notes (after all figures)
st.markdown('<div class="fig-title">Sources and notes</div>', unsafe_allow_html=True)
with st.container(key="srcnote"):
    st.markdown("**Sources:**")
    uses = {}
    for role, k in chosen:
        uses.setdefault(k, []).append(f"Figure 1 {role.lower()}")
    uses.setdefault(mk, []).append("Figure 2")
    for k in list(NUM) + list(CAT):
        uses.setdefault(k, [])
        uses[k].append("Table 1")
    for k, where in uses.items():
        st.markdown(f"- *{LABEL[k]}* ({'; '.join(where)}): {SOURCE[k]}")

    st.markdown("**Notes:**")
    st.markdown("**Figure 1. Sample:** " + ("all economies" if not samp_desc else "; ".join(samp_desc))
                + f" ({int(samp.sum())} economies).")
    excluded = df[samp & ~ok].sort_values("name")
    st.markdown(f"**Economies in the sample but not shown in Figure 1 ({len(excluded)}):** "
                + (", ".join(excluded.name) if len(excluded) else "none"))
    st.markdown("**Reason: economies in the sample with no data, by variable**")
    for role, k in chosen:
        miss = df[samp & df[k].isna()].sort_values("name")
        st.markdown(f"- *{role} — {LABEL[k]}* ({len(miss)}): " + (", ".join(miss.name) if len(miss) else "none"))
    if shape_note:
        st.markdown(f"- Point shape: {LABEL[hk]} is {shape_note}.")
    if colour_note:
        st.markdown(f"- Point colour: {LABEL[ck]} is {colour_note}.")
    if sk != NONE and slog:
        st.markdown(f"- Point size: diameter grows linearly with log10 of {LABEL[sk]} (4 px for the smallest economy shown, 26 px for the largest).")
    for t in ref_notes:
        st.markdown(f"- {t}")
    st.markdown("**Figure 2:** euro-area members are shaded with the euro-area value. Grey = no data. "
                "Click a country to highlight it.")
    st.markdown("**Table 1:** the euro area is one row (EA21). Blank cells = no data.")
