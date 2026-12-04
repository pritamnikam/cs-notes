"""Capability -> COBOL code finder: confidence dial + live threshold demo with dummy data.

Run:  pip install -U streamlit pandas
      streamlit run app.py

Layout: a big High/Medium/Low/No-match bar on top, one Strictness slider, results below update live.
Replace PROGRAMS / CAPABILITIES and raw_search() with your real pipelines.
"""
import difflib
import re
import time

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Code Finder", page_icon="🧭", layout="wide")

COLORS = {"High": "#2e9e5b", "Medium": "#e0b100", "Low": "#e8802a", "No match": "#9aa0a6"}
METHODS = ["Keyword", "Semantic", "Hybrid", "LLM verdict"]

st.markdown(
    """
    <style>
      .block-container {padding-top: 1.5rem; max-width: 900px;}
      .steps {display:flex; gap:.5rem; align-items:center; margin: .5rem 0 1.5rem;}
      .step {padding:.35rem .9rem; border-radius:999px; font-size:.9rem;
             border:1px solid rgba(128,128,128,.35); opacity:.55;}
      .step.active {background:#3b6cf6; color:white; border-color:#3b6cf6; opacity:1; font-weight:600;}
      .step.done {opacity:1; border-color:#2e9e5b; color:#2e9e5b;}
      .arrow {opacity:.4;}
      .card {border:1px solid rgba(128,128,128,.25); border-radius:16px;
             padding:1.1rem 1.3rem; margin-top:.8rem;}
      .badge {display:inline-block; padding:.15rem .7rem; border-radius:999px;
              color:white; font-weight:600; font-size:.85rem;}
      .prog {font-size:1.4rem; font-weight:700; letter-spacing:.5px; margin:.3rem 0 .1rem;}
      .lane {border-top:5px solid; padding:.4rem .2rem; font-weight:700; font-size:1.05rem;}
      .cap {font-weight:600; line-height:1.25;}
      .sub {opacity:.7; font-size:.85rem;}
      .gauge {display:flex; height:64px; border-radius:16px; overflow:hidden; margin:.4rem 0 .5rem;}
      .seg {display:flex; flex-direction:column; align-items:center; justify-content:center;
            color:white; font-weight:700; line-height:1.1; transition: width .3s;}
      .seg .n {font-size:1.5rem;} .seg .l {font-size:.7rem; font-weight:500; opacity:.9;}
      .legend {display:flex; gap:1.4rem; flex-wrap:wrap; font-size:.9rem; opacity:.85;}
      .row-cap {font-weight:600;}
    </style>
    """,
    unsafe_allow_html=True,
)

# -------------------------------------------------------------------- DATA
PROGRAMS = {  # program -> (domain, summary)
    "BILLLATE.cbl": ("Billing", "Computes late fee based on days past due and account tier"),
    "BILLSTMT.cbl": ("Billing", "Builds monthly customer statement records"),
    "BILLNOTE.cbl": ("Billing", "Writes overdue notice letters to the print queue"),
    "PAYAPPLY.cbl": ("Payments", "Applies incoming payment to open invoices"),
    "PAYDUPCK.cbl": ("Payments", "Flags payments with same amount, payer and date"),
    "ACCTCLOS.cbl": ("Accounts", "Closes accounts after 24 months of inactivity"),
    "ACCTINTR.cbl": ("Accounts", "Daily interest accrual on balances"),
    "CUSTADDR.cbl": ("Customer", "Validates and standardizes postal addresses"),
    "CUSTMAST.cbl": ("Customer", "Customer master file maintenance"),
    "CLMADJ.cbl": ("Claims", "Adjudicates claims against policy limits"),
    "CLMAPRV.cbl": ("Claims", "Routes claims above threshold for manual approval"),
}

CAPABILITIES = {  # name: (summary, [(program, keyword, semantic, llm, why)])
    "Calculate late fees": (
        "Charge a fee when an invoice is paid after its due date.",
        [("BILLLATE.cbl", .82, .91, .95, "Fee computed from days past due and tier."),
         ("BILLNOTE.cbl", .40, .55, .35, "Mentions overdue, but only prints letters."),
         ("ACCTINTR.cbl", .20, .38, .20, "Interest, not a fee.")]),
    "Apply payment to account": (
        "Match an incoming payment to the right open invoices.",
        [("PAYAPPLY.cbl", .75, .88, .92, "Allocates payment across open invoices."),
         ("CUSTMAST.cbl", .22, .30, .10, "Only reads balances.")]),
    "Validate customer address": (
        "Check that a customer address is complete and deliverable.",
        [("CUSTADDR.cbl", .70, .85, .90, "Standardizes and validates postal addresses."),
         ("CUSTMAST.cbl", .35, .50, .40, "Stores address but does not validate.")]),
    "Generate monthly statement": (
        "Produce a monthly statement for each customer.",
        [("BILLSTMT.cbl", .68, .80, .86, "Builds statement records each cycle."),
         ("BILLNOTE.cbl", .30, .45, .30, "Letters only, not statements.")]),
    "Approve claim": (
        "Decide whether a claim is approved or sent to manual review.",
        [("CLMAPRV.cbl", .60, .72, .78, "Routes high-value claims to manual approval."),
         ("CLMADJ.cbl", .52, .66, .70, "Adjudicates against policy limits.")]),
    "Close dormant account": (
        "Close accounts that have had no activity for a long time.",
        [("ACCTCLOS.cbl", .55, .62, .66, "Closes after 24 months of inactivity.")]),
    "Detect duplicate payments": (
        "Identify payments that look like accidental repeats.",
        [("PAYDUPCK.cbl", .50, .58, .55, "Flags same amount, payer and date."),
         ("PAYAPPLY.cbl", .25, .35, .20, "Applies payments, no duplicate logic.")]),
    "Calculate interest accrual": (
        "Accrue interest on balances daily.",
        [("ACCTINTR.cbl", .42, .48, .50, "Daily accrual on balances.")]),
    "Verify customer identity (KYC)": (
        "Confirm customer identity against regulatory requirements.",
        [("CUSTMAST.cbl", .12, .18, .10, "Master file only; no identity checks.")]),
}


# ------------------------------------------------------------------ SEARCH
def tokens(text):
    return {w for w in re.findall(r"[a-z]+", text.lower()) if len(w) > 3}


def raw_search(name, summary):
    """Dummy retrieval. Swap in your keyword / semantic / LLM pipelines here.
    Returns one row per candidate with per-method scores."""
    if name in CAPABILITIES:
        return [dict(program=p, domain=PROGRAMS[p][0], kw=kw, sem=sem, llm=llm, why=why)
                for p, kw, sem, llm, why in CAPABILITIES[name][1]]
    q = tokens(f"{name} {summary}")  # free-text fallback: crude heuristic
    rows = []
    for p, (d, s) in PROGRAMS.items():
        pt = tokens(p.replace(".cbl", "") + " " + s)
        kw = min(1.0, len(q & pt) / max(len(q), 1) * 2.5)
        sim = difflib.SequenceMatcher(None, f"{name} {summary}".lower(), s.lower()).ratio()
        sem = min(1.0, 0.6 * kw + 0.8 * sim)
        if sem > 0.15:
            rows.append(dict(program=p, domain=d, kw=kw, sem=sem, llm=(kw + sem) / 2, why=s))
    return rows


def method_scores(r, w):
    hybrid = w * r["sem"] + (1 - w) * r["kw"]
    return {"Keyword": r["kw"], "Semantic": r["sem"], "Hybrid": hybrid,
            "LLM verdict": 0.5 * hybrid + 0.5 * r["llm"]}


def level(score, cfg):
    if score >= cfg["t_high"]:
        return "High"
    if score >= cfg["t_med"]:
        return "Medium"
    if score >= cfg["t_low"]:
        return "Low"
    return "No match"


def score_rows(raw, cfg):
    out = []
    for r in raw:
        if cfg["domains"] and r["domain"] not in cfg["domains"]:
            continue
        sc = method_scores(r, cfg["w"])
        s = round(sc[cfg["mode"]], 2)
        out.append({**r, "scores": sc, "score": s, "level": level(s, cfg)})
    return sorted(out, key=lambda r: -r["score"])


def badge(lv):
    return f'<span class="badge" style="background:{COLORS[lv]}">{lv}</span>'


# ------------------------------------------------------------------- STATE
LEVELS = list(COLORS)
ICON = {"High": "🟢", "Medium": "🟡", "Low": "🟠", "No match": "⚪"}
ss = st.session_state
ss.setdefault("caps", {n: s for n, (s, _) in CAPABILITIES.items()})
ss.setdefault("confirmed", set())


def toggle_confirm(cap):
    ss.confirmed.symmetric_difference_update({cap})


def add_cap():
    name = ss.new_name.strip()
    if name:
        ss.caps[name] = ss.new_summary.strip()
        ss.new_name, ss.new_summary = "", ""


def delta(n):
    return "" if n == 0 else f" ({n:+d})"


# ------------------------------------------------------------------ HEADER
left_h, right_h = st.columns([6, 1])
left_h.title("🧭 Code Finder")
left_h.caption("How strict should the mapping be? Drag the slider and watch coverage change.")

with right_h.popover("⚙ Tune"):
    mode = st.radio("Search mode", METHODS, index=2)
    domains = st.multiselect("Category / domain", sorted({d for d, _ in PROGRAMS.values()}),
                             placeholder="All")
    w = st.slider("Semantic weight (hybrid)", 0.0, 1.0, 0.6, 0.05,
                  disabled=mode in ("Keyword", "Semantic"))
    st.markdown("**Base thresholds** (at neutral strictness)")
    b_high = st.slider("High ≥", 0.0, 1.0, 0.75, 0.01)
    b_med = st.slider("Medium ≥", 0.0, 1.0, 0.55, 0.01)
    b_low = st.slider("Low ≥", 0.0, 1.0, 0.35, 0.01)
    st.selectbox("LLM model", ["llama3.1:8b", "mistral", "claude-sonnet"],
                 disabled=mode != "LLM verdict")
    with st.expander("Advanced parameters"):
        st.selectbox("Embedding model",
                     ["nomic-embed-text", "bge-m3", "text-embedding-3-small"])
        st.slider("Temperature", 0.0, 1.0, 0.1, 0.05)
        st.slider("Top-k", 1, 20, 5)

tab_main, tab_ing = st.tabs(["Coverage", "Ingest"])

with tab_main:
    # Strictness shifts all three thresholds together: 0.5 = base, 0 = lenient, 1 = strict
    gauge_ph = st.empty()
    strict = st.slider("Strictness", 0.0, 1.0, 0.5, 0.01,
                       help="Slide right to demand stronger evidence for every confidence level")
    shift = (strict - 0.5) * 0.6
    clamp = lambda v: max(0.02, min(0.99, v))

    def make_cfg(dx):
        h, m, l = clamp(b_high + dx), clamp(b_med + dx), clamp(b_low + dx)
        return dict(mode=mode, domains=domains, w=w, t_high=h,
                    t_med=min(m, h), t_low=min(l, m, h))

    cfg, base_cfg = make_cfg(shift), make_cfg(0.0)

    # best match per capability
    best = {}
    for cap, summary in ss.caps.items():
        rows = score_rows(raw_search(cap, summary), cfg)
        best[cap] = rows[0] if rows else None
    def lv(cap, c):
        return level(best[cap]["score"], c) if best[cap] else "No match"
    levels = {cap: lv(cap, cfg) for cap in best}
    base_levels = {cap: lv(cap, base_cfg) for cap in best}
    n = len(best)
    count = {L: sum(1 for v in levels.values() if v == L) for L in LEVELS}
    base_count = {L: sum(1 for v in base_levels.values() if v == L) for L in LEVELS}

    # ---- the big bar (drawn into the placeholder above the slider)
    segs = "".join(
        f'<div class="seg" style="width:{100 * count[L] / n:.1f}%;background:{COLORS[L]}">'
        f'<span class="n">{count[L]}</span><span class="l">{L}</span></div>'
        for L in LEVELS if count[L])
    legend = "".join(
        f'<span>{ICON[L]} {L} <b>{count[L]}</b>{delta(count[L] - base_count[L])}</span>'
        for L in LEVELS)
    gauge_ph.markdown(f'<div class="gauge">{segs}</div><div class="legend">{legend}</div>',
                      unsafe_allow_html=True)
    st.caption(f"High ≥ {cfg['t_high']:.2f}  ·  Medium ≥ {cfg['t_med']:.2f}  ·  "
               f"Low ≥ {cfg['t_low']:.2f}   (changes vs. neutral strictness in brackets)")

    mapped = n - count["No match"]
    confident = count["High"] + count["Medium"]
    base_mapped = n - base_count["No match"]
    base_conf = base_count["High"] + base_count["Medium"]
    m1, m2, m3 = st.columns(3)
    m1.metric("Mapped (Low or better)", f"{mapped} / {n}", mapped - base_mapped)
    m2.metric("Confident (High + Medium)", f"{confident} / {n}", confident - base_conf)
    m3.metric("Gaps to review", count["No match"], -(count["No match"] - base_count["No match"]),
              delta_color="inverse")

    # ---- results, filtered by confidence chip
    st.divider()
    flt = st.segmented_control(
        "Show", ["All"] + LEVELS, default="All", key="flt", label_visibility="collapsed",
        format_func=lambda o: f"All · {n}" if o == "All" else f"{ICON[o]} {o} · {count[o]}")
    flt = flt or "All"
    order = sorted(best, key=lambda c: -(best[c]["score"] if best[c] else -1))
    shown = [c for c in order if flt == "All" or levels[c] == flt]
    if not shown:
        st.caption("Nothing in this lane at the current strictness.")
    for cap in shown:
        top = best[cap]
        with st.container(border=True):
            c1, c2, c3 = st.columns([6, 1, 1], vertical_alignment="center")
            if top and levels[cap] != "No match":
                detail = f"**{top['program']}** &nbsp; <span class='sub'>{top['why']}</span>"
            elif top:
                detail = f"<span class='sub'>closest: {top['program']}</span>"
            else:
                detail = "<span class='sub'>no candidates</span>"
            c1.markdown(f"{badge(levels[cap])} &nbsp; <span class='row-cap'>{cap}</span>"
                        f"<br>{detail}", unsafe_allow_html=True)
            c2.markdown(f"<div style='text-align:right;opacity:.6'>"
                        f"{top['score']:.2f}</div>" if top else "", unsafe_allow_html=True)
            c3.button("✔" if cap in ss.confirmed else "✅", key=f"ok_{cap}",
                      on_click=toggle_confirm, args=(cap,),
                      help="Confirm / unconfirm this mapping", width="stretch")

    st.divider()
    f1, f2 = st.columns([3, 2])
    with f1.expander("➕ Add a capability"):
        st.text_input("Capability", key="new_name")
        st.text_area("Business summary", key="new_summary", height=80)
        st.button("Add", on_click=add_cap)
    done = [c for c in best if c in ss.confirmed]
    if done:
        out = pd.DataFrame([(c, best[c]["program"] if best[c] else "", levels[c]) for c in done],
                           columns=["capability", "program", "confidence"])
        f2.download_button(f"⬇ Export {len(done)} confirmed (CSV)", out.to_csv(index=False),
                           "capability_mapping.csv", "text/csv")

# ------------------------------------------------------------------ INGEST
with tab_ing:
    st.caption("Offline pipeline: load → store → embed → index")
    n_prog = 4200
    if st.button("▶ Run ingestion"):
        with st.status("Ingesting COBOL programs…", expanded=True) as status:
            for label in [f"Loaded {n_prog:,} program names + summaries",
                          f"Stored {n_prog:,} rows in programs table",
                          f"Generated {n_prog:,} embeddings",
                          "Built keyword (BM25) + vector (HNSW) indexes"]:
                time.sleep(0.8)
                st.write("✅ " + label)
            status.update(label="Ingestion complete", state="complete")
    else:
        st.write("Press the button to simulate the offline run.")
