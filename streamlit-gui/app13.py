"""Capability -> COBOL code finder: method vote strip demo with dummy data.

Run:  pip install -U streamlit pandas
      streamlit run app.py

Layout: sidebar tuning + result cards. Each card carries four dots (Keyword, Semantic, Hybrid,
LLM), filled when that method found the program. Confidence = consensus (how many dots).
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
      .votes {display:flex; gap:.7rem; justify-content:flex-end; padding-top:.2rem;}
      .vote {display:flex; flex-direction:column; align-items:center; gap:3px; cursor:help;}
      .dot {width:18px; height:18px; border-radius:50%; border:2px solid;}
      .vl {font-size:.62rem; opacity:.6; letter-spacing:.5px;}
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
SHORT = {"Keyword": "KW", "Semantic": "SEM", "Hybrid": "HYB", "LLM verdict": "LLM"}
ss = st.session_state
first = next(iter(CAPABILITIES))
ss.setdefault("preset", first)
ss.setdefault("cap_name", first)
ss.setdefault("cap_summary", CAPABILITIES[first][0])
ss.setdefault("raw", None)           # None = not searched yet
ss.setdefault("searched_name", "")
ss.setdefault("decisions", {})


def on_preset():
    p = ss.preset
    if p != "Custom…":
        ss.cap_name, ss.cap_summary = p, CAPABILITIES[p][0]


def do_search():
    ss.raw = raw_search(ss.cap_name.strip(), ss.cap_summary.strip())
    ss.searched_name = ss.cap_name.strip()
    ss.decisions = {}


def level_from_votes(n, cfg):
    if n >= cfg["v_high"]:
        return "High"
    if n >= cfg["v_med"]:
        return "Medium"
    if n >= cfg["v_low"]:
        return "Low"
    return "No match"


def vote_rows(raw, cfg):
    """Every method votes yes when its score reaches `vote_at`; confidence follows the vote count."""
    out = []
    for r in raw:
        if cfg["domains"] and r["domain"] not in cfg["domains"]:
            continue
        sc = method_scores(r, cfg["w"])
        votes = {m: sc[m] >= cfg["vote_at"] for m in METHODS}
        n = sum(votes.values())
        out.append({**r, "scores": sc, "votes": votes, "n": n,
                    "level": level_from_votes(n, cfg), "mean": sum(sc.values()) / len(sc)})
    return sorted(out, key=lambda r: (-r["n"], -r["mean"]))


def vote_strip(r):
    cells = []
    for m in METHODS:
        on = r["votes"][m]
        color = COLORS[r["level"]] if on else "#9aa0a6"
        fill = color if on else "transparent"
        cells.append(
            f'<div class="vote" title="{m}: {r["scores"][m]:.2f} '
            f'({"found" if on else "not found"})">'
            f'<span class="dot" style="background:{fill};border-color:{color}"></span>'
            f'<span class="vl">{SHORT[m]}</span></div>')
    return '<div class="votes">' + "".join(cells) + "</div>"


# ----------------------------------------------------------------- SIDEBAR
with st.sidebar:
    st.header("Search settings")
    domains = st.multiselect("Category", sorted({d for d, _ in PROGRAMS.values()}),
                             placeholder="All categories")
    vote_at = st.slider("A method “found” it at score ≥", 0.0, 1.0, 0.55, 0.01,
                        help="Each of the four methods votes yes when its score reaches this level")
    st.markdown("**Votes needed (out of 4)**")
    v_high = st.slider("High", 1, 4, 4)
    v_med = st.slider("Medium", 1, 4, 3)
    v_low = st.slider("Low", 1, 4, 1)
    w = st.slider("Semantic weight (hybrid)", 0.0, 1.0, 0.6, 0.05)
    st.selectbox("LLM model", ["llama3.1:8b", "mistral", "claude-sonnet"])
    with st.expander("Advanced parameters"):
        st.selectbox("Embedding model",
                     ["nomic-embed-text", "bge-m3", "text-embedding-3-small"])
        st.slider("Temperature", 0.0, 1.0, 0.1, 0.05)
        st.slider("Top-k", 1, 20, 5)

cfg = dict(domains=domains, w=w, vote_at=vote_at, v_high=v_high,
           v_med=min(v_med, v_high), v_low=min(v_low, v_med, v_high))

# -------------------------------------------------------------------- MAIN
st.title("🧭 Code Finder")
st.caption("Four search methods vote on every program. More agreement, more confidence.")
tab_find, tab_ing = st.tabs(["Find code", "Ingest"])

with tab_find:
    st.selectbox("Start from an example, or write your own",
                 ["Custom…"] + list(CAPABILITIES), key="preset", on_change=on_preset)
    st.text_input("Capability", key="cap_name", placeholder="e.g. Calculate late fees")
    st.text_area("Business summary", key="cap_summary", height=90,
                 placeholder="Describe what the business does in plain words")
    st.button("🔎 Search", type="primary", disabled=not ss.cap_name.strip(), on_click=do_search)

    if ss.raw is not None:
        rows = vote_rows(ss.raw, cfg)      # re-scored live as the sidebar changes
        hits = [r for r in rows if r["level"] != "No match"]
        st.divider()
        st.subheader(ss.searched_name)
        st.caption(f"● found   ○ not found   ·   {cfg['v_high']} votes = High, "
                   f"{cfg['v_med']} = Medium, {cfg['v_low']}+ = Low. Hover a dot for its score.")

        if not hits:
            st.markdown(f"{badge('No match')} &nbsp; No program gets enough votes for this "
                        "capability at the current settings.", unsafe_allow_html=True)
        for r in hits:
            with st.container(border=True):
                left, right = st.columns([3, 2], vertical_alignment="center")
                left.markdown(
                    f'{badge(r["level"])} &nbsp; <span style="font-size:1.2rem;font-weight:700">'
                    f'{r["program"]}</span><br><span class="sub">{r["why"]}</span><br>'
                    f'<span class="sub">{r["n"]} of 4 methods agree</span>',
                    unsafe_allow_html=True)
                right.markdown(vote_strip(r), unsafe_allow_html=True)
                a, b, c = st.columns([1, 1, 3])
                if a.button("✅ Accept", key=f"acc_{r['program']}", width="stretch"):
                    ss.decisions[r["program"]] = (r["level"], "Accepted")
                if b.button("✖ Reject", key=f"rej_{r['program']}", width="stretch"):
                    ss.decisions[r["program"]] = (r["level"], "Rejected")
                if r["program"] in ss.decisions:
                    c.markdown(f"**{ss.decisions[r['program']][1]}**")

        hidden = len(rows) - len(hits)
        if hidden:
            st.caption(f"⚪ {hidden} candidate(s) with too few votes, hidden")

        if ss.decisions:
            st.divider()
            out = pd.DataFrame([(ss.searched_name, p, *v) for p, v in ss.decisions.items()],
                               columns=["capability", "program", "confidence", "decision"])
            st.download_button("⬇ Export validated mapping (CSV)", out.to_csv(index=False),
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
