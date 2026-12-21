import json
from dataclasses import dataclass
from pathlib import Path

from django.conf import settings

from .grounding import is_grounded
from .retrieval import retrieve


EVAL_PATH = Path(__file__).resolve().parent.parent / "data" / "eval_questions.json"


@dataclass
class EvalResult:
    question_id: str
    question: str
    passed: bool
    reason: str
    top_hit: dict | None


def load_eval_questions(path: Path | None = None) -> list[dict]:
    path = path or EVAL_PATH
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def _page_overlap(hit: dict, page_min: int | None, page_max: int | None) -> bool:
    if page_min is None or page_max is None:
        return True
    start = hit["page_start"]
    end = hit["page_end"]
    return start <= page_max and end >= page_min


def evaluate_question(item: dict, *, top_k: int | None = None) -> EvalResult:
    """Score one eval question.

    A curriculum question passes when any retrieved chunk matches the expected
    source_type and overlaps [page_min, page_max]. A question with
    expect_grounded=false passes only when retrieval returns nothing grounded.
    """
    question = item["question"]
    qid = item.get("id", question[:32])
    top_k = top_k or getattr(settings, "RAG_TOP_K", 5)

    if item.get("expect_grounded") is False:
        chunks = retrieve(question, top_k=top_k, source_type=None)
        passed = not is_grounded(chunks)
        return EvalResult(
            question_id=qid,
            question=question,
            passed=passed,
            reason="correctly ungrounded" if passed else "incorrectly grounded for out-of-corpus question",
            top_hit=chunks[0] if chunks else None,
        )

    source_type = item.get("source_type")
    chunks = retrieve(question, top_k=top_k, source_type=source_type)
    if not chunks:
        return EvalResult(
            question_id=qid,
            question=question,
            passed=False,
            reason="no chunks retrieved",
            top_hit=None,
        )

    page_min = item.get("page_min")
    page_max = item.get("page_max")
    for hit in chunks:
        type_ok = not source_type or hit["source_type"] == source_type
        page_ok = _page_overlap(hit, page_min, page_max)
        if type_ok and page_ok:
            return EvalResult(
                question_id=qid,
                question=question,
                passed=True,
                reason=f"hit {hit['document_title']} p.{hit['page_start']}-{hit['page_end']} (score={hit['score']})",
                top_hit=hit,
            )

    top = chunks[0]
    return EvalResult(
        question_id=qid,
        question=question,
        passed=False,
        reason=(
            f"top hit {top['document_title']} p.{top['page_start']}-{top['page_end']} "
            f"did not match expected source"
        ),
        top_hit=top,
    )


def run_evaluation(*, top_k: int | None = None, path: Path | None = None) -> dict:
    questions = load_eval_questions(path)
    results = [evaluate_question(q, top_k=top_k) for q in questions]
    passed = sum(1 for r in results if r.passed)
    total = len(results)
    return {
        "total": total,
        "passed": passed,
        "failed": total - passed,
        "pass_rate": round(passed / total, 4) if total else 0.0,
        "target": 0.8,
        "meets_target": (passed / total) >= 0.8 if total else False,
        "results": [
            {
                "id": r.question_id,
                "question": r.question,
                "passed": r.passed,
                "reason": r.reason,
            }
            for r in results
        ],
    }
