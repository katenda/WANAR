# Exercise 1 — chars-per-token (run from backend/: python ../docs/databases/citation-creation/ex1_chars_per_token.py)
import os, django, tiktoken
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()
from rag.models import Chunk
enc = tiktoken.get_encoding("cl100k_base")
ratios = [len(t) / max(len(enc.encode(t)), 1) for t in Chunk.objects.values_list("content", flat=True)]
mean = sum(ratios) / len(ratios)
print(f"n={len(ratios)} mean_chars_per_token={mean:.4f} heuristic=4.0")
print("length/4 OVER-estimates tokens" if mean > 4 else "length/4 UNDER-estimates tokens")
