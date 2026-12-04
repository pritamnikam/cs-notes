"""Capability -> COBOL code finder. Demo skeleton with dummy data.

Run:  pip install -U streamlit pandas altair plotly
      streamlit run app.py

Views: Spotlight (+ vote strip, method showdown) | Coverage (treemap / heatmap) | Ingest
Replace the DATA section and `run_search()` with your real pipelines.
"""
import time

import altair as alt
import plotly.express as px
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Code Finder", page_icon="🧭", layout="centered")

# ----------------------------------------------------------------- styling
COLORS = {"High": "#2e9e5b", "Medium": "#e0b100", "Low": "#e8802a", "No match": "#9aa0a6"}
LEVELS = list(COLORS)
st.markdown(
    """
    <style>
      .block-container {padding-top: 1.5rem; max-width: 820px;}
      .card {border: 1px solid rgba(128,128,128,.25); border-radius: 16px; padding: 1.2rem 1.4rem;}
      .badge {display:inline-block; padding: .15rem .7rem; border-radius: 999px;
              color: white; font-weight: 600; font-size: .85rem;}
      .prog {font-size: 1.6rem; font-weight: 700; letter-spacing: .5px;}
      .bar {display:flex; height: 14px; border-radius: 8px; overflow:hidden; margin:.3rem 0 .2rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

# -------------------------------------------------------------------- DATA
# program -> (domain, summary)
PROGRAMS = {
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

# capability: (summary, [(program, keyword, semantic, llm, why)])
CAPABILITIES = {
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
    "Send overdue notice": (
        "Notify customers whose invoices are overdue.",
        [("BILLNOTE.cbl", .30, .36, .32, "Writes overdue letters to print queue.")]),
    "Verify customer identity (KYC)": (
        "Confirm customer identity against regulatory requirements.",
        [("CUSTMAST.cbl", .12, .18, .10, "Master file only; no identity checks.")]),
}

# --------------------------------------------------------------- SEARCH
METHODS = ["Keyword", "Semantic", "Hybrid", "LLM verdict"]


def method_scores(kw, sem, llm, w):
    hybrid = w * sem + (1 - w) * kw
    return {"Keyword": kw, "Semantic": sem, "Hybrid": hybrid,
            "LLM verdict": 0.5 * hybrid + 0.5 * llm}


def run_search(cap, cfg):
    """Dummy scorer. Swap in keyword / semantic / hybrid / LLM pipeline here."""
    _, cands = CAPABILITIES[cap]
    rows = []
    for prog, kw, sem, llm, why in cands:
        domain = PROGRAMS[prog][0]
        if cfg["domains"] and domain not in cfg["domains"]:
            continue
        scores = method_scores(kw, sem, llm, cfg["w"])
        score = scores[cfg["mode"]]
        rows.append({"program": prog, "domain": domain, "score": round(score, 2),
                     "level": level(score, cfg), "why": why,
                     "kw": kw, "sem": sem, "llm": llm, "scores": scores})
    return sorted(rows, key=lambda r: -r["score"])


def level(score, cfg):
    if score >= cfg["t_high"]:
        return "High"
    if score >= cfg["t_med"]:
        return "Medium"
    if score >= cfg["t_low"]:
        return "Low"
    return "No match"


def badge(lv):
    return f'<span class="badge" style="background:{COLORS[lv]}">{lv}</span>'


# ------------------------------------------------------------------ HEADER
st.session_state.setdefault("idx", 0)
st.session_state.setdefault("decisions", {})

left, right = st.columns([5, 1])
left.title("🧭 Code Finder")
left.caption("Which COBOL programs implement our business capabilities?")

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

# Pre-compute results for every capability (drives dial + heatmap)
names = list(CAPABILITIES)
results = {c: run_search(c, cfg) for c in names}
best = {c: (r[0] if r else None) for c, r in results.items()}
best_level = {c: (b["level"] if b else "No match") for c, b in best.items()}

# -------------------------------------------------------------- CONF. DIAL
counts = {lv: sum(1 for v in best_level.values() if v == lv) for lv in LEVELS}
bar = "".join(
    f'<div style="width:{100*counts[lv]/len(names)}%;background:{COLORS[lv]}"></div>'
    for lv in LEVELS)
st.markdown(f'<div class="bar">{bar}</div>', unsafe_allow_html=True)
st.caption("  ·  ".join(f"{lv} **{counts[lv]}**" for lv in LEVELS))

tab_spot, tab_cov, tab_ing = st.tabs(["Spotlight", "Coverage", "Ingest"])

# --------------------------------------------------------------- SPOTLIGHT
with tab_spot:
    st.session_state.idx = min(st.session_state.idx, len(names) - 1)
    c1, c2, c3 = st.columns([1, 4, 1])
    if c1.button("◀", width="stretch"):
        st.session_state.idx = (st.session_state.idx - 1) % len(names)
        st.rerun()
    if c3.button("▶", width="stretch"):
        st.session_state.idx = (st.session_state.idx + 1) % len(names)
        st.rerun()
    cap = names[st.session_state.idx]
    c2.markdown(f"<div style='text-align:center'>{st.session_state.idx + 1} / {len(names)}</div>",
                unsafe_allow_html=True)

    st.subheader(cap)
    st.write(CAPABILITIES[cap][0])

    compare = st.toggle("Compare methods", help="Top hit per search method, side by side")
    if compare:
        cols = st.columns(4)
        for col, m in zip(cols, METHODS):
            with col:
                st.markdown(f"**{m}**")
                if not results[cap]:
                    st.caption("none")
                    continue
                t = max(results[cap], key=lambda r: r["scores"][m])
                lv = level(t["scores"][m], cfg)
                if lv == "No match":
                    st.markdown(badge(lv), unsafe_allow_html=True)
                    st.caption("nothing found")
                else:
                    st.markdown(badge(lv), unsafe_allow_html=True)
                    st.caption(f"{t['program']}  \n{t['scores'][m]:.2f}")
        st.divider()

    hits = [r for r in results[cap] if r["level"] != "No match"]
    if not hits:
        st.markdown(f'<div class="card">{badge("No match")}<br><br>'
                    'No program maps to this capability at the current thresholds.</div>',
                    unsafe_allow_html=True)
    else:
        top = hits[0]
        found = [m for m in METHODS if top["scores"][m] >= cfg["t_low"]]
        votes = " &nbsp; ".join(
            f'<span style="color:{COLORS["High"] if m in found else "#9aa0a6"}">'
            f'{"●" if m in found else "○"} {m}</span>' for m in METHODS)
        st.markdown(
            f'<div class="card">{badge(top["level"])} &nbsp; '
            f'<span style="font-size:.85rem">{votes}</span>'
            f'<div class="prog">{top["program"]}</div>'
            f'<div style="opacity:.75">{PROGRAMS[top["program"]][1]}</div><br>'
            f'<b>Why:</b> {top["why"]}</div>', unsafe_allow_html=True)
        st.write("")
        a, r_, _ = st.columns([1, 1, 3])
        key = (cap, top["program"])
        if a.button("✅ Accept", width="stretch"):
            st.session_state.decisions[cap] = (top["program"], top["level"], "Accepted")
        if r_.button("✖ Reject", width="stretch"):
            st.session_state.decisions[cap] = (top["program"], top["level"], "Rejected")
        if cap in st.session_state.decisions:
            st.caption(f"Decision: **{st.session_state.decisions[cap][2]}**")

        with st.expander("Evidence"):
            st.dataframe(pd.DataFrame([{"program": top["program"], "keyword": top["kw"],
                                        "semantic": top["sem"], "llm": top["llm"],
                                        "final score": top["score"]}]),
                         hide_index=True, width="stretch")
        if len(hits) > 1:
            with st.expander(f"{len(hits) - 1} more candidate(s)"):
                for h in hits[1:]:
                    st.markdown(f'{badge(h["level"])} &nbsp; **{h["program"]}** — {h["why"]}',
                                unsafe_allow_html=True)

    if st.session_state.decisions:
        st.divider()
        out = pd.DataFrame(
            [(c, *v) for c, v in st.session_state.decisions.items()],
            columns=["capability", "program", "confidence", "decision"])
        st.download_button("⬇ Export validated mapping (CSV)", out.to_csv(index=False),
                           "capability_mapping.csv", "text/csv")

# ---------------------------------------------------------------- COVERAGE
with tab_cov:
    view = st.radio("View", ["Treemap", "Heatmap"], horizontal=True,
                    label_visibility="collapsed")
    if view == "Treemap":
        st.caption("Capabilities grouped by the domain of their best match. Click a box to zoom.")
        tdf = pd.DataFrame([
            {"domain": best[c]["domain"] if best_level[c] != "No match" else "Unmapped",
             "capability": c, "level": best_level[c]} for c in names])
        fig = px.treemap(tdf, path=[px.Constant("All"), "domain", "capability"],
                         color="level",
                         color_discrete_map={**COLORS, "(?)": "rgba(128,128,128,.15)"})
        fig.update_traces(root_color="rgba(0,0,0,0)", textinfo="label",
                          hovertemplate="%{label}<extra></extra>")
        fig.update_layout(margin=dict(t=10, l=0, r=0, b=0), height=430, showlegend=False)
        st.plotly_chart(fig, width="stretch")
    else:
        st.caption("Best confidence per capability and domain.")
        all_domains = sorted({d for d, _ in PROGRAMS.values()})
        cells = []
        for c in names:
            for d in all_domains:
                sc = [r for r in results[c] if r["domain"] == d]
                top_ = sc[0] if sc else None
                cells.append({"capability": c, "domain": d,
                              "level": top_["level"] if top_ else "No match",
                              "score": top_["score"] if top_ else None,
                              "program": top_["program"] if top_ else ""})
        df = pd.DataFrame(cells)
        base = alt.Chart(df).encode(
            x=alt.X("domain:N", title=None, axis=alt.Axis(orient="top", labelAngle=0)),
            y=alt.Y("capability:N", title=None, sort=names))
        heat = base.mark_rect(stroke="white", strokeWidth=2, cornerRadius=4).encode(
            color=alt.Color("level:N", legend=None,
                            scale=alt.Scale(domain=LEVELS, range=list(COLORS.values()))),
            tooltip=["capability", "domain", "level", "score", "program"])
        st.altair_chart(heat.properties(height=36 * len(names)), width="stretch")
    gaps = [c for c in names if best_level[c] in ("Low", "No match")]
    if gaps:
        st.info("Gaps to review: " + ", ".join(gaps))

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
        st.write("Last run: nothing yet. Press the button to simulate.")
