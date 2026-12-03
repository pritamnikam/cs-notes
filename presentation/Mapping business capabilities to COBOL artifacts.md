**COBOL capability mapping**

# Finding the code behind a business capability

Hybrid retrieval, code structure and calibrated confidence for 40-year-old COBOL estates.

### Question we answer

“Which programs, JCLs and copybooks implement *Claims adjudication*?”

### Goal

A trustworthy, complete list, with a confidence score, and far less SME time.

Use ← → keys or the buttons to move through the slides.

## The problem in plain English

### What we have

- Millions of lines of COBOL, touched by thousands of engineers
- Docs that are sparse and out of date
- Many ways in: MAVI screens, batch JCL, CRUD abstractions

### What we need

- Business capability → artifact coverage
- High recall: a missed program is a missed dependency
- Evidence an SME can verify quickly

Many entry paths reach overlapping code, and no documented link joins it back to the business term.

### Why it is hard

vocabulary gapmany-to-many mappingindirect call pathsgiant multi-purpose programsLLM summary errorsno ground truth

**Business value:** capability-by-capability modernization, impact analysis, test scoping, knowledge retention, audit traceability.

## Research domain

### Feature / concept location

Find the code that implements a concept. Classic approaches use information retrieval, static analysis and dynamic traces.

### Traceability recovery

Link requirements or documentation to source code, often with LSI or probabilistic IR.

### Modern retrieval

Dense embeddings, hybrid lexical + semantic search, rank fusion, cross-encoder reranking.

### LLM-assisted comprehension

Summaries, GraphRAG, agentic code investigation, LLM-as-judge.

Combining all three signals beats any single one in the feature-location literature.

Takeaway: our problem is a known research problem, and the literature says combining text, structure and runtime evidence beats any single signal.

## Current approach

COBOL artifact→LLM business summary→embedding + text index

### Semantic

Cosine similarity between capability and artifact summaries.\
\+ bridges vocabulary · − misses exact terms

### Keyword (BM25)

Term matching on summaries.\
\+ exact, explainable · − fails when words differ

### Hybrid

RRF fusion, then reranking.\
\+ strong recall · − blind to code structure

Current pipeline: two independent rankings, fused by rank so score scales never need matching.

Capability summaries are LLM-drafted and business-reviewed. Artifact summaries are LLM-generated.

## Review feedback, and how we treat it

### 1. Separate metadata and summary embeddings

Good idea. Caveat: cosine scores from different fields are not comparable, so use RRF across fields first, then learn weights from labels. Names embed poorly, so handle identifiers lexically with a glossary.

### 2. Rewrite the capability into a structured query

Good idea. Generate it in the **same schema** as artifact facets, keep the original query as one variant, and add paraphrases or a hypothetical artifact (HyDE).

## Proposed improvements

### Grounded facets

Static analysis facts (CALL, COPY, SQL, files, CICS) injected into the summary prompt. Same schema for capability and artifact.

### Multi-field retrieval

Facet vectors: purpose, entity/action, rules, metadata. Lexical identifiers. RRF across all.

### Structure expansion

Call graph, JCL steps and shared data stores pull in artifacts text cannot see. Hub nodes are limited.

### Evidence-based judge

An LLM labels IMPLEMENTS / SUPPORTS / ENTRY with cited evidence, on the top 30–50 only.

### Calibrated confidence

Combine signals, calibrate on SME labels, bucket into confirmed / likely / possible.

### Active learning

SMEs review only the uncertain bucket, and their verdicts retrain the calibrator.

Capability→Structured query→Multi-field hybrid→Graph expand→Judge→Calibrated tiers

## Try it: rank fusion

Three retrievers rank the same artifacts. Change the weights and watch the fused order move.

Semantic weight: **1.0** Keyword weight: **1.0** Graph weight: **0.0** RRF constant k: **60**

Try graph weight 2: `DATECHK` and `CLMVAL02` rise although text barely mentions them.

## Why structure matters

Text search finds the obvious programs. The call and data graph finds the ones whose summaries never mention the capability. Seed data example, “Claims adjudication”.

### Rule 1: direct neighbours

A direct caller or callee of a strong seed is admitted at hop 1. This brings in the batch job and the validation program.

### Rule 2: shared data

Further out, or via a table, an artifact needs two independent links. This keeps unrelated programs out.

## How long should summaries be?

| Item | Suggested length |
| --- | --- |
| Artifact summary (embedded) | 80–150 words, one purpose |
| One-liner (also lexical) | 15–25 words |
| Metadata text | 20–60 words |
| Large program | 60–120 words per section + 100–150 word rollup |
| Copybook / JCL | 30–80 / 40–100 words |
| Capability query | 50–120 words; sub-capabilities 20–50 each |
| Detail version (judge only) | 250–400 words |

These are starting hypotheses. Tune them with an ablation (50 / 100 / 200 / 400 words) on the labeled set, and keep query and document similar in length and schema.

## Evaluation and rollout

### Golden set

- 20–30 capabilities, SME-labeled
- Pool candidates from all methods
- Second SME on 20% (Cohen’s kappa)
- Hold out a third for testing

### Metrics

- Recall@20/50/100 (primary)
- nDCG@20, precision per bucket
- Calibration error
- SME minutes per capability

### Phases

1. Parser facts, grounded summaries, baseline
2. Structured query, multi-field RRF
3. Graph expansion, judge
4. Calibration, review UI

Illustrative thresholds. Real cut-offs come from the calibration curve and the recall target.

## Alternatives considered

| Approach | Strength | Weakness |
| --- | --- | --- |
| Graph-first static analysis | Deterministic, precise | No business meaning |
| Inverse classification | Tag each artifact once | Needs a good taxonomy |
| Knowledge graph / GraphRAG | Rich queries | Heavy build, extraction errors |
| Data-centric (CRUD matrix) | Strong business signal | Weak for logic-only code |
| Dynamic traces | Highest precision | Needs environments and scenarios |
| Fine-tuned retriever | Best once labeled | Needs SME labels |
| Agentic investigation | Handles edge cases | Slow, costly |

## Literature references

Compiled from memory of well-known works. Please verify titles, venues and years before citing externally.

### Feature location and traceability

- Biggerstaff, Mitbander, Webster. The concept assignment problem in program understanding. ICSE 1993.
- Antoniol et al. Recovering traceability links between code and documentation. IEEE TSE 2002.
- Marcus, Maletic. Recovering documentation-to-source-code traceability links using LSI. ICSE 2003.
- Poshyvanyk et al. Feature location using probabilistic ranking of methods based on execution scenarios and IR. IEEE TSE 2007.
- Dit, Revelle, Gethers, Poshyvanyk. Feature location in source code: a taxonomy and survey. JSEP 2013.

### Retrieval and fusion

- Robertson, Zaragoza. The probabilistic relevance framework: BM25 and beyond. FnTIR 2009.
- Cormack, Clarke, Büttcher. Reciprocal rank fusion outperforms Condorcet and individual rank learning methods. SIGIR 2009.
- Karpukhin et al. Dense passage retrieval for open-domain question answering. EMNLP 2020.
- Khattab, Zaharia. ColBERT. SIGIR 2020.
- Nogueira, Cho. Passage re-ranking with BERT. 2019.

### LLM-era techniques

- Lewis et al. Retrieval-augmented generation for knowledge-intensive NLP tasks. NeurIPS 2020.
- Gao et al. Precise zero-shot dense retrieval without relevance labels (HyDE). ACL 2023.
- Edge et al. From local to global: a Graph RAG approach to query-focused summarization. 2024.

### Calibration and migration

- Platt. Probabilistic outputs for support vector machines. 1999.
- Zadrozny, Elkan. Transforming classifier scores into accurate multiclass probability estimates. KDD 2002.
- Guo et al. On calibration of modern neural networks. ICML 2017.
- Fowler. StranglerFigApplication (blog), 2004.

## Run the working demo

The companion package runs fully local on Docker Desktop: Postgres + pgvector, Ollama (embedding and chat models), and a Streamlit UI with insurance-domain COBOL seed data.

```
unzip cobol-capability-finder.zip && cd cobol-capability-finder
docker compose up -d --build
# first start pulls the models, then open
http://localhost:8501
```

### In the UI

- Ingest seed COBOL and JCL
- Pick a capability, see ranked artifacts
- Compare semantic, keyword, hybrid, and hybrid + graph
- Recall against the seed gold labels

### Next steps

- Label 20–30 real capabilities
- Run the ablation
- Add judge and calibration