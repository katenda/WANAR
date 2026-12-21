# Generated graph data

`python manage.py build_concept_graph` scans ingested chunk text and writes the files in this folder.

Generation rules:

1. A concept is mentioned when any of its phrases appears in the chunk, case-insensitive. The phrase lists are in `concepts.json` and in the command source.
2. Two concepts get a `related_to` edge when they appear together in at least 3 chunks.

Files:

- `concepts.json` — the 17 concepts and their phrases
- `graph_summary.json` — counts from the last run
- `mentions_sample.json` — first 25 mention edges
- `related_to.json` — all co-occurrence edges kept by the threshold
- `chunk_sample.json` — chunk metadata plus a short excerpt, not the full manual text

Rebuild after ingest:

```bash
cd backend
source .venv/bin/activate
python manage.py build_concept_graph
```
