"""Capability -> COBOL code finder: method showdown demo with dummy data.

Run:  pip install -U streamlit pandas
      streamlit run app.py

Layout: one capability, four narrow columns (Keyword | Semantic | Hybrid | LLM), each showing that
method's top hit, plus a verdict. The first three examples are built to make methods disagree.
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
      .block-container {padding-top: 1.5rem; max-width: 1050px;}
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
      .mcol {border:1px solid rgba(128,128,128,.3); border-radius:14px; padding:.9rem .8rem;
             min-height:210px;}
      .mh {font-weight:700; font-size:1.05rem;}
      .mprog {font-size:1.05rem; font-weight:800; letter-spacing:.3px; margin:.7rem 0 .3rem;
              word-break:break-all;}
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
    "Charge penalty for overdue invoices": (
        "Add a penalty when a customer pays an invoice after the due date.",
        [("BILLNOTE.cbl", .62, .55, .30, "Prints overdue letters; no penalty is calculated here."),
         ("BILLLATE.cbl", .30, .90, .94, "Computes the late fee from days past due and tier.")]),
    "Recognize accidental repeat settlements": (
        "Spot a customer paying the same amount twice by mistake.",
        [("PAYAPPLY.cbl", .60, .50, .25, "Applies payments; it never compares them with earlier ones."),
         ("PAYDUPCK.cbl", .15, .85, .90, "Flags payments with the same amount, payer and date.")]),
    "Retire stale customer accounts": (
        "Shut down customer accounts that have been idle for a long time.",
        [("CUSTMAST.cbl", .55, .72, .30, "Maintains the master file; has no inactivity rules."),
         ("ACCTCLOS.cbl", .70, .60, .90, "Closes accounts after 24 months of inactivity.")]),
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
FLAVOR = {"Keyword": "matches the words", "Semantic": "matches the meaning",
          "Hybrid": "blends both", "LLM verdict": "reads it and decides"}
GOOD, BAD = "#2e9e5b", "#e8802a"
ss = st.session_state
first = next(iter(CAPABILITIES))
ss.setdefault("preset", first)
ss.setdefault("cap_name", first)
ss.setdefault("cap_summary", CAPABILITIES[first][0])
ss.setdefault("query", (first, CAPABILITIES[first][0]))   # start with a showdown on screen
ss.setdefault("decisions", {})   # (capability, program) -> (level, decision)


def on_preset():
    p = ss.preset
    if p != "Custom…":
        ss.cap_name, ss.cap_summary = p, CAPABILITIES[p][0]
        ss.query = (p, CAPABILITIES[p][0])


def run():
    ss.query = (ss.cap_name.strip(), ss.cap_summary.strip())


def decide(cap, program, lv, decision):
    ss.decisions[(cap, program)] = (lv, decision)


def showdown(raw, cfg):
    """Score every candidate with all four methods; return per-method rankings and the winner."""
    rows = [{**r, "scores": method_scores(r, cfg["w"])} for r in raw
            if not cfg["domains"] or r["domain"] in cfg["domains"]]
    ranking = {m: sorted(rows, key=lambda r: -r["scores"][m]) for m in METHODS}
    winner = None
    if ranking["LLM verdict"]:
        top = ranking["LLM verdict"][0]
        if level(top["scores"]["LLM verdict"], cfg) != "No match":
            winner = top
    return ranking, winner


# ------------------------------------------------------------------ HEADER
left_h, right_h = st.columns([6, 1])
left_h.title("🧭 Code Finder")
left_h.caption("Same capability, four search methods, side by side.")

with right_h.popover("⚙ Tune"):
    domains = st.multiselect("Category / domain", sorted({d for d, _ in PROGRAMS.values()}),
                             placeholder="All")
    w = st.slider("Semantic weight (hybrid)", 0.0, 1.0, 0.6, 0.05)
    st.markdown("**Confidence thresholds**")
    t_high = st.slider("High ≥", 0.0, 1.0, 0.75, 0.01)
    t_med = st.slider("Medium ≥", 0.0, 1.0, 0.55, 0.01)
    t_low = st.slider("Low ≥", 0.0, 1.0, 0.35, 0.01)
    st.selectbox("LLM model", ["llama3.1:8b", "mistral", "claude-sonnet"])
    with st.expander("Advanced parameters"):
        st.selectbox("Embedding model",
                     ["nomic-embed-text", "bge-m3", "text-embedding-3-small"])
        st.slider("Temperature", 0.0, 1.0, 0.1, 0.05)
        st.slider("Top-k", 1, 20, 5)

cfg = dict(domains=domains, w=w, t_high=t_high,
           t_med=min(t_med, t_high), t_low=min(t_low, t_med, t_high), mode="LLM verdict")

tab_show, tab_ing = st.tabs(["Showdown", "Ingest"])

with tab_show:
    c1, c2 = st.columns([2, 3])
    c1.selectbox("Pick an example, or write your own", ["Custom…"] + list(CAPABILITIES),
                 key="preset", on_change=on_preset)
    c1.text_input("Capability", key="cap_name")
    c2.text_area("Business summary", key="cap_summary", height=118)
    st.button("⚔ Run showdown", type="primary", on_click=run, disabled=not ss.cap_name.strip())

    if ss.query:
        name, summary = ss.query
        ranking, winner = showdown(raw_search(name, summary), cfg)
        st.divider()
        st.subheader(name)

        if not ranking["Keyword"]:
            st.info("No candidates found. Try a different category or wording.")
        else:
            cols = st.columns(4, gap="small")
            for col, m in zip(cols, METHODS):
                top = ranking[m][0]
                sc = top["scores"][m]
                lv = level(sc, cfg)
                if winner is None:
                    color, flag = "#9aa0a6", "— nothing convincing"
                    extra = ""
                elif top["program"] == winner["program"]:
                    color, flag = GOOD, "✓ found the answer"
                    extra = ""
                else:
                    rank = 1 + [r["program"] for r in ranking[m]].index(winner["program"])
                    color, flag = BAD, "✕ picked something else"
                    extra = (f'<div class="sub">answer ranked #{rank} '
                             f'({winner["scores"][m]:.2f})</div>')
                col.markdown(
                    f'<div class="mcol" style="border-top:5px solid {color}">'
                    f'<div class="mh">{m}</div><div class="sub">{FLAVOR[m]}</div>'
                    f'<div class="mprog">{top["program"]}</div>'
                    f'{badge(lv)} <span class="sub">&nbsp;{sc:.2f}</span>'
                    f'<div style="color:{color};font-weight:600;margin-top:.7rem">{flag}</div>'
                    f'{extra}</div>', unsafe_allow_html=True)

            st.write("")
            if winner is None:
                st.markdown(f"{badge('No match')} &nbsp; No program maps to this capability "
                            "at the current thresholds.", unsafe_allow_html=True)
            else:
                agree = [m for m in METHODS if ranking[m][0]["program"] == winner["program"]]
                miss = [m for m in METHODS if m not in agree]
                if not miss:
                    st.success(f"All four methods agree on **{winner['program']}**.")
                else:
                    detail = " ".join(
                        f"{m} preferred **{ranking[m][0]['program']}**." for m in miss)
                    st.info(f"{', '.join(agree)} found **{winner['program']}**. {detail} "
                            f"Relying on {' or '.join(miss)} alone would have mapped this "
                            "capability to the wrong program.")

                final = winner["scores"]["LLM verdict"]
                lv = level(final, cfg)
                with st.container(border=True):
                    v1, v2, v3 = st.columns([5, 1, 1], vertical_alignment="center")
                    v1.markdown(f"**Verdict** &nbsp; {badge(lv)} &nbsp; **{winner['program']}**"
                                f"<br><span class='sub'>{winner['why']}</span>",
                                unsafe_allow_html=True)
                    v2.button("✅", key="acc", on_click=decide, help="Accept", width="stretch",
                              args=(name, winner["program"], lv, "Accepted"))
                    v3.button("✖", key="rej", on_click=decide, help="Reject", width="stretch",
                              args=(name, winner["program"], lv, "Rejected"))
                    d = ss.decisions.get((name, winner["program"]))
                    if d:
                        st.caption(f"**{d[1]}**")

        if ss.decisions:
            out = pd.DataFrame([(c, p, *v) for (c, p), v in ss.decisions.items()],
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
