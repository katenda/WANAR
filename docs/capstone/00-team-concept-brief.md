# WANAR Capstone — Concept Brief for Teammates

**Audience:** Project group mates  
**Purpose:** Understand the research concept in plain language  
**Date:** September 2026

---

## 1. What we already built

**WANAR Practice** is a study assistant for Washington State caregiver / NAR training.

It works like this:

1. Official training PDFs are split into text chunks and stored as vectors (Chroma).
2. A learner asks a question in the chat.
3. The system **retrieves** the most relevant chunks from the books.
4. An AI model (**generates**) an answer using only that retrieved context, with page citations.
5. Learners also get a guided study path, quizzes, and book downloads.

That product is useful. For a **Computer Science capstone**, building the app alone is not enough. We need a **measurable CS research question**.

---

## 2. The research idea in one sentence

> We will measure how changing RAG settings (how much we retrieve, which model we use) affects **answer quality**, **speed**, and **API cost** — and whether a smarter “budget-aware” policy can keep quality high while spending less.

This is called a **cost–quality–latency tradeoff** study.

---

## 3. Why this is real Computer Science

Most RAG demos pick fixed settings, for example:

- always retrieve top 8 chunks
- always use the same chat model

But:

- retrieving more chunks can improve answers… until extra chunks become noise
- more chunks also means more tokens → **higher cost** and **slower responses**
- a bigger model may help, but maybe not enough to justify the price

**Our CS contribution** is not “we made a chatbot.”  
It is:

1. Run controlled experiments on a real curriculum corpus
2. Plot the quality vs cost frontier (Pareto curve)
3. Design a simple **budget-aware policy** that chooses how much to retrieve based on confidence scores
4. Show with data whether that policy saves money without hurting quality much

---

## 4. Simple analogy

Imagine studying for an exam with a tutor:

| Setting | Everyday meaning |
|---------|------------------|
| `top_k` | How many textbook pages the tutor flips to before answering |
| `min_score` | How picky the tutor is about “this page is relevant” |
| Chat model | How expensive/smart the tutor is |
| Budget policy | Tutor decides: “I’m sure → check 2 pages” vs “I’m unsure → check 8 pages” |

We want evidence for the best strategy under a budget.

---

## 5. Main research question

**RQ1:** How do retrieval depth, score thresholds, and model choice affect answer quality vs cost/latency in our educational RAG system?

### Supporting questions

- When does adding more retrieved chunks stop being worth the money?
- Can an adaptive policy beat a fixed “always retrieve 8” setup on cost while staying close in quality?
- Do results differ by question type (definitions vs procedures vs cross-book)?

---

## 6. What we will measure

| Category | Examples |
|----------|----------|
| **Quality** | Did we retrieve the right book/page? Is the answer correct and grounded? |
| **Cost** | Estimated OpenAI $ per question (tokens × price) |
| **Latency** | Milliseconds from question to answer |

We already have a retrieval eval set (`eval_questions.json`) and latency logging. We will expand the question set and add cost tracking.

---

## 7. What we will compare

| Code | Meaning |
|------|---------|
| **B0** | AI only, no textbook retrieval (baseline for hallucination risk) |
| **B1** | Cheap fixed RAG (`top_k=4`) |
| **B2** | Current-style default (`top_k=8`) |
| **B3** | Expensive setup (high `top_k` + stronger model) |
| **T1** | Our budget-aware adaptive policy |

Success looks like: **T1 is close to B3 quality, closer to B1 cost.**

---

## 8. What is NOT the research claim

These are product features (important, but not the CS thesis):

- Phone login / profiles
- Quiz UI
- Dashboard layout
- “We used GPT”

Those belong in **Implementation**. The research claim is the tradeoff analysis + budget policy.

---

## 9. Team roles (suggested)

| Role | Work |
|------|------|
| Research lead | Keep RQs/hypotheses clear; write report method/results |
| Eval data | Expand gold questions; label expected book/pages |
| Systems / experiments | Build config sweep harness; log tokens/cost/latency |
| Analysis | Plots, Pareto tables, compare T1 vs baselines |
| Product / demo | Keep WANAR demo stable for presentation |

Everyone should understand Section 2–5 of this brief.

---

## 10. 10-week snapshot

| Weeks | Goal |
|-------|------|
| 1–2 | Lock research questions; expand eval set; add cost logging |
| 3–4 | Run retrieval sweeps (`top_k` × `min_score`) |
| 5–6 | Run full answer experiments; compute $ and latency |
| 7 | Implement adaptive budget policy |
| 8 | Rate answers; draw Pareto curves |
| 9–10 | Write report, polish demo, rehearse presentation |

---

## 11. Key terms glossary

| Term | Meaning |
|------|---------|
| **RAG** | Retrieval-Augmented Generation — search docs, then ask the LLM |
| **Chunk** | A piece of textbook text stored for search |
| **Embedding** | Numeric vector representing meaning of text |
| **top_k** | How many chunks to retrieve |
| **min_score** | Minimum similarity to keep a chunk |
| **Grounded answer** | Answer supported by retrieved curriculum text |
| **Hallucination** | Confident answer not supported by sources |
| **Pareto frontier** | Best quality you can get for each cost level |
| **Budget-aware policy** | Rules that spend more retrieval only when needed |

---

## 12. One-slide pitch (memorize this)

> WANAR is our educational RAG testbed.  
> Our CS research asks: **what is the best quality we can get under a cost/latency budget?**  
> We run controlled experiments, plot the tradeoff curve, and evaluate an adaptive retrieval policy against fixed baselines.

---

## Related documents

1. **Research Proposal** — formal problem, hypotheses, contributions  
2. **Experiment Protocol** — exact factors, metrics, phases, deliverables  

If you only read one document before the next meeting, read **this brief**.
