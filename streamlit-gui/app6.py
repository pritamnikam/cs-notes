"""Capability -> COBOL code finder: capability-to-code map demo with dummy data.

Run:  pip install -U streamlit pandas
      streamlit run app.py

Layout: capability list (left) | summary + matched programs + graph (right) | method comparison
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
      .block-container {padding-top: 1.5rem; max-width: 1200px;}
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
ICON = {"High": "🟢", "Medium": "🟡", "Low": "🟠", "No match": "⚪"}
first = next(iter(CAPABILITIES))
ss = st.session_state
ss.setdefault("caps", {n: s for n, (s, _) in CAPABILITIES.items()})
ss.setdefault("sel", first)
ss.setdefault("decisions", {})   # (capability, program) -> (level, decision)


def select(cap):
    ss.sel = cap


def decide(cap, program, lv, decision):
    ss.decisions[(cap, program)] = (lv, decision)


def add_cap():
    name = ss.new_name.strip()
    if name:
        ss.caps[name] = ss.new_summary.strip()
        ss.sel = name
        ss.new_name, ss.new_summary = "", ""


def dot_graph(cap, hits):
    esc = lambda s: s.replace('"', "'")
    lines = ["digraph G {", "rankdir=LR; bgcolor=transparent; nodesep=0.35;",
             'node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=12];',
             'edge [fontname="Helvetica", fontsize=10];',
             f'"cap" [label="{esc(cap)}", fillcolor="#3b6cf6", fontcolor=white];']
    for i, r in enumerate(hits):
        lines.append(f'"p{i}" [label="{r["program"]}", fillcolor="{COLORS[r["level"]]}", '
                     'fontcolor=white];')
        lines.append(f'"cap" -> "p{i}" [penwidth={1 + r["score"] * 8:.1f}, '
                     f'color="{COLORS[r["level"]]}", label="{r["score"]:.2f}"];')
    lines.append("}")
    return "\n".join(lines)


# ------------------------------------------------------------------ HEADER
left_h, right_h = st.columns([6, 1])
left_h.title("🧭 Code Finder")
left_h.caption("Pick a business capability to see the COBOL programs behind it.")

with right_h.popover("⚙ Tune"):
    mode = st.radio("Search mode", METHODS, index=2)
    domains = st.multiselect("Category / domain", sorted({d for d, _ in PROGRAMS.values()}),
                             placeholder="All")
    w = st.slider("Semantic weight (hybrid)", 0.0, 1.0, 0.6, 0.05,
                  disabled=mode in ("Keyword", "Semantic"))
    st.markdown("**Confidence thresholds**")
    t_high = st.slider("High ≥", 0.0, 1.0, 0.75, 0.01)
    t_med = st.slider("Medium ≥", 0.0, 1.0, 0.55, 0.01)
    t_low = st.slider("Low ≥", 0.0, 1.0, 0.35, 0.01)
    st.selectbox("LLM model", ["llama3.1:8b", "mistral", "claude-sonnet"],
                 disabled=mode != "LLM verdict")
    with st.expander("Advanced parameters"):
        st.selectbox("Embedding model",
                     ["nomic-embed-text", "bge-m3", "text-embedding-3-small"])
        st.slider("Temperature", 0.0, 1.0, 0.1, 0.05)
        st.slider("Top-k", 1, 20, 5)

cfg = dict(mode=mode, domains=domains, w=w, t_high=t_high,
           t_med=min(t_med, t_high), t_low=min(t_low, t_med, t_high))

results = {c: score_rows(raw_search(c, s), cfg) for c, s in ss.caps.items()}
best_level = {c: (r[0]["level"] if r else "No match") for c, r in results.items()}

tab_map, tab_ing = st.tabs(["Capability map", "Ingest"])

with tab_map:
    nav, main = st.columns([2, 5], gap="large")

    # ---- left: capability list with confidence badges
    with nav:
        st.markdown("**Business capabilities**")
        for cap in ss.caps:
            lv = best_level[cap]
            st.button(f"{ICON[lv]}  {cap}  ·  {lv}", key=f"sel_{cap}", on_click=select,
                      args=(cap,), type="primary" if cap == ss.sel else "secondary",
                      width="stretch")
        with st.expander("➕ Add a capability"):
            st.text_input("Capability", key="new_name")
            st.text_area("Business summary", key="new_summary", height=80)
            st.button("Add", on_click=add_cap)

    # ---- right: split view for the selected capability
    with main:
        cap = ss.sel if ss.sel in ss.caps else first
        rows = results[cap]
        hits = [r for r in rows if r["level"] != "No match"]
        st.markdown(f"### {cap} &nbsp; {badge(best_level[cap])}", unsafe_allow_html=True)

        c_sum, c_prog = st.columns([2, 3], gap="large")
        with c_sum:
            st.markdown("**Business summary**")
            st.write(ss.caps[cap] or "_No summary provided._")
            st.caption(f"{len(hits)} matching program(s)")
        with c_prog:
            st.markdown("**Matched COBOL programs**")
            if not hits:
                st.markdown(f"{badge('No match')} &nbsp; Nothing maps to this capability "
                            "at the current thresholds.", unsafe_allow_html=True)
            for r in hits:
                with st.container(border=True):
                    t, s = st.columns([4, 1])
                    t.markdown(f'{badge(r["level"])} &nbsp; **{r["program"]}**<br>'
                               f'<span class="sub">{r["why"]}</span>', unsafe_allow_html=True)
                    s.markdown(f"<div style='text-align:right;opacity:.6'>{r['score']:.2f}</div>",
                               unsafe_allow_html=True)
                    a, b, c = st.columns([1, 1, 2])
                    a.button("✅", key=f"acc_{cap}_{r['program']}", on_click=decide,
                             args=(cap, r["program"], r["level"], "Accepted"),
                             help="Accept", width="stretch")
                    b.button("✖", key=f"rej_{cap}_{r['program']}", on_click=decide,
                             args=(cap, r["program"], r["level"], "Rejected"),
                             help="Reject", width="stretch")
                    d = ss.decisions.get((cap, r["program"]))
                    if d:
                        c.markdown(f"**{d[1]}**")

        # ---- graph: capability -> programs, edge thickness = score
        if hits:
            st.graphviz_chart(dot_graph(cap, hits), width="stretch")

        # ---- bottom toggle: which method found each program
        if st.toggle("Compare search methods", help="Keyword vs semantic vs hybrid"):
            if hits:
                def cell(v):
                    return ("● " if v >= cfg["t_low"] else "○ ") + f"{v:.2f}"
                table = pd.DataFrame([{
                    "Program": r["program"],
                    "Keyword": cell(r["scores"]["Keyword"]),
                    "Semantic": cell(r["scores"]["Semantic"]),
                    "Hybrid": cell(r["scores"]["Hybrid"]),
                } for r in hits])
                st.dataframe(table, hide_index=True, width="stretch")
                st.caption("● found (at or above the Low threshold)   ○ missed")
            else:
                st.caption("Nothing to compare for this capability.")

        if ss.decisions:
            st.divider()
            out = pd.DataFrame([(c, p, *v) for (c, p), v in ss.decisions.items()],
                               columns=["capability", "program", "confidence", "decision"])
            st.download_button("⬇ Export validated mapping (CSV)", out.to_csv(index=False),
                               "capability_mapping.csv", "text/csv")

# ------------------------------------------------------------------ INGEST
with tab_ing:
    st.caption("Offline pipeline: load → store → embed → index")
    n = 4200
    if st.button("▶ Run ingestion"):
        with st.status("Ingesting COBOL programs…", expanded=True) as status:
            for label in [f"Loaded {n:,} program names + summaries",
                          f"Stored {n:,} rows in programs table",
                          f"Generated {n:,} embeddings",
                          "Built keyword (BM25) + vector (HNSW) indexes"]:
                time.sleep(0.8)
                st.write("✅ " + label)
            status.update(label="Ingestion complete", state="complete")
    else:
        st.write("Press the button to simulate the offline run.")
