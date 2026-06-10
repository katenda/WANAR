from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Learner, LearnerModuleProgress, LearnerToken, LearningModule, QuizAttempt


@admin.register(Learner)
class LearnerAdmin(UserAdmin):
    list_display = ("phone", "display_name", "onboarding_completed", "date_joined", "is_active")
    list_filter = ("onboarding_completed", "is_active")
    search_fields = ("phone", "display_name")
    ordering = ("-date_joined",)
    fieldsets = (
        (None, {"fields": ("phone", "password", "display_name")}),
        ("Learning", {"fields": ("onboarding_completed", "active_module")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("phone", "display_name", "password1", "password2"),
            },
        ),
    )


@admin.register(LearningModule)
class LearningModuleAdmin(admin.ModelAdmin):
    list_display = ("order", "title", "source_type")
    list_filter = ("source_type",)
    ordering = ("order",)


@admin.register(LearnerModuleProgress)
class LearnerModuleProgressAdmin(admin.ModelAdmin):
    list_display = ("learner", "module", "status", "completed_at")
    list_filter = ("status",)


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ("learner", "module", "score", "total", "created_at")
    list_filter = ("module",)


admin.site.register(LearnerToken)
