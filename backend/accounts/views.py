from django.contrib.auth import authenticate
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .authentication import LearnerTokenAuthentication
from .models import Learner, LearnerToken, LearningModule
from .models import QuizAttempt
from .services.learning import (
    complete_module,
    complete_onboarding,
    get_learning_path,
    start_module,
)
from .services.quiz import grade_quiz, quiz_for_module
from .services.phone import format_phone_display, validate_phone


def _learner_payload(learner: Learner) -> dict:
    return {
        "id": learner.id,
        "phone": learner.phone,
        "phone_display": format_phone_display(learner.phone),
        "display_name": learner.display_name,
        "onboarding_completed": learner.onboarding_completed,
        "active_module_id": learner.active_module_id,
        "date_joined": learner.date_joined.isoformat(),
    }


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def register(request):
    phone_raw = (request.data.get("phone") or "").strip()
    password = request.data.get("password") or ""
    display_name = (request.data.get("display_name") or "").strip()

    try:
        phone = validate_phone(phone_raw)
    except ValueError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    if len(password) < 4:
        return Response(
            {"detail": "Password must be at least 4 characters."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if Learner.objects.filter(phone=phone).exists():
        return Response(
            {"detail": "An account with this phone number already exists."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    learner = Learner.objects.create_learner(
        phone,
        password,
        display_name=display_name,
    )
    token = learner.auth_token.key
    return Response(
        {
            "token": token,
            "learner": _learner_payload(learner),
            "message": "Welcome! Complete the short onboarding to start your study path.",
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def login(request):
    phone_raw = (request.data.get("phone") or "").strip()
    password = request.data.get("password") or ""

    try:
        phone = validate_phone(phone_raw)
    except ValueError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    learner = authenticate(request, username=phone, password=password)
    if not learner:
        return Response(
            {"detail": "Invalid phone number or password."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    token, _ = LearnerToken.objects.get_or_create(learner=learner)
    return Response({"token": token.key, "learner": _learner_payload(learner)})


@api_view(["GET"])
@authentication_classes([LearnerTokenAuthentication])
@permission_classes([IsAuthenticated])
def me(request):
    return Response({"learner": _learner_payload(request.user)})


@api_view(["POST"])
@authentication_classes([LearnerTokenAuthentication])
@permission_classes([IsAuthenticated])
def complete_onboarding_view(request):
    learner = complete_onboarding(request.user)
    return Response(
        {
            "learner": _learner_payload(learner),
            "learning_path": get_learning_path(learner),
        }
    )


@api_view(["GET"])
@authentication_classes([LearnerTokenAuthentication])
@permission_classes([IsAuthenticated])
def learning_path(request):
    return Response(get_learning_path(request.user))


@api_view(["POST"])
@authentication_classes([LearnerTokenAuthentication])
@permission_classes([IsAuthenticated])
def module_start(request, module_id: int):
    if not LearningModule.objects.filter(pk=module_id).exists():
        return Response({"detail": "Module not found."}, status=status.HTTP_404_NOT_FOUND)
    start_module(request.user, module_id)
    return Response(get_learning_path(request.user))


@api_view(["POST"])
@authentication_classes([LearnerTokenAuthentication])
@permission_classes([IsAuthenticated])
def module_complete(request, module_id: int):
    if not LearningModule.objects.filter(pk=module_id).exists():
        return Response({"detail": "Module not found."}, status=status.HTTP_404_NOT_FOUND)
    complete_module(request.user, module_id)
    return Response(get_learning_path(request.user))


@api_view(["GET"])
@authentication_classes([LearnerTokenAuthentication])
@permission_classes([IsAuthenticated])
def module_quiz(request, module_id: int):
    try:
        module = LearningModule.objects.get(pk=module_id)
    except LearningModule.DoesNotExist:
        return Response({"detail": "Module not found."}, status=status.HTTP_404_NOT_FOUND)
    return Response(
        {
            "module_id": module.id,
            "module_title": module.title,
            "questions": quiz_for_module(module),
            "question_count": len(module.quiz_questions),
        }
    )


@api_view(["POST"])
@authentication_classes([LearnerTokenAuthentication])
@permission_classes([IsAuthenticated])
def module_quiz_submit(request, module_id: int):
    try:
        module = LearningModule.objects.get(pk=module_id)
    except LearningModule.DoesNotExist:
        return Response({"detail": "Module not found."}, status=status.HTTP_404_NOT_FOUND)

    answers = request.data.get("answers")
    if not isinstance(answers, list):
        return Response(
            {"detail": "answers must be a list of selected option indices."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        answers = [int(a) for a in answers]
        result = grade_quiz(module, answers)
    except (ValueError, TypeError) as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    QuizAttempt.objects.create(
        learner=request.user,
        module=module,
        score=result["score"],
        total=result["total"],
        answers=answers,
    )

    return Response(
        {
            **result,
            "learning_path": get_learning_path(request.user),
        }
    )
