# Curriculum documents

Place the three official Washington State DSHS caregiver training PDFs in this folder before running ingest.

## Expected files

| File | Book |
|------|------|
| `fundamentals of caregiving.pdf` | Fundamentals of Caregiving |
| `Mental health textbook .pdf` | Mental Health Level 1 |
| `dementia level one.pdf` | Dementia Level 1 |

Filenames are case-sensitive and must match exactly (including spaces).

## Why PDFs are not in Git

These are official DSHS curriculum materials. They are large (~25 MB total) and may be subject to licensing. Each developer or deployment should obtain copies from official sources and add them locally.

## Ingest

From the `backend/` directory:

```bash
source .venv/bin/activate
python manage.py ingest_documents ../documents/
```

Use `--dry-run` to preview and `--force` to re-index after replacing a PDF.
