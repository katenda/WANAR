from accounts.models import LearningModule, QuizAttempt


def quiz_for_module(module: LearningModule) -> list[dict]:
    """Return questions without correct answers or explanations."""
    return [
        {
            "id": q["id"],
            "question": q["question"],
            "options": q["options"],
        }
        for q in module.quiz_questions
    ]


def grade_quiz(module: LearningModule, answers: list[int]) -> dict:
    questions = module.quiz_questions
    if not questions:
        return {"score": 0, "total": 0, "results": [], "passed": False}

    if len(answers) != len(questions):
        raise ValueError(f"Expected {len(questions)} answers, got {len(answers)}.")

    results = []
    score = 0
    for q, selected in zip(questions, answers, strict=True):
        correct = q["correct_index"]
        is_correct = selected == correct
        if is_correct:
            score += 1
        results.append(
            {
                "id": q["id"],
                "correct": is_correct,
                "selected_index": selected,
                "correct_index": correct,
                "explanation": q.get("explanation", ""),
            }
        )

    total = len(questions)
    passed = score >= max(1, (total * 2) // 3)  # ~67% to pass
    return {
        "score": score,
        "total": total,
        "percent": round(100 * score / total),
        "passed": passed,
        "results": results,
    }


def best_quiz_scores(learner) -> dict[int, dict]:
    """module_id -> {score, total, percent, passed}"""
    attempts = (
        QuizAttempt.objects.filter(learner=learner)
        .select_related("module")
        .order_by("module_id", "-score", "-created_at")
    )
    best: dict[int, dict] = {}
    for attempt in attempts:
        if attempt.module_id in best:
            continue
        percent = round(100 * attempt.score / attempt.total) if attempt.total else 0
        passed = attempt.score >= max(1, (attempt.total * 2) // 3)
        best[attempt.module_id] = {
            "score": attempt.score,
            "total": attempt.total,
            "percent": percent,
            "passed": passed,
        }
    return best
