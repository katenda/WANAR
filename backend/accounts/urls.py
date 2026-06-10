from django.urls import path

from . import views

urlpatterns = [
    path("auth/register/", views.register, name="register"),
    path("auth/login/", views.login, name="login"),
    path("auth/me/", views.me, name="me"),
    path("auth/onboarding/complete/", views.complete_onboarding_view, name="onboarding-complete"),
    path("learning/path/", views.learning_path, name="learning-path"),
    path("learning/modules/<int:module_id>/start/", views.module_start, name="module-start"),
    path("learning/modules/<int:module_id>/complete/", views.module_complete, name="module-complete"),
    path("learning/modules/<int:module_id>/quiz/", views.module_quiz, name="module-quiz"),
    path("learning/modules/<int:module_id>/quiz/submit/", views.module_quiz_submit, name="module-quiz-submit"),
]
