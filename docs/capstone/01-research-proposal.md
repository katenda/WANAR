# Capstone Research Proposal

## Title

**Budget-Aware Retrieval-Augmented Generation: Trading Retrieval Depth and Model Calls Against Answer Quality in an Educational RAG System**

## Program

Computer Science Capstone

## Testbed system

**WANAR Practice** — a curriculum-grounded study assistant for Washington State NAR / caregiver certification training. The system indexes official DSHS PDFs (Fundamentals of Caregiving, Mental Health Level 1, Dementia Level 1), retrieves relevant chunks via Chroma, and generates cited answers with OpenAI models.

This project uses WANAR as an **experimental platform**, not as the research contribution itself.

---

## 1. Problem statement

Retrieval-augmented generation (RAG) systems are typically configured with fixed hyperparameters:

- retrieval depth (`top_k`)
- similarity threshold (`min_score`)
- chunk size / overlap
- embedding and chat model choice

In practice, these choices create a **cost–latency–quality tradeoff**:

| Increase… | Often improves… | But also increases… |
|-----------|-----------------|---------------------|
| `top_k` | recall of relevant evidence | tokens sent to the LLM, latency, \$ cost |
| chunk size | local context continuity | noise / diluted relevance |
| larger chat model | answer fluency / reasoning | per-request cost and latency |
| lower `min_score` | candidate coverage | risk of irrelevant context |

For educational and vocational study tools, operators need configurations that are **good enough** under a budget, not maximum quality at any cost. Existing RAG tutorials rarely quantify this frontier with controlled experiments.

### Gap

There is limited **system-level experimental evidence** showing how educational RAG quality changes under explicit retrieval and generation budgets on a real multi-document curriculum corpus.

---

## 2. Research questions

### Primary research question (RQ1)

How do retrieval depth, filtering thresholds, and generation model choice affect the **answer quality vs. cost/latency** tradeoff in a multi-textbook educational RAG system?

### Secondary research questions

- **RQ2:** At what `top_k` does additional retrieval stop improving retrieval and answer metrics enough to justify the added token cost?
- **RQ3:** Can a simple **budget policy** (e.g., adaptive `top_k` or early refuse when confidence is low) approach near-best quality at substantially lower average cost than a fixed high-`top_k` baseline?
- **RQ4:** How stable is the Pareto frontier across question types (definitional, procedural, cross-book)?

---

## 3. Hypotheses

| ID | Hypothesis |
|----|------------|
| **H1** | Increasing `top_k` improves retrieval recall with diminishing returns beyond a knee point (expected near `top_k ∈ {4, 6, 8}` on this corpus). |
| **H2** | End-to-end answer quality (correctness / groundedness) plateaus earlier than raw retrieval recall, because extra low-ranked chunks add noise and tokens. |
| **H3** | A budget-aware policy that selects `top_k` from retrieval score margins can reduce average token cost by ≥20% while staying within 5 percentage points of the best fixed configuration’s quality score. |
| **H4** | Switching from a smaller to a larger chat model improves answer quality less than improving retrieval configuration, when measured per dollar spent. |

---

## 4. Contributions (CS framing)

1. **Experimental characterization** of the quality–cost–latency Pareto frontier for educational RAG on a fixed multi-document corpus.
2. **Measurement methodology** combining retrieval metrics, answer-quality rubrics, latency, and estimated API cost.
3. **Budget-aware RAG policy** that chooses retrieval depth (and optionally refuses) under a cost or latency constraint.
4. **Open experimental artifacts**: configuration matrix, eval set extensions, and result tables reproducible on WANAR.

Non-contributions (implementation context only): learner auth UI, quiz UX, dashboard styling.

---

## 5. Scope

### In scope

- Offline experiments on WANAR’s indexed DSHS curriculum corpus
- Controlled sweeps over retrieval and generation parameters
- Offline metrics + limited human rating of answer samples
- A simple adaptive budget policy and comparison to fixed baselines

### Out of scope

- Training new foundation models
- Clinical decision support claims
- Large-scale production multi-tenant deployment
- Claiming medical correctness beyond curriculum grounding

---

## 6. Success criteria

The project succeeds if it delivers:

1. A documented experiment matrix with ≥3 independent variables and reproducible runs
2. Quantitative Pareto curves (quality vs cost, quality vs latency)
3. Identification of a recommended operating point for WANAR under a stated budget
4. Evaluation of at least one budget-aware policy against fixed baselines
5. A written CS report with method, results, threats to validity, and limitations

---

## 7. System mapping (existing code)

| Research lever | Current WANAR setting / location |
|----------------|----------------------------------|
| `top_k` | `RAG_TOP_K` (default 8) — `config/settings.py`, `retrieval.py`, `chat.py` |
| `min_score` | `RAG_MIN_SCORE` (default 0.50) — `retrieval.py`, `grounding.py` |
| Chunking | `RAG_CHUNK_SIZE`, `RAG_CHUNK_OVERLAP` — `ingest.py`, `chunking.py` |
| Models | `OPENAI_CHAT_MODEL`, `OPENAI_EMBEDDING_MODEL` — `.env` / settings |
| Latency logs | `QueryLog.latency_ms` — `logging.py` |
| Retrieval eval | `python manage.py run_eval` — `eval.py`, `eval_questions.json` |

---

## 8. Related work themes (to expand in literature review)

- Retrieval-augmented generation and grounding
- Dense vs hybrid retrieval evaluation
- Cost-aware and cascade inference systems
- Educational NLP / intelligent tutoring evaluation
- Hallucination and faithfulness metrics for RAG

---

## 9. Timeline (10 weeks)

| Week | Focus |
|------|--------|
| 1–2 | Finalize RQ/hypotheses; expand gold eval set; instrument cost/latency logging |
| 3–4 | Implement experiment harness (config sweeps); run retrieval-only experiments |
| 5–6 | Run end-to-end generation experiments; compute cost model |
| 7 | Implement budget-aware policy; compare to baselines |
| 8 | Human rating sample; analyze Pareto frontier |
| 9 | Write results, ablations, threats to validity |
| 10 | Polish report, demo, and reproducibility appendix |

Detailed protocol: [02-experiment-protocol.md](./02-experiment-protocol.md)

---

## 10. Ethical / academic notes

- System is a **study aid**, not medical advice.
- Curriculum PDFs remain local (not redistributed) due to licensing.
- User study (if any) uses consent and no sensitive clinical data collection beyond study Q&A.
