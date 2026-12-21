# Capstone Documentation Index

Computer Science capstone research built on the WANAR Practice RAG system.

## Selected research topic

**Budget-Aware Retrieval-Augmented Generation: Trading Retrieval Depth and Model Calls Against Answer Quality**

WANAR is the experimental testbed. The CS contribution is measuring and optimizing the **quality–cost–latency** tradeoff, including a budget-aware retrieval policy.

## Share with teammates (PDFs)

Printable PDFs are in [`pdfs/`](./pdfs/):

| PDF | Who should read it |
|-----|--------------------|
| [00-team-concept-brief.pdf](./pdfs/00-team-concept-brief.pdf) | **Everyone first** — plain-language concept |
| [01-research-proposal.pdf](./pdfs/01-research-proposal.pdf) | Formal proposal (RQs, hypotheses, timeline) |
| [02-experiment-protocol.pdf](./pdfs/02-experiment-protocol.pdf) | Detailed experiment plan |
| [WANAR-capstone-team-pack.pdf](./pdfs/WANAR-capstone-team-pack.pdf) | All three combined |

## Markdown sources

| Doc | Purpose |
|-----|---------|
| [00-team-concept-brief.md](./00-team-concept-brief.md) | Team-friendly overview |
| [01-research-proposal.md](./01-research-proposal.md) | Problem, RQs, hypotheses, contributions, timeline |
| [02-experiment-protocol.md](./02-experiment-protocol.md) | Factors, metrics, baselines, analysis, threats to validity |

## Quick links in codebase

- Retrieval: `backend/rag/services/retrieval.py`
- Chat / generation: `backend/rag/services/chat.py`
- Eval runner: `backend/rag/management/commands/run_eval.py`
- Gold questions: `backend/rag/data/eval_questions.json`
- Tunables: `.env.example` (`RAG_TOP_K`, `RAG_MIN_SCORE`, model names)

## Status

- [x] Research topic selected (#4 cost–quality tradeoff)
- [x] Proposal drafted
- [x] Experiment protocol drafted
- [x] Team concept brief + PDFs
- [ ] Eval set expansion
- [ ] Experiment harness implementation
- [ ] Results collection
