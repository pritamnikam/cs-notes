"""Capability -> COBOL code finder: wizard-flow demo with dummy data.

Run:  pip install -U streamlit pandas
      streamlit run app.py

Flow:  [1 Capability] > [2 Searching] > [3 Validate]   (+ an Ingest tab for the offline pipeline)
Replace PROGRAMS / CAPABILITIES and raw_search() with your real pipelines.
"""
import difflib
import re
import time

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Code Finder", page_icon="🧭", layout="centered")

COLORS = {"High": "#2e9e5b", "Medium": "#e0b100", "Low": "#e8802a", "No match": "#9aa0a6"}
METHODS = ["Keyword", "Semantic", "Hybrid", "LLM verdict"]

st.markdown(
    """
    <style>
      .block-container {padding-top: 1.5rem; max-width: 780px;}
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
first = next(iter(CAPABILITIES))
ss = st.session_state
ss.setdefault("step", 1)
ss.setdefault("preset", first)
ss.setdefault("cap_name", first)
ss.setdefault("cap_summary", CAPABILITIES[first][0])
ss.setdefault("raw", [])
ss.setdefault("animated", False)
ss.setdefault("decisions", {})


def on_preset():
    p = ss.preset
    if p != "Custom…":
        ss.cap_name, ss.cap_summary = p, CAPABILITIES[p][0]


def goto(step):
    ss.step = step


# ------------------------------------------------------------------ HEADER
left, right = st.columns([5, 1])
left.title("🧭 Code Finder")
left.caption("Which COBOL programs implement a business capability?")

with right.popover("⚙ Tune"):
    mode = st.radio("Search mode", METHODS, index=2)
    domains = st.multiselect("Category / domain", sorted({d for d, _ in PROGRAMS.values()}),
                             placeholder="All")
    w = st.slider("Semantic weight (hybrid)", 0.0, 1.0, 0.6, 0.05,
                  disabled=mode in ("Keyword", "Semantic"))
    st.markdown("**Confidence thresholds**")
    t_high = st.slider("High ≥", 0.0, 1.0, 0.75, 0.01)
    t_med = st.slider("Medium ≥", 0.0, 1.0, 0.55, 0.01)
    t_low = st.slider("Low ≥", 0.0, 1.0, 0.35, 0.01)
    with st.expander("Models & parameters"):
        st.selectbox("Embedding model", ["nomic-embed-text", "bge-m3", "text-embedding-3-small"])
        st.selectbox("LLM", ["llama3.1:8b", "mistral", "claude-sonnet"])
        st.slider("Temperature", 0.0, 1.0, 0.1, 0.05)
        st.slider("Top-k", 1, 20, 5)

cfg = dict(mode=mode, domains=domains, w=w, t_high=t_high,
           t_med=min(t_med, t_high), t_low=min(t_low, t_med, t_high))

tab_find, tab_ing = st.tabs(["Find code", "Ingest"])

# ------------------------------------------------------------------ WIZARD
with tab_find:
    labels = ["Capability", "Searching", "Validate"]
    parts = []
    for i, label in enumerate(labels, 1):
        cls = "active" if i == ss.step else ("done" if i < ss.step else "")
        mark = "✓ " if i < ss.step else f"{i} "
        parts.append(f'<span class="step {cls}">{mark}{label}</span>')
    st.markdown('<div class="steps">' + '<span class="arrow">›</span>'.join(parts) + "</div>",
                unsafe_allow_html=True)

    # ---- Step 1: capability
    if ss.step == 1:
        st.selectbox("Start from an example, or write your own",
                     ["Custom…"] + list(CAPABILITIES), key="preset", on_change=on_preset)
        st.text_input("Capability", key="cap_name", placeholder="e.g. Calculate late fees")
        st.text_area("Business summary", key="cap_summary", height=100,
                     placeholder="Describe what the business does in plain words")
        if st.button("Run search 🔎", type="primary", disabled=not ss.cap_name.strip()):
            ss.raw = raw_search(ss.cap_name.strip(), ss.cap_summary.strip())
            ss.animated, ss.decisions = False, {}
            goto(2)
            st.rerun()

    # ---- Step 2: live pipeline
    elif ss.step == 2:
        st.subheader(ss.cap_name)
        total = len(PROGRAMS)
        by_method = {m: 0 for m in METHODS}
        for r in ss.raw:
            for m, v in method_scores(r, cfg["w"]).items():
                by_method[m] += v >= cfg["t_low"]
        stages = [
            ("Keyword search", by_method["Keyword"]),
            ("Semantic search", by_method["Semantic"]),
            ("Hybrid fusion", by_method["Hybrid"]),
            ("LLM rerank", by_method["LLM verdict"]),
        ]
        animate = not ss.animated
        bar = st.progress(0.0) if animate else None
        for i, (label, n) in enumerate(stages, 1):
            ph = st.empty()
            if animate:
                ph.markdown(f"⏳ {label}…")
                time.sleep(0.7)
                bar.progress(i / len(stages))
            ph.markdown(f"✅ **{label}** — {n} candidate(s) from {total} programs")
        ss.animated = True
        if bar:
            bar.empty()
        st.write("")
        st.button("See results →", type="primary", on_click=goto, args=(3,))

    # ---- Step 3: validate (cards only)
    else:
        rows = score_rows(ss.raw, cfg)
        hits = [r for r in rows if r["level"] != "No match"]
        st.subheader(ss.cap_name)
        if ss.cap_summary:
            st.caption(ss.cap_summary)

        if not hits:
            st.markdown(f'<div class="card">{badge("No match")}<br><br>'
                        "No program maps to this capability at the current thresholds.</div>",
                        unsafe_allow_html=True)
        for r in hits:
            st.markdown(
                f'<div class="card">{badge(r["level"])}'
                f'<div class="prog">{r["program"]}</div>'
                f'<div style="opacity:.75">{r["why"]}</div></div>', unsafe_allow_html=True)
            a, b, c = st.columns([1, 1, 3])
            if a.button("✅ Accept", key=f"acc_{r['program']}", width="stretch"):
                ss.decisions[r["program"]] = (r["level"], "Accepted")
            if b.button("✖ Reject", key=f"rej_{r['program']}", width="stretch"):
                ss.decisions[r["program"]] = (r["level"], "Rejected")
            if r["program"] in ss.decisions:
                c.caption(f"**{ss.decisions[r['program']][1]}**")

        hidden = len(rows) - len(hits)
        if hidden:
            st.caption(f"⚪ {hidden} lower-scoring candidate(s) hidden")

        st.divider()
        c1, c2, c3 = st.columns([1, 1, 2])
        c1.button("← Back", on_click=goto, args=(1,), width="stretch")
        c2.button("New search", on_click=lambda: (ss.decisions.clear(), goto(1)),
                  width="stretch")
        if ss.decisions:
            out = pd.DataFrame(
                [(ss.cap_name, p, *v) for p, v in ss.decisions.items()],
                columns=["capability", "program", "confidence", "decision"])
            c3.download_button("⬇ Export mapping (CSV)", out.to_csv(index=False),
                               "capability_mapping.csv", "text/csv", width="stretch")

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
