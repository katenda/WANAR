# Curriculum documents

The corpus is three public Washington State DSHS caregiver training manuals. They are not stored in git.

| Local filename | Book | Pages | Chunks after ingest |
|----------------|------|------:|--------------------:|
| `fundamentals of caregiving.pdf` | Fundamentals of Caregiving, 3rd edition (DSHS 22-1830) | 440 | 289 |
| `Mental health textbook .pdf` | Mental Health Level 1 | 116 | 114 |
| `dementia level one.pdf` | Dementia Level 1 | 104 | 103 |

## Where to obtain them

- Catalog: https://www.dshs.wa.gov/altsa/training/dshs-curriculum-and-materials-available
- Fundamentals PDF: https://www.dshs.wa.gov/sites/default/files/2026-10/22-1830.pdf
- Mental Health and Dementia manuals are listed on the same DSHS training-materials pages.

Filenames are case-sensitive and must match the table, including spaces.

## Generated data

Ingest creates chunk rows. The evaluation questions in `backend/rag/data/eval_questions.json` and the concept graph in `backend/rag/data/generated/` are produced for this project. Rebuild the graph with:

```bash
python manage.py build_concept_graph
```

Samples are in `backend/rag/data/generated/`. Chunk samples store page metadata and a short excerpt, not the full manual text.

## Ingest

```bash
cd backend
source .venv/bin/activate
python manage.py ingest_documents ../documents/
```
