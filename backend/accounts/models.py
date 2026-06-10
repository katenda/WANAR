import secrets

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models


class LearnerManager(BaseUserManager):
    def _create_user(self, phone: str, password: str | None, **extra_fields):
        if not phone:
            raise ValueError("Phone must be set")
        learner = self.model(phone=phone, **extra_fields)
        learner.set_password(password)
        learner.save(using=self._db)
        LearnerToken.objects.create(learner=learner)
        return learner

    def create_learner(self, phone: str, password: str, *, display_name: str = ""):
        return self._create_user(phone, password, display_name=display_name.strip())

    def create_superuser(self, phone, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self._create_user(phone, password, **extra_fields)


class Learner(AbstractBaseUser, PermissionsMixin):
    phone = models.CharField(max_length=20, unique=True)
    display_name = models.CharField(max_length=100, blank=True)
    onboarding_completed = models.BooleanField(default=False)
    active_module = models.ForeignKey(
        "LearningModule",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="active_learners",
    )
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(auto_now_add=True)

    objects = LearnerManager()

    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS: list[str] = []

    class Meta:
        ordering = ["-date_joined"]

    def __str__(self):
        return self.display_name or self.phone


class LearnerToken(models.Model):
    learner = models.OneToOneField(
        Learner,
        on_delete=models.CASCADE,
        related_name="auth_token",
    )
    key = models.CharField(max_length=64, unique=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.key:
            self.key = secrets.token_hex(32)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"token:{self.learner_id}"


class LearningModule(models.Model):
    class SourceType(models.TextChoices):
        FUNDAMENTALS = "fundamentals", "Fundamentals of Caregiving"
        MENTAL_HEALTH = "mental_health", "Mental Health Level 1"
        DEMENTIA = "dementia", "Dementia Level 1"

    source_type = models.CharField(max_length=32, choices=SourceType.choices)
    order = models.PositiveIntegerField()
    title = models.CharField(max_length=255)
    summary = models.TextField()
    objectives = models.JSONField(default=list)
    teach_notes = models.TextField(
        blank=True,
        help_text="Instructor notes injected into the tutor prompt for this lesson.",
    )
    suggested_questions = models.JSONField(default=list)
    quiz_questions = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order"]
        constraints = [
            models.UniqueConstraint(fields=["order"], name="unique_module_order"),
        ]

    def __str__(self):
        return f"{self.order}. {self.title}"


class LearnerModuleProgress(models.Model):
    class Status(models.TextChoices):
        NOT_STARTED = "not_started", "Not started"
        IN_PROGRESS = "in_progress", "In progress"
        COMPLETED = "completed", "Completed"

    learner = models.ForeignKey(
        Learner,
        on_delete=models.CASCADE,
        related_name="module_progress",
    )
    module = models.ForeignKey(
        LearningModule,
        on_delete=models.CASCADE,
        related_name="learner_progress",
    )
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.NOT_STARTED,
    )
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["learner", "module"],
                name="unique_learner_module_progress",
            ),
        ]

    def __str__(self):
        return f"{self.learner} · {self.module.title} · {self.status}"


class QuizAttempt(models.Model):
    learner = models.ForeignKey(
        Learner,
        on_delete=models.CASCADE,
        related_name="quiz_attempts",
    )
    module = models.ForeignKey(
        LearningModule,
        on_delete=models.CASCADE,
        related_name="quiz_attempts",
    )
    score = models.PositiveIntegerField()
    total = models.PositiveIntegerField()
    answers = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.learner} · {self.module.title} · {self.score}/{self.total}"
