"""
Build the curriculum concept graph from ingested chunks.

This is the generated data for the course submission:
- concept nodes are a fixed curriculum vocabulary
- a mentions edge is created when a chunk contains one of the concept phrases
- a related_to edge is created when two concepts co-occur in at least
  --min-cooccur chunks (default 3)

Writes:
  backend/rag/data/generated/graph_summary.json
  backend/rag/data/generated/mentions_sample.json
  backend/rag/data/generated/related_to.json
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from django.core.management.base import BaseCommand

from rag.models import Chunk

# Phrase lists are the generation rules. A concept is mentioned when any phrase
# appears in the chunk text, case-insensitive.
CONCEPTS = [
    {"id": 1, "name": "person-centered care", "phrases": ["person-centered", "person centered"]},
    {"id": 2, "name": "power with", "phrases": ["power with"]},
    {"id": 3, "name": "power over", "phrases": ["power over"]},
    {"id": 4, "name": "standard precautions", "phrases": ["standard precautions"]},
    {"id": 5, "name": "hand hygiene", "phrases": ["hand hygiene", "handwashing", "hand washing"]},
    {"id": 6, "name": "resident rights", "phrases": ["resident rights", "client rights"]},
    {"id": 7, "name": "abuse reporting", "phrases": ["abuse", "neglect", "mandatory report"]},
    {"id": 8, "name": "activities of daily living", "phrases": ["activities of daily living", "bathing"]},
    {"id": 9, "name": "documentation", "phrases": ["documentation", "documenting"]},
    {"id": 10, "name": "depression", "phrases": ["depression"]},
    {"id": 11, "name": "anxiety", "phrases": ["anxiety"]},
    {"id": 12, "name": "psychosis", "phrases": ["psychosis", "psychotic"]},
    {"id": 13, "name": "schizophrenia", "phrases": ["schizophrenia"]},
    {"id": 14, "name": "dementia", "phrases": ["dementia"]},
    {"id": 15, "name": "Alzheimer", "phrases": ["alzheimer"]},
    {"id": 16, "name": "communication", "phrases": ["communication", "communicate"]},
    {"id": 17, "name": "infection control", "phrases": ["infection control", "infection"]},
]


class Command(BaseCommand):
    help = "Generate concept-graph edges from chunk text and write sample JSON."

    def add_arguments(self, parser):
        parser.add_argument("--min-cooccur", type=int, default=3)

    def handle(self, *args, **options):
        min_cooccur = options["min_cooccur"]
        out_dir = Path(__file__).resolve().parents[2] / "data" / "generated"
        out_dir.mkdir(parents=True, exist_ok=True)

        mentions = []
        chunk_concepts: dict[int, set[int]] = defaultdict(set)
        chunks = list(
            Chunk.objects.select_related("document").values(
                "id",
                "document_id",
                "document__source_type",
                "page_start",
                "page_end",
                "content",
            )
        )
        for chunk in chunks:
            text = chunk["content"].lower()
            for concept in CONCEPTS:
                if any(phrase in text for phrase in concept["phrases"]):
                    mentions.append(
                        {
                            "chunk_id": chunk["id"],
                            "concept_id": concept["id"],
                            "concept": concept["name"],
                            "source_type": chunk["document__source_type"],
                            "page_start": chunk["page_start"],
                            "page_end": chunk["page_end"],
                        }
                    )
                    chunk_concepts[chunk["id"]].add(concept["id"])

        pair_counts: dict[tuple[int, int], int] = defaultdict(int)
        for concept_ids in chunk_concepts.values():
            ordered = sorted(concept_ids)
            for i, left in enumerate(ordered):
                for right in ordered[i + 1 :]:
                    pair_counts[(left, right)] += 1

        names = {c["id"]: c["name"] for c in CONCEPTS}
        related = [
            {
                "concept_a": names[a],
                "concept_b": names[b],
                "cooccur": n,
            }
            for (a, b), n in sorted(pair_counts.items(), key=lambda item: -item[1])
            if n >= min_cooccur
        ]

        summary = {
            "chunks_scanned": len(chunks),
            "concepts": len(CONCEPTS),
            "mention_edges": len(mentions),
            "related_edges": len(related),
            "min_cooccur": min_cooccur,
            "generation": "keyword phrase match on chunk text; co-occurrence >= min_cooccur",
        }
        (out_dir / "graph_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        (out_dir / "mentions_sample.json").write_text(
            json.dumps(mentions[:25], indent=2), encoding="utf-8"
        )
        (out_dir / "related_to.json").write_text(json.dumps(related, indent=2), encoding="utf-8")
        (out_dir / "concepts.json").write_text(
            json.dumps(
                [{"id": c["id"], "name": c["name"], "phrases": c["phrases"]} for c in CONCEPTS],
                indent=2,
            ),
            encoding="utf-8",
        )

        # Chunk attribute sample: metadata plus a short excerpt, not the full book text.
        sample_chunks = []
        for chunk in chunks[:8]:
            excerpt = " ".join(chunk["content"].split())[:180]
            sample_chunks.append(
                {
                    "chunk_id": chunk["id"],
                    "document_id": chunk["document_id"],
                    "source_type": chunk["document__source_type"],
                    "page_start": chunk["page_start"],
                    "page_end": chunk["page_end"],
                    "excerpt": excerpt,
                }
            )
        (out_dir / "chunk_sample.json").write_text(
            json.dumps(sample_chunks, indent=2), encoding="utf-8"
        )

        self.stdout.write(self.style.SUCCESS(json.dumps(summary)))
