from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

from .models import Learner, LearnerToken


class LearnerTokenAuthentication(BaseAuthentication):
    keyword = "Bearer"

    def authenticate(self, request):
        auth = request.META.get("HTTP_AUTHORIZATION", "")
        if not auth.startswith(f"{self.keyword} "):
            return None
        key = auth[len(self.keyword) + 1 :].strip()
        if not key:
            return None
        try:
            token = LearnerToken.objects.select_related("learner").get(key=key)
        except LearnerToken.DoesNotExist as exc:
            raise AuthenticationFailed("Invalid token.") from exc
        if not token.learner.is_active:
            raise AuthenticationFailed("Account disabled.")
        return (token.learner, token)

    def authenticate_header(self, request):
        return self.keyword
