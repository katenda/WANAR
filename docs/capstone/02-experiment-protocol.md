# Experiment Protocol — Budget-Aware RAG

Companion to [01-research-proposal.md](./01-research-proposal.md).

This document defines **what to measure**, **how to run experiments**, and **how to report results** so the capstone is reproducible and CS-rigorous.

---

## 1. Objectives

1. Quantify how RAG configuration changes **quality**, **latency**, and **cost**.
2. Locate the **knee / Pareto-optimal** operating points for WANAR.
3. Evaluate whether a **budget-aware policy** can match near-best quality at lower average cost.

---

## 2. Evaluation datasets

### 2.1 Retrieval gold set (existing + expand)

**Existing:** `backend/rag/data/eval_questions.json`  
Each item includes:

- `id`
- `question`
- `source_type` (`fundamentals` | `mental_health` | `dementia`)
- `page_min`, `page_max`

**Expansion target for capstone:** 80–120 items total, stratified by:

| Category | Example | Count target |
|----------|---------|--------------|
| Definitional | “What is person-centered care?” | ~30% |
| Procedural | “How should a caregiver assist with bathing?” | ~30% |
| Clinical-knowledge (curriculum) | depression signs, dementia behaviors | ~25% |
| Cross-book / ambiguous | questions that could match multiple books | ~15% |

### 2.2 Generation judgment set

Select **40–60** questions (subset of gold set) for full answer generation and quality scoring.

For each item, store:

```json
{
  "id": "pc-1",
  "question": "...",
  "source_type": "fundamentals",
  "page_min": 17,
  "page_max": 30,
  "must_include_concepts": ["person-centered", "resident preferences"],
  "forbidden_if_ungrounded": true
}
```

---

## 3. Independent variables (experiment factors)

### Factor A — Retrieval depth (`top_k`)

Values: `{1, 2, 4, 6, 8, 12}`

### Factor B — Similarity threshold (`min_score`)

Values: `{0.35, 0.45, 0.50, 0.60}`

### Factor C — Chat model

Values (example; adjust to available OpenAI models):

| Alias | Model |
|-------|--------|
| `small` | `gpt-4o-mini` |
| `large` | `gpt-4o` (or current stronger chat model) |

Keep embedding model fixed (`text-embedding-3-small`) unless running a dedicated embedding ablation.

### Factor D — Chunking (optional second-phase ablation)

Only if time allows (requires re-ingest):

| Config | `chunk_size` | `overlap` |
|--------|--------------|-----------|
| C1 | 500 | 75 |
| C2 | 1000 | 150 |
| C3 | 1500 | 200 |

**Default first pass:** fix chunking at current production settings (1000 / 150) and sweep A×B×C.

---

## 4. Dependent variables (metrics)

### 4.1 Retrieval metrics (all questions)

| Metric | Definition |
|--------|------------|
| **Pass@k** | Fraction of questions where ≥1 retrieved chunk falls in expected page range (existing eval style) |
| **Recall@k (book)** | Correct `source_type` appears in top-k |
| **MRR** | Reciprocal rank of first page-correct hit |
| **Avg retrieved** | Mean number of chunks returned after `min_score` filter |

### 4.2 Generation metrics (judgment set)

Use a 0–2 rubric per answer (human or LLM-as-judge + human spot-check):

| Score | Meaning |
|-------|---------|
| 0 | Incorrect, off-topic, or unsupported |
| 1 | Partially correct / incomplete / weakly grounded |
| 2 | Correct and grounded in retrieved curriculum |

Aggregate:

- **Mean answer score** (0–2)
- **Groundedness rate** — answer claims supported by cited pages
- **Citation precision** — cited pages that match retrieved evidence
- **Refusal rate** — system declines when evidence is weak (if policy supports refuse)

### 4.3 Systems metrics (every run)

| Metric | How to measure |
|--------|----------------|
| **Latency (ms)** | End-to-end chat request (`QueryLog.latency_ms`) + stage timers (embed / retrieve / generate) |
| **Prompt tokens** | Tokens in retrieved context + system/user prompt |
| **Completion tokens** | Model output tokens |
| **Estimated cost (USD)** | `(prompt_tokens * p_rate) + (completion_tokens * c_rate) + embedding_cost` |

### 4.4 Cost model (fill with current OpenAI rates)

Document rates used on experiment date:

```text
Chat small:  $X / 1M input, $Y / 1M output
Chat large:  $A / 1M input, $B / 1M output
Embeddings:  $E / 1M tokens
```

Report both:

- **Cost per query**
- **Cost per quality point** = mean_cost / mean_answer_score

---

## 5. Baselines and treatments

| ID | Configuration | Purpose |
|----|---------------|---------|
| **B0** | No retrieval (LLM only, same model) | Upper bound on hallucination risk / ungrounded cost |
| **B1** | Fixed `top_k=4`, `min_score=0.50`, small model | Cheap fixed RAG |
| **B2** | Fixed `top_k=8`, `min_score=0.50`, small model | Current WANAR-like default |
| **B3** | Fixed `top_k=12`, `min_score=0.35`, large model | Expensive quality-seeking baseline |
| **T1** | Budget policy: adaptive `top_k` from score margin | Proposed method |
| **T2** (optional) | Budget policy + refuse if top score < threshold | Safety/cost hybrid |

### Suggested adaptive policy (T1)

```text
retrieve candidates with top_k_max = 12
if top1_score < τ_low: use k = 0 (refuse or ask clarifying question)
else if (top1_score - top2_score) > δ: use k = 2
else if top1_score > τ_high: use k = 4
else: use k = 8
then generate with small model
```

Tune `τ_low`, `τ_high`, `δ` on a **dev split** (20% of questions); evaluate on held-out test split.

---

## 6. Experiment matrix (minimum viable)

### Phase I — Retrieval-only sweep

For each `(top_k, min_score)` in:

- `top_k ∈ {1,2,4,6,8,12}`
- `min_score ∈ {0.35,0.45,0.50,0.60}`

Run retrieval eval on full gold set.  
**Outputs:** Pass@k, MRR, book recall, avg chunks kept.

### Phase II — End-to-end generation sweep

For promising retrieval configs (e.g., top 6 by Pass@k / efficiency):

- Generate answers with `small` and (subset) `large`
- Score with rubric
- Record latency + token + cost

### Phase III — Budget policy

- Train/tune T1 thresholds on dev split
- Compare T1 vs B1/B2/B3 on test split for quality, cost, latency

---

## 7. Instrumentation plan (implementation checklist)

Add an experiment harness (management command or script) that:

1. Loads question set
2. Applies a config override (`top_k`, `min_score`, model)
3. Runs retrieve and/or chat
4. Writes a JSONL/CSV row per question:

```text
run_id, config_id, question_id, top_k, min_score, model,
pass_retrieval, mrr, book_correct,
answer_score, grounded,
latency_ms, prompt_tokens, completion_tokens, est_cost_usd,
retrieved_pages, cited_pages
```

5. Aggregates means and confidence intervals (bootstrap optional)

### Suggested command shape

```bash
python manage.py run_budget_experiments \
  --phase retrieval \
  --out results/phase1.csv

python manage.py run_budget_experiments \
  --phase generation \
  --configs results/selected_configs.json \
  --out results/phase2.csv
```

Keep raw outputs under `docs/capstone/results/` (gitignored if large) and commit summary tables.

---

## 8. Analysis plan

1. Plot **Pass@k / mean answer score vs `top_k`** for each `min_score`
2. Plot **Pareto frontier**: mean answer score (y) vs mean cost (x); annotate latency
3. Identify **knee point** where marginal quality gain per extra \$ falls below a threshold
4. Compare T1 vs best fixed config using paired differences on the same questions
5. Break down by question category (definitional vs procedural vs cross-book)

### Statistical reporting (lightweight but credible)

- Report means ± std over questions
- Use paired bootstrap or Wilcoxon signed-rank for T1 vs B2 if sample ≥40
- Pre-register primary metric: **mean answer score** and secondary: **cost per query**

---

## 9. Threats to validity

| Threat | Mitigation |
|--------|------------|
| Small / biased question set | Stratify; expand to ≥80 items; publish item list |
| LLM-as-judge bias | Double-rate 20% with human scores; report agreement |
| Price/rate changes | Record rate card + date; also report token counts |
| Prompt sensitivity | Freeze system prompt across configs |
| Corpus drift | Freeze ingest hash / Chroma snapshot for experiment week |
| Overfitting thresholds | Dev/test split for policy tuning |

---

## 10. Deliverables checklist

- [ ] Expanded eval JSON (≥80 retrieval items; ≥40 generation items)
- [ ] Experiment harness + config overrides
- [ ] Phase I result table + plots
- [ ] Phase II result table + Pareto plots
- [ ] Budget policy implementation + Phase III comparison
- [ ] Capstone report sections: Method, Results, Discussion, Limitations
- [ ] Reproducibility appendix (commands, seeds, rate card, commit hash)

---

## 11. Reporting templates

### Result table (example)

| Config | Pass@k | Mean score | Latency ms | Cost $/q | Cost / score |
|--------|--------|------------|------------|----------|--------------|
| B1 k=4 | | | | | |
| B2 k=8 | | | | | |
| B3 k=12+large | | | | | |
| T1 adaptive | | | | | |

### Claim language (safe for CS report)

> Under a fixed educational corpus, increasing retrieval depth improved recall with diminishing returns. A score-margin budget policy reduced average token cost by X% while remaining within Y points of the best fixed configuration’s mean answer score.

Avoid claiming clinical efficacy.

---

## 12. Definition of done

Experiments are complete when:

1. Phase I–III tables exist for the locked eval sets  
2. At least one Pareto figure is reproducible from saved CSVs  
3. H1–H3 are explicitly supported, partially supported, or rejected with evidence  
4. A recommended WANAR production config is justified by the data (not intuition)
