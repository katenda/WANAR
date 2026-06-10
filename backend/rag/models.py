from django.db import models


class Document(models.Model):
    class SourceType(models.TextChoices):
        FUNDAMENTALS = "fundamentals", "Fundamentals of Caregiving"
        MENTAL_HEALTH = "mental_health", "Mental Health Level 1"
        DEMENTIA = "dementia", "Dementia Level 1"
        OTHER = "other", "Other"

    title = models.CharField(max_length=255)
    filename = models.CharField(max_length=255, unique=True)
    source_type = models.CharField(
        max_length=32,
        choices=SourceType.choices,
        default=SourceType.OTHER,
    )
    file_hash = models.CharField(max_length=64, blank=True, db_index=True)
    page_count = models.PositiveIntegerField(default=0)
    ingested_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return self.title


class Chunk(models.Model):
    """Text chunks in SQLite; embeddings live in Chroma."""

    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name="chunks",
    )
    content = models.TextField()
    page_start = models.PositiveIntegerField()
    page_end = models.PositiveIntegerField()
    section_title = models.CharField(max_length=512, blank=True)
    chunk_index = models.PositiveIntegerField()
    token_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["document", "chunk_index"]
        constraints = [
            models.UniqueConstraint(
                fields=["document", "chunk_index"],
                name="unique_chunk_per_document",
            ),
        ]

    def __str__(self):
        return f"{self.document.title} · chunk {self.chunk_index} (p.{self.page_start})"

    @property
    def chroma_id(self) -> str:
        return f"{self.document_id}_{self.chunk_index}"


class EmbeddingCache(models.Model):
    """Cache Gemini embeddings by text hash to save API quota on re-ingest."""

    content_hash = models.CharField(max_length=64, unique=True, db_index=True)
    embedding = models.JSONField()
    model_name = models.CharField(max_length=128)
    dimensions = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.content_hash[:12]


class ChatSession(models.Model):
    learner = models.ForeignKey(
        "accounts.Learner",
        on_delete=models.CASCADE,
        related_name="chat_sessions",
        null=True,
        blank=True,
    )
    title = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return self.title or f"Session {self.pk}"


class QueryLog(models.Model):
    class Endpoint(models.TextChoices):
        SEARCH = "search", "Search"
        CHAT = "chat", "Chat"
        EVAL = "eval", "Eval"

    learner = models.ForeignKey(
        "accounts.Learner",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="query_logs",
    )
    query = models.TextField()
    endpoint = models.CharField(max_length=16, choices=Endpoint.choices)
    source_type = models.CharField(max_length=32, blank=True)
    top_k = models.PositiveIntegerField(default=5)
    grounded = models.BooleanField(null=True, blank=True)
    retrieved_count = models.PositiveIntegerField(default=0)
    top_score = models.FloatField(null=True, blank=True)
    results = models.JSONField(default=list, blank=True)
    latency_ms = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.endpoint}: {self.query[:60]}"


class ChatMessage(models.Model):
    class Role(models.TextChoices):
        USER = "user", "User"
        ASSISTANT = "assistant", "Assistant"

    session = models.ForeignKey(
        ChatSession,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    role = models.CharField(max_length=16, choices=Role.choices)
    content = models.TextField()
    sources = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.role}: {self.content[:50]}"
