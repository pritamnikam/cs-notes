"""Capability -> COBOL code finder: search-funnel demo with dummy data.

Run:  pip install -U streamlit pandas
      streamlit run app.py

Layout: capability input, then a funnel All programs > Keyword > Semantic > Hybrid > LLM verdict;
click a stage to see what it kept. The corpus is simulated (4,200 programs).
Replace PROGRAMS / CAPABILITIES and raw_search() with your real pipelines.
"""
import difflib
import math
import random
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
      .block-container {padding-top: 1.5rem; max-width: 1000px;}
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
      .fb {display:flex; align-items:center; justify-content:center; color:white;
           font-weight:700; font-size:1.15rem; width:100%; border-radius:10px;}
      .flabel {text-align:center; font-size:.85rem; opacity:.75;}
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


# ------------------------------------------------------------------ CORPUS
TOTAL = 4200
DOMAINS = sorted({d for d, _ in PROGRAMS.values()})
PREFIX = {"Billing": "BILL", "Accounts": "ACCT", "Payments": "PAY",
          "Claims": "CLM", "Customer": "CUST"}
STAGES = ["All programs", "Keyword", "Semantic", "Hybrid", "LLM verdict"]
STAGE_COLORS = ["#9db2f8", "#7f98f6", "#617ff4", "#3b6cf6", "#2e9e5b"]
STAGE_SCORE = [None, lambda r: r["kw"], lambda r: r["sem"],
               lambda r: r["scores"]["Hybrid"], lambda r: r["final"]]


def build_corpus(name, summary, cfg):
    """Simulated index of TOTAL programs. The 11 named programs carry the curated scores;
    the rest are generated filler with low scores. Replace with your real index lookups."""
    raw = {r["program"]: r for r in raw_search(name, summary)}
    rows = []
    for p, (d, s) in PROGRAMS.items():
        r = raw.get(p, dict(program=p, domain=d, kw=.05, sem=.1, llm=.05, why=s))
        rows.append({**r, "real": True})
    rng = random.Random(name)
    for i in range(TOTAL - len(PROGRAMS)):
        d = DOMAINS[rng.randrange(len(DOMAINS))]
        kw = rng.random() ** 3 * 0.3          # filler stays below the default Low threshold
        sem = min(0.28, 0.5 * kw + rng.random() ** 3 * 0.2)
        llm = (kw + sem) / 2 * rng.uniform(0.5, 1.0)
        rows.append(dict(program=f"{PREFIX[d]}{i + 100:04d}.cbl", domain=d, kw=kw, sem=sem,
                         llm=llm, why=f"{d} routine", real=False))
    if cfg["domains"]:
        rows = [r for r in rows if r["domain"] in cfg["domains"]]
    for r in rows:
        sc = method_scores(r, cfg["w"])
        r["scores"], r["final"] = sc, sc["LLM verdict"]
    return rows


def run_funnel(rows, cfg):
    s0 = rows
    s1 = sorted(s0, key=lambda r: -r["kw"])[: cfg["k_kw"]]
    s2 = sorted(s1, key=lambda r: -r["sem"])[: cfg["k_sem"]]
    s3 = sorted(s2, key=lambda r: -r["scores"]["Hybrid"])[: cfg["k_hyb"]]
    s4 = sorted([r for r in s3 if level(r["final"], cfg) != "No match"],
                key=lambda r: -r["final"])
    return [s0, s1, s2, s3, s4]


def cell_html(i, count, total, visible=True):
    h = 34 + 120 * math.log10(count + 1) / math.log10(total + 1) if visible else 34
    clip = "" if i == 4 else "clip-path:polygon(0 0,86% 0,100% 50%,86% 100%,0 100%);"
    style = f"height:{h:.0f}px;background:{STAGE_COLORS[i]};{clip}"
    if not visible:
        style += "opacity:.15;"
    txt = f"{count:,}" if visible else ""
    return (f'<div style="height:170px;display:flex;align-items:center">'
            f'<div class="fb" style="{style}">{txt}</div></div>')


def anim_html(counts, upto):
    cells = "".join(
        f'<div style="flex:1">{cell_html(i, counts[i], counts[0], i <= upto)}'
        f'<div class="flabel">{STAGES[i]}</div></div>' for i in range(5))
    return f'<div style="display:flex;gap:2px">{cells}</div>'


# ------------------------------------------------------------------- STATE
ss = st.session_state
first = next(iter(CAPABILITIES))
ss.setdefault("preset", first)
ss.setdefault("cap_name", first)
ss.setdefault("cap_summary", CAPABILITIES[first][0])
ss.setdefault("query", None)       # (name, summary) once Run search was pressed
ss.setdefault("animate", False)
ss.setdefault("stage", 4)
ss.setdefault("decisions", {})


def on_preset():
    p = ss.preset
    if p != "Custom…":
        ss.cap_name, ss.cap_summary = p, CAPABILITIES[p][0]


def run():
    ss.query = (ss.cap_name.strip(), ss.cap_summary.strip())
    ss.animate, ss.stage, ss.decisions = True, 4, {}


def pick(i):
    ss.stage = i


# ------------------------------------------------------------------ HEADER
left_h, right_h = st.columns([6, 1])
left_h.title("🧭 Code Finder")
left_h.caption("Watch thousands of COBOL programs narrow down to the few behind a capability.")

with right_h.popover("⚙ Tune"):
    st.markdown("**Funnel width** (programs kept per stage)")
    k_kw = st.slider("Keyword keeps top", 50, 1000, 400, 50)
    k_sem = st.slider("Semantic keeps top", 10, 200, 60, 10)
    k_hyb = st.slider("Hybrid keeps top", 5, 50, 15, 5)
    w = st.slider("Semantic weight (hybrid)", 0.0, 1.0, 0.6, 0.05)
    domains = st.multiselect("Category / domain", DOMAINS, placeholder="All")
    st.markdown("**Confidence thresholds**")
    t_high = st.slider("High ≥", 0.0, 1.0, 0.75, 0.01)
    t_med = st.slider("Medium ≥", 0.0, 1.0, 0.55, 0.01)
    t_low = st.slider("Low ≥", 0.0, 1.0, 0.35, 0.01)
    st.selectbox("LLM model", ["llama3.1:8b", "mistral", "claude-sonnet"])
    with st.expander("Advanced parameters"):
        st.selectbox("Embedding model",
                     ["nomic-embed-text", "bge-m3", "text-embedding-3-small"])
        st.slider("Temperature", 0.0, 1.0, 0.1, 0.05)

cfg = dict(w=w, domains=domains, k_kw=k_kw, k_sem=k_sem, k_hyb=k_hyb, t_high=t_high,
           t_med=min(t_med, t_high), t_low=min(t_low, t_med, t_high), mode="LLM verdict")

tab_find, tab_ing = st.tabs(["Find code", "Ingest"])

with tab_find:
    c1, c2 = st.columns([2, 3])
    c1.selectbox("Start from an example", ["Custom…"] + list(CAPABILITIES), key="preset",
                 on_change=on_preset)
    c1.text_input("Capability", key="cap_name")
    c2.text_area("Business summary", key="cap_summary", height=118)
    st.button("🔎 Run search", type="primary", on_click=run, disabled=not ss.cap_name.strip())

    if ss.query:
        name, summary = ss.query
        stages = run_funnel(build_corpus(name, summary, cfg), cfg)
        counts = [len(s) for s in stages]

        if ss.animate:  # one-time reveal, then switch to the clickable funnel
            ph = st.empty()
            for i in range(5):
                ph.markdown(anim_html(counts, i), unsafe_allow_html=True)
                time.sleep(0.8)
            ss.animate = False
            st.rerun()

        st.divider()
        cols = st.columns(5, gap="small")
        for i, col in enumerate(cols):
            with col:
                st.markdown(cell_html(i, counts[i], counts[0]), unsafe_allow_html=True)
                st.button(f"{STAGES[i]} · {counts[i]:,}", key=f"stage_{i}", on_click=pick,
                          args=(i,), type="primary" if ss.stage == i else "secondary",
                          width="stretch")

        i = ss.stage
        kept = stages[i]
        st.markdown(f"#### {STAGES[i]}: {counts[i]:,} kept")

        if i == 0:
            split = {d: sum(1 for r in kept if r["domain"] == d) for d in DOMAINS}
            st.caption("Every program in the index. " +
                       "  ·  ".join(f"{d} {n:,}" for d, n in split.items() if n))
        elif i < 4:
            what = {1: "keyword score", 2: "semantic score", 3: "hybrid score"}[i]
            st.caption(f"Top programs by {what}:")
            show = kept[:8]
            st.dataframe(pd.DataFrame([{
                "Program": r["program"], "Category": r["domain"],
                "Score": round(STAGE_SCORE[i](r), 2)} for r in show]),
                hide_index=True, width="stretch")
            if len(kept) > len(show):
                st.caption(f"…and {len(kept) - len(show):,} more")
            kept_ids = {r["program"] for r in kept}
            near = [r for r in stages[i - 1] if r["real"] and r["program"] not in kept_ids
                    and max(r["kw"], r["sem"], r["llm"]) >= 0.3]
            if near:
                st.markdown("**Near misses dropped here**")
                for r in near[:5]:
                    st.markdown(f"- `{r['program']}` — {r['why']} "
                                f"(kw {r['kw']:.2f}, sem {r['sem']:.2f})")
        else:
            if not kept:
                st.markdown(f"{badge('No match')} &nbsp; No program maps to this capability "
                            "at the current thresholds.", unsafe_allow_html=True)
            for r in kept:
                lv = level(r["final"], cfg)
                with st.container(border=True):
                    t, s = st.columns([5, 1])
                    t.markdown(f'{badge(lv)} &nbsp; **{r["program"]}**<br>'
                               f'<span class="sub">{r["why"]}</span>', unsafe_allow_html=True)
                    s.markdown(f"<div style='text-align:right;opacity:.6'>{r['final']:.2f}</div>",
                               unsafe_allow_html=True)
                    a, b, c = st.columns([1, 1, 3])
                    if a.button("✅ Accept", key=f"acc_{r['program']}", width="stretch"):
                        ss.decisions[r["program"]] = (lv, "Accepted")
                    if b.button("✖ Reject", key=f"rej_{r['program']}", width="stretch"):
                        ss.decisions[r["program"]] = (lv, "Rejected")
                    if r["program"] in ss.decisions:
                        c.markdown(f"**{ss.decisions[r['program']][1]}**")
            if ss.decisions:
                st.divider()
                out = pd.DataFrame([(name, p, *v) for p, v in ss.decisions.items()],
                                   columns=["capability", "program", "confidence", "decision"])
                st.download_button("⬇ Export validated mapping (CSV)", out.to_csv(index=False),
                                   "capability_mapping.csv", "text/csv")
    else:
        st.info("Pick a capability and press **Run search**.")

# ------------------------------------------------------------------ INGEST
with tab_ing:
    st.caption("Offline pipeline: load → store → embed → index")
    n = TOTAL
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
