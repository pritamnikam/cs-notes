"""Capability -> COBOL code finder: confidence-lanes (kanban) demo with dummy data.

Run:  pip install -U streamlit pandas
      streamlit run app.py

Layout: threshold sliders above a 4-lane board (High / Medium / Low / No match); cards shift live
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
      .block-container {padding-top: 1.5rem; max-width: 1250px;}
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
LANES = list(COLORS)
LANE_ICON = {"High": "🟢", "Medium": "🟡", "Low": "🟠", "No match": "⚪"}
ss = st.session_state
ss.setdefault("caps", {n: s for n, (s, _) in CAPABILITIES.items()})
ss.setdefault("overrides", {})   # capability -> lane chosen by the user
ss.setdefault("confirmed", set())


def move(cap, lane):
    ss.overrides[cap] = lane


def reset(cap):
    ss.overrides.pop(cap, None)


def toggle_confirm(cap):
    ss.confirmed.symmetric_difference_update({cap})


def add_cap():
    name = ss.new_name.strip()
    if name:
        ss.caps[name] = ss.new_summary.strip()
        ss.new_name, ss.new_summary = "", ""


# ------------------------------------------------------------------ HEADER
left, right = st.columns([6, 1])
left.title("🧭 Code Finder")
left.caption("Capabilities sorted into confidence lanes. Tune the thresholds and watch them move.")

with right.popover("⚙ Tune"):
    mode = st.radio("Search mode", METHODS, index=2)
    domains = st.multiselect("Category / domain", sorted({d for d, _ in PROGRAMS.values()}),
                             placeholder="All")
    w = st.slider("Semantic weight (hybrid)", 0.0, 1.0, 0.6, 0.05,
                  disabled=mode in ("Keyword", "Semantic"))
    st.selectbox("LLM model", ["llama3.1:8b", "mistral", "claude-sonnet"],
                 disabled=mode != "LLM verdict")
    with st.expander("Advanced parameters"):
        st.selectbox("Embedding model",
                     ["nomic-embed-text", "bge-m3", "text-embedding-3-small"])
        st.slider("Temperature", 0.0, 1.0, 0.1, 0.05)
        st.slider("Top-k", 1, 20, 5)

tab_board, tab_ing = st.tabs(["Board", "Ingest"])

with tab_board:
    s1, s2, s3 = st.columns(3)
    t_high = s1.slider("🟢 High ≥", 0.0, 1.0, 0.75, 0.01)
    t_med = s2.slider("🟡 Medium ≥", 0.0, 1.0, 0.55, 0.01)
    t_low = s3.slider("🟠 Low ≥", 0.0, 1.0, 0.35, 0.01)
    cfg = dict(mode=mode, domains=domains, w=w, t_high=t_high,
               t_med=min(t_med, t_high), t_low=min(t_low, t_med, t_high))

    # one card per capability: its best-scoring program, placed in a lane
    cards = []
    for cap, summary in ss.caps.items():
        rows = score_rows(raw_search(cap, summary), cfg)
        top = rows[0] if rows else None
        auto = top["level"] if top else "No match"
        lane = ss.overrides.get(cap, auto)
        cards.append(dict(cap=cap, top=top, auto=auto, lane=lane,
                          score=top["score"] if top else 0.0))

    lanes = st.columns(4)
    for col, lane in zip(lanes, LANES):
        in_lane = sorted([c for c in cards if c["lane"] == lane], key=lambda c: -c["score"])
        with col:
            st.markdown(
                f'<div class="lane" style="border-color:{COLORS[lane]}">'
                f'{LANE_ICON[lane]} {lane} <span style="opacity:.5">· {len(in_lane)}</span></div>',
                unsafe_allow_html=True)
            for c in in_lane:
                cap, top = c["cap"], c["top"]
                with st.container(border=True):
                    st.markdown(f'<div class="cap">{cap}</div>', unsafe_allow_html=True)
                    if top and lane != "No match":
                        st.markdown(f"**{top['program']}**")
                        st.markdown(f'<div class="sub">{top["why"]}</div>',
                                    unsafe_allow_html=True)
                    elif top:
                        st.markdown(f'<div class="sub">closest: {top["program"]} '
                                    f'({top["score"]:.2f})</div>', unsafe_allow_html=True)
                    else:
                        st.markdown('<div class="sub">no candidates</div>',
                                    unsafe_allow_html=True)
                    tags = []
                    if cap in ss.overrides:
                        tags.append("📌 moved by you")
                    if cap in ss.confirmed:
                        tags.append("✔ confirmed")
                    if tags:
                        st.caption(" · ".join(tags))
                    b1, b2 = st.columns(2)
                    b1.button("✅", key=f"ok_{cap}", on_click=toggle_confirm, args=(cap,),
                              help="Confirm / unconfirm this mapping", width="stretch")
                    with b2.popover("↔", help="Move to another lane", width="stretch"):
                        for target in LANES:
                            st.button(f"{LANE_ICON[target]} {target}", key=f"mv_{cap}_{target}",
                                      on_click=move, args=(cap, target),
                                      disabled=target == lane, width="stretch")
                        if cap in ss.overrides:
                            st.button("↺ Back to automatic", key=f"rs_{cap}",
                                      on_click=reset, args=(cap,), width="stretch")

    st.divider()
    e1, e2 = st.columns([3, 2])
    with e1.expander("➕ Add a capability"):
        st.text_input("Capability", key="new_name")
        st.text_area("Business summary", key="new_summary", height=80)
        st.button("Add to board", on_click=add_cap)
    confirmed = [c for c in cards if c["cap"] in ss.confirmed]
    if confirmed:
        out = pd.DataFrame(
            [(c["cap"], c["top"]["program"] if c["top"] else "", c["lane"],
              "manual" if c["cap"] in ss.overrides else "automatic") for c in confirmed],
            columns=["capability", "program", "confidence", "placed"])
        e2.download_button(f"⬇ Export {len(confirmed)} confirmed mapping(s) (CSV)",
                           out.to_csv(index=False), "capability_mapping.csv", "text/csv")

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
