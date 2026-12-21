# Final-project focus (professor feedback)

**Feedback:** With a smaller dataset, include a **graph or multimodal** aspect in the final submission. Emphasize **data modeling and database querying**, not the user interface. Graph or multimodal extensions are natural here.

**Decision:** Add a **curriculum concept graph in PostgreSQL**. Skip multimodal search (figures/images) for the graded core. The textbooks are mostly text, and a graph produces clearer schema and query work.

The chat UI stays a thin demo. The grade should come from the schema, the queries, and how retrieval uses them.

---

## What stays

| Layer | Store | Role |
|-------|--------|------|
| Relational | PostgreSQL | Users, documents, chunks, modules, progress, quizzes, chat |
| Vector | PostgreSQL + pgvector | Semantic search over chunk embeddings |
| Graph | PostgreSQL (nodes + edges, recursive SQL) | Concepts, prerequisites, cross-book links |

Same public dataset: three DSHS caregiver PDFs → ~506 chunks. Concepts and edges are **derived from that corpus**, not a new private dataset.

---

## Graph model (draft)

```
Document 1──* Chunk
Chunk *──* Concept          via MENTIONS (edge; optional weight)
Concept *──* Concept        via RELATED_TO (cross-book or same-book)
LearningModule *──* Concept via COVERS
LearningModule *──* LearningModule via PREREQUISITE
```

Example nodes: `person-centered care`, `standard precautions`, `signs of depression`, `dementia communication`.

Example edges:

- Chunk p.22 of Fundamentals `MENTIONS` person-centered care
- Module 1 `COVERS` person-centered care
- Module 2 `PREREQUISITE` Module 1
- `power with` `RELATED_TO` person-centered care
- Dementia chunk `RELATED_TO` a Fundamentals communication concept

---

## Queries to demo (this is the point)

1. **Neighbors:** concepts mentioned by the top retrieved chunks.
2. **Cross-book:** concepts that appear in both Fundamentals and Dementia (or Mental Health).
3. **Prerequisite path:** shortest module path from a learner’s completed modules to a target concept (`WITH RECURSIVE`).
4. **Graph-augmented retrieval:** vector search returns seed chunks; SQL expands one hop (`MENTIONS` → `RELATED_TO` → other chunks) and the answer context includes those neighbors.
5. **Gap query:** concepts covered by a module the learner has not completed, restricted to concepts related to a failed quiz topic.

Each query should be showable as SQL (or a documented ORM equivalent) with a small result table.

---

## What not to spend the semester on

- Dashboard styling, onboarding screens, theme colors
- Training a new model
- Live object detection or image search, unless graph work is already done and there is spare time

Multimodal remains an optional extra: store figure captions from the PDFs and embed those captions. Only add it if the graph queries are finished.
