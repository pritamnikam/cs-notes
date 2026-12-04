"""Capability -> COBOL code finder: chat-style discovery demo with dummy data.

Run:  pip install -U streamlit pandas
      streamlit run app.py

Layout: chat. Ask in plain words, get top programs as compact cards, refine with follow-ups.
The intent parsing is rule-based on purpose; swap `respond()` for an LLM router if you like.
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
      .block-container {padding-top: 1.5rem; max-width: 760px;}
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
LEVELS = list(COLORS)                     # High, Medium, Low, No match
RANK = {L: i for i, L in enumerate(LEVELS)}
PTYPE = {"BILLLATE.cbl": "batch", "BILLSTMT.cbl": "batch", "BILLNOTE.cbl": "online",
         "PAYAPPLY.cbl": "online", "PAYDUPCK.cbl": "batch", "ACCTCLOS.cbl": "batch",
         "ACCTINTR.cbl": "batch", "CUSTADDR.cbl": "online", "CUSTMAST.cbl": "online",
         "CLMADJ.cbl": "batch", "CLMAPRV.cbl": "online"}
DOMAIN_WORDS = {"billing": "Billing", "payment": "Payments", "account": "Accounts",
                "claim": "Claims", "customer": "Customer"}
STOP = {"where", "what", "does", "show", "find", "which", "program", "programs", "code",
        "the", "for", "how", "our", "are", "handle", "handles", "that", "with", "have", "any"}
SUGGESTIONS = ["Where do we calculate late fees?", "Which programs approve claims?",
               "Where is customer address validated?"]
FOLLOW_UPS = ["Narrow to batch programs", "Show more", "Only high confidence", "Reset"]

ss = st.session_state
ss.setdefault("messages", [dict(role="assistant", cards=[], cap=None, text=(
    "Hi! Ask me where a business capability lives in the COBOL code. "
    "Try one of these, or type your own."))])
ss.setdefault("ctx", None)
ss.setdefault("decisions", {})   # (capability, program) -> (level, decision)


def stems(text):
    return {w.rstrip("s")[:5] for w in re.findall(r"[a-z]+", text.lower())
            if len(w) > 2 and w not in STOP}


def match_capability(text):
    q = stems(text)
    best, best_sc = None, 0
    for name, (summary, _) in CAPABILITIES.items():
        n, s = stems(name), stems(summary)
        sc = 2 * len(q & n) + len(q & s)
        if len(q & n) >= 2 and sc > best_sc:
            best, best_sc = name, sc
    return best


def fresh_ctx(text):
    cap = match_capability(text)
    name = cap or text.strip().rstrip("?")
    summary = CAPABILITIES[cap][0] if cap else text.strip()
    return dict(name=name, summary=summary, domains=[], ptype=None, min_level=None, n=3)


def refine(ctx, t):
    """Apply a follow-up to the context. Returns (ctx, understood)."""
    ctx, ok = dict(ctx), False
    if any(k in t for k in ("reset", "clear", "start over", "remove filter")):
        ctx.update(domains=[], ptype=None, min_level=None, n=3)
        return ctx, True
    if "batch" in t:
        ctx["ptype"], ok = "batch", True
    if "online" in t:
        ctx["ptype"], ok = "online", True
    for word, dom in DOMAIN_WORDS.items():
        if word in t:
            ctx["domains"], ok = [dom], True
    if any(k in t for k in ("higher", "stricter")):
        cur = RANK.get(ctx["min_level"], 2)
        ctx["min_level"], ok = LEVELS[max(0, cur - 1)], True
    elif "high" in t:
        ctx["min_level"], ok = "High", True
    elif "medium" in t:
        ctx["min_level"], ok = "Medium", True
    elif re.search(r"\blow\b", t):
        ctx["min_level"], ok = "Low", True
    m = re.search(r"top (\d+)", t)
    if m:
        ctx["n"], ok = int(m.group(1)), True
    elif "more" in t:
        ctx["n"], ok = ctx["n"] + 3, True
    return ctx, ok


def is_followup(ctx, t):
    if not ctx or match_capability(t):   # a recognisable capability is a new question
        return False
    words = len(t.split())
    verbs = ("narrow", "only", "just", "filter", "restrict", "more", "reset", "clear",
             "top ", "exclude", "without", "higher", "stricter", "start over")
    has_filter = any(k in t for k in ("batch", "online", "high", "medium", "low")) or \
        any(k in t for k in DOMAIN_WORDS)
    return (any(v in t for v in verbs) and words <= 10) or (has_filter and words <= 4)


def run_query(ctx, cfg):
    doms = ctx["domains"] or cfg["domains"]
    rows = score_rows(raw_search(ctx["name"], ctx["summary"]), {**cfg, "domains": doms})
    rows = [r for r in rows if r["level"] != "No match"]
    if ctx["ptype"]:
        rows = [r for r in rows if PTYPE.get(r["program"]) == ctx["ptype"]]
    if ctx["min_level"]:
        rows = [r for r in rows if RANK[r["level"]] <= RANK[ctx["min_level"]]]
    return rows


def respond(text, cfg):
    t = text.lower().strip()
    if is_followup(ss.ctx, t):
        ctx, ok = refine(ss.ctx, t)
        if not ok:
            return dict(role="assistant", cards=[], cap=None, text=(
                "I can narrow by **program type** (batch / online), **category** "
                "(billing, payments, accounts, claims, customer), or **confidence** "
                "(high / medium / low), or **show more**."))
    else:
        ctx = fresh_ctx(text)
    ss.ctx = ctx
    rows = run_query(ctx, cfg)
    shown = rows[: ctx["n"]]
    tags = [x for x in (ctx["ptype"], ", ".join(ctx["domains"]) or None,
                        f"≥ {ctx['min_level']}" if ctx["min_level"] else None) if x]
    if not shown:
        msg = f"I couldn't find a match for **{ctx['name']}**"
        msg += " with those filters. Say **reset** to clear them." if tags else \
            " at the current thresholds. Try rephrasing, or lower the thresholds in ⚙."
        return dict(role="assistant", cards=[], cap=ctx["name"], text=msg)
    msg = f"Top {len(shown)} for **{ctx['name']}**:"
    if tags:
        msg += "  \n*Filters: " + " · ".join(tags) + "*"
    if len(rows) > len(shown):
        msg += f"  \n{len(rows) - len(shown)} more available. Say “show more”."
    cards = [dict(program=r["program"], level=r["level"], why=r["why"], score=r["score"],
                  domain=r["domain"], ptype=PTYPE.get(r["program"], "")) for r in shown]
    return dict(role="assistant", cards=cards, cap=ctx["name"], text=msg)


def send(text):
    ss.pending = text


def decide(cap, program, lv, decision):
    ss.decisions[(cap, program)] = (lv, decision)


def clear_chat():
    ss.messages = ss.messages[:1]
    ss.ctx, ss.decisions = None, {}


# ------------------------------------------------------------------ HEADER
left_h, right_h = st.columns([6, 1])
left_h.markdown("### 🧭 Code Finder")

with right_h.popover("⚙"):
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
    with st.expander("Offline ingestion"):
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
    if ss.decisions:
        out = pd.DataFrame([(c, p, *v) for (c, p), v in ss.decisions.items()],
                           columns=["capability", "program", "confidence", "decision"])
        st.download_button("⬇ Export decisions (CSV)", out.to_csv(index=False),
                           "capability_mapping.csv", "text/csv")
    st.button("🗑 Clear chat", on_click=clear_chat)

cfg = dict(mode=mode, domains=domains, w=w, t_high=t_high,
           t_med=min(t_med, t_high), t_low=min(t_low, t_med, t_high))

# -------------------------------------------------------------------- CHAT
prompt = st.chat_input("Ask where a capability lives, e.g. “Where do we calculate late fees?”")
text = ss.pop("pending", None) or prompt
if text:
    ss.messages.append(dict(role="user", text=text, cards=[], cap=None))
    with st.spinner("Searching…"):
        time.sleep(0.6)
        ss.messages.append(respond(text, cfg))

for i, m in enumerate(ss.messages):
    with st.chat_message(m["role"]):
        st.markdown(m["text"])
        for r in m["cards"]:
            with st.container(border=True):
                c1, c2, c3 = st.columns([8, 1, 1], vertical_alignment="center")
                d = ss.decisions.get((m["cap"], r["program"]))
                tag = f" &nbsp; **{d[1]}**" if d else ""
                c1.markdown(
                    f'{badge(r["level"])} &nbsp; **{r["program"]}**{tag}<br>'
                    f'<span class="sub">{r["why"]} · {r["domain"]} · {r["ptype"]} · '
                    f'{r["score"]:.2f}</span>', unsafe_allow_html=True)
                c2.button("✅", key=f"acc_{i}_{r['program']}", on_click=decide, help="Accept",
                          args=(m["cap"], r["program"], r["level"], "Accepted"))
                c3.button("✖", key=f"rej_{i}_{r['program']}", on_click=decide, help="Reject",
                          args=(m["cap"], r["program"], r["level"], "Rejected"))

# quick-reply chips (saves typing during a live demo)
last = ss.messages[-1]
if last["role"] == "assistant":
    options = SUGGESTIONS if len(ss.messages) == 1 else (FOLLOW_UPS if last["cards"] else
                                                          ["Reset"] + SUGGESTIONS[:1])
    cols = st.columns(len(options))
    for j, (col, opt) in enumerate(zip(cols, options)):
        col.button(opt, key=f"chip_{len(ss.messages)}_{j}", on_click=send, args=(opt,),
                   width="stretch")
