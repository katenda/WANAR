# Citation Creation Exercises

Enock Katenda  
Student number: 800775240  
Corpus: WANAR Practice (506 curriculum chunks from three DSHS caregiver PDFs)  
Model: gpt-4o-mini (128,000-token context window)  
Tokenizer: cl100k_base (tiktoken)

I ran these measurements against my own project corpus. The runner is `python manage.py run_citation_exercises`. Raw numbers are in `results.json`.

## 1. Measure chars-per-token

I tokenized every chunk and compared the real characters-per-token ratio to the common heuristic `length / 4` (which assumes 4 characters per token).

| Metric | Value |
|--------|-------|
| Chunks | 506 |
| Mean chars per token | **4.4365** |
| Heuristic | 4.0 |

The heuristic **over-estimates token count**. Our text has more than 4 characters per token on average (curriculum PDFs have spaces, punctuation, and longer English words), so `length/4` invents more tokens than tiktoken actually produces.

Short script (also saved as `ex1_chars_per_token.py`):

```python
import os, django, tiktoken
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()
from rag.models import Chunk
enc = tiktoken.get_encoding("cl100k_base")
ratios = [len(t) / max(len(enc.encode(t)), 1)
          for t in Chunk.objects.values_list("content", flat=True)]
mean = sum(ratios) / len(ratios)
print(mean, "OVER-estimates tokens" if mean > 4 else "UNDER-estimates")
```

## 2. Measure the ceiling

I picked five questions I already know from the curriculum. For each one I assembled the same prompt my app would send (system instructions + numbered sources + question), then used string search to see whether a distinctive answer phrase was present in the retrieved context. That is the retrieval ceiling: if the phrase is missing, the model cannot honestly answer from context.

Default retrieval depth: k = 8 (my app setting).

| ID | Question | Answer phrase(s) searched | In context? | Generation OK? |
|----|----------|---------------------------|-------------|----------------|
| pc-1 | What is person-centered care? | person-centered care | yes | yes |
| pc-3 | Power over vs power with? | "Power over" is the practice; Power with | yes | yes |
| inf-1 | Standard precautions? | Implement infection control standard precautions | yes | no* |
| mh-1 | Signs of depression? | Loss of interest and pleasure in activities | **no** | no* |
| dem-1 | What is dementia / progression? | Alzheimer | yes | yes |

\*Generation “OK” means the model answer also contained the same distinctive phrase. For infection control and depression, the model still gave a reasonable answer in other words, but it missed my exact gold phrase.

**Ceiling share: 4 / 5 = 80%**  
**Generation phrase accuracy: 3 / 5 = 60%**

So retrieval already fails on one of five questions at k = 8 (depression signs: the exact symptom wording was not in the top chunks). Generation is a bit worse than the ceiling, which is what I expect: even when the text is present, the model does not always surface the exact wording I scored on.

## 3. Price your k

I priced the prompt for “What is person-centered care?” at several k values, then re-ran the five-question ceiling check at each k.

| k | Prompt tokens | Share of 128k window | Ceiling (5 questions) |
|---|---------------|----------------------|------------------------|
| 1 | 1,209 | 0.94% | 60% (3/5) |
| 3 | 2,467 | 1.93% | **80% (4/5)** |
| 5 | 3,758 | 2.94% | 80% |
| 10 | 7,873 | 6.15% | 80% |
| 20 | 16,823 | 13.14% | 80% |

**The ceiling stops improving at k = 3.** Raising k from 1 to 3 picks up one more gold phrase. Going past 3 through 20 does not raise the 5-question ceiling any further, but prompt tokens grow from about 2.5k to 16.8k. For this small, focused curriculum, k = 3–5 is enough for these questions; k = 20 mostly buys cost and latency.

## 4. Render three ways

Same five chunks for the person-centered-care query, three formats:

| Format | Tokens |
|--------|--------|
| Numbered text (`[Source i: title, p. N]`) | **3,616** |
| Compact JSON | 3,863 |
| Pretty JSON (indented) | 3,981 |

**I pick numbered text.** It is the cheapest of the three, matches what WANAR already sends to the model, and makes “Source 2” citations easy to map back to a row. Pretty JSON wastes tokens on braces, quotes, and indentation without adding content.

## 5. Make one citation checkable

Retrieved chunks are numbered Source 1…k in the prompt. I keep a map from source number → `rag_chunk.id`. After generation, I parse cited source numbers (or page numbers as a fallback) and run SQL that asks whether that row’s text contains support terms for the question.

Example mapping (person-centered care, k = 5): Source 1 → chunk_id 228 (Fundamentals, p. 20–21), Source 2 → 260, and so on.

SQL pattern (SQLite-friendly form of the check):

```sql
SELECT id
FROM rag_chunk
WHERE id = :chunk_id
  AND (
    LOWER(content) LIKE '%person-centered%'
    OR LOWER(content) LIKE '%preferences%'
  );
```

If the query returns a row, that citation is treated as supported.

**Pass fraction: 5 / 5 = 100%** on this run. Every answer that cited a Source N pointed at least one chunk whose text contained the support terms I chose for that question. That does not mean every claim in the answer is perfect; it means the cited rows are on-topic enough to check.

## Short takeaways

1. On this corpus, `length/4` over-estimates tokens (real ≈ 4.44 chars/token).  
2. Ceiling is 80% at k = 8; generation phrase-match is 60%.  
3. Ceiling plateaus at **k = 3** for these five questions; larger k mostly burns tokens.  
4. Numbered text is the best render format for citations and tokens.  
5. Source-number → row id + a simple SQL containment check makes citations auditable.

## Use of generative AI

I used Cursor, a generative AI coding assistant, to help draft this report and the exercise runner, and to help rerun the measurements. The token counts, ceiling scores, and citation checks are from those runs. The model answers inside the exercises came from gpt-4o-mini, which is part of the experiment, not a writing assistant for this report. I reviewed the submitted numbers. I am responsible for this write-up.

Cursor. (2026). Cursor: AI coding assistant. https://cursor.com

OpenAI. (2024). GPT-4o mini and text-embedding-3-small documentation. https://platform.openai.com/docs
