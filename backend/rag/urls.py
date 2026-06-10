from django.urls import path

from . import views

urlpatterns = [
    path("health/", views.health, name="health"),
    path("knowledge-base/", views.knowledge_base, name="knowledge-base"),
    path("documents/", views.document_list, name="document-list"),
    path("documents/<int:document_id>/download/", views.document_download, name="document-download"),
    path("search/", views.search, name="search"),
    path("chat/", views.chat, name="chat"),
    path("chat/sessions/", views.chat_sessions, name="chat-sessions"),
    path("chat/sessions/new/", views.chat_session_create, name="chat-session-create"),
    path("chat/sessions/<int:session_id>/", views.chat_session_detail, name="chat-session-detail"),
]
