from django.contrib.auth.backends import ModelBackend

from .models import Learner


class LearnerAuthBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        if username is None:
            username = kwargs.get("phone")
        if username is None or password is None:
            return None
        try:
            learner = Learner.objects.get(phone=username)
        except Learner.DoesNotExist:
            return None
        if learner.check_password(password) and self.user_can_authenticate(learner):
            return learner
        return None

    def get_user(self, user_id):
        try:
            return Learner.objects.get(pk=user_id)
        except Learner.DoesNotExist:
            return None
