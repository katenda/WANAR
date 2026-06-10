from django.db import transaction
from django.utils import timezone

from accounts.models import Learner, LearnerModuleProgress, LearningModule
from accounts.services.quiz import best_quiz_scores


def ensure_progress_rows(learner: Learner) -> None:
    existing = set(
        learner.module_progress.values_list("module_id", flat=True)
    )
    missing = LearningModule.objects.exclude(id__in=existing)
    LearnerModuleProgress.objects.bulk_create(
        [
            LearnerModuleProgress(learner=learner, module=module)
            for module in missing
        ]
    )


def get_learning_path(learner: Learner) -> dict:
    ensure_progress_rows(learner)
    modules = LearningModule.objects.all()
    progress_map = {
        p.module_id: p
        for p in learner.module_progress.select_related("module")
    }

    quiz_best = best_quiz_scores(learner)
    module_rows = []
    completed = 0
    for module in modules:
        prog = progress_map[module.id]
        if prog.status == LearnerModuleProgress.Status.COMPLETED:
            completed += 1
        best = quiz_best.get(module.id)
        module_rows.append(
            {
                "id": module.id,
                "order": module.order,
                "title": module.title,
                "summary": module.summary,
                "source_type": module.source_type,
                "source_type_label": module.get_source_type_display(),
                "objectives": module.objectives,
                "suggested_questions": module.suggested_questions,
                "quiz_count": len(module.quiz_questions),
                "quiz_best": best,
                "status": prog.status,
                "started_at": prog.started_at.isoformat() if prog.started_at else None,
                "completed_at": prog.completed_at.isoformat() if prog.completed_at else None,
                "is_active": learner.active_module_id == module.id,
            }
        )

    next_module = _next_module(learner, modules, progress_map)
    return {
        "total_modules": len(module_rows),
        "completed_modules": completed,
        "percent_complete": round(100 * completed / len(module_rows)) if module_rows else 0,
        "active_module_id": learner.active_module_id,
        "next_module_id": next_module.id if next_module else None,
        "modules": module_rows,
    }


def _next_module(learner, modules, progress_map):
    if learner.active_module_id:
        active = progress_map.get(learner.active_module_id)
        if active and active.status != LearnerModuleProgress.Status.COMPLETED:
            return active.module
    for module in modules:
        prog = progress_map[module.id]
        if prog.status != LearnerModuleProgress.Status.COMPLETED:
            return module
    return None


@transaction.atomic
def start_module(learner: Learner, module_id: int) -> LearnerModuleProgress:
    ensure_progress_rows(learner)
    module = LearningModule.objects.get(pk=module_id)
    prog, _ = LearnerModuleProgress.objects.get_or_create(
        learner=learner,
        module=module,
    )
    now = timezone.now()
    if prog.status == LearnerModuleProgress.Status.NOT_STARTED:
        prog.status = LearnerModuleProgress.Status.IN_PROGRESS
        prog.started_at = now
        prog.save(update_fields=["status", "started_at"])
    learner.active_module = module
    learner.save(update_fields=["active_module"])
    return prog


@transaction.atomic
def complete_module(learner: Learner, module_id: int) -> LearnerModuleProgress:
    ensure_progress_rows(learner)
    prog = LearnerModuleProgress.objects.select_related("module").get(
        learner=learner,
        module_id=module_id,
    )
    now = timezone.now()
    if prog.status != LearnerModuleProgress.Status.COMPLETED:
        prog.status = LearnerModuleProgress.Status.COMPLETED
        if not prog.started_at:
            prog.started_at = now
        prog.completed_at = now
        prog.save(update_fields=["status", "started_at", "completed_at"])

    next_mod = LearningModule.objects.filter(order__gt=prog.module.order).order_by("order").first()
    if next_mod:
        learner.active_module = next_mod
        next_prog, _ = LearnerModuleProgress.objects.get_or_create(
            learner=learner,
            module=next_mod,
        )
        if next_prog.status == LearnerModuleProgress.Status.NOT_STARTED:
            next_prog.status = LearnerModuleProgress.Status.IN_PROGRESS
            next_prog.started_at = now
            next_prog.save(update_fields=["status", "started_at"])
    else:
        learner.active_module = None
    learner.save(update_fields=["active_module"])
    return prog


def complete_onboarding(learner: Learner) -> Learner:
    ensure_progress_rows(learner)
    learner.onboarding_completed = True
    if not learner.active_module_id:
        first = LearningModule.objects.order_by("order").first()
        if first:
            start_module(learner, first.id)
    learner.save(update_fields=["onboarding_completed"])
    return learner


def get_tutor_context(learner: Learner) -> str:
    ensure_progress_rows(learner)
    path = get_learning_path(learner)
    name = learner.display_name or "student"
    active = None
    if learner.active_module_id:
        active = LearningModule.objects.filter(pk=learner.active_module_id).first()

    lines = [
        f"You are personally guiding {name} through Washington State caregiver certification.",
        f"Overall progress: {path['completed_modules']}/{path['total_modules']} lessons complete.",
    ]
    if active:
        lines.extend(
            [
                f"Current lesson: {active.title} ({active.get_source_type_display()}).",
                f"Lesson goals: {', '.join(active.objectives)}.",
                active.teach_notes or (
                    "Teach step-by-step. Use simple language. Give a real-world example when helpful."
                ),
                "After each answer: confirm understanding, offer one practice question from this lesson, "
                "and encourage them to mark the lesson complete when ready.",
            ]
        )
    else:
        lines.append(
            "All lessons complete — help with exam review and weak areas. Celebrate their progress!"
        )
    return "\n".join(lines)
