from django.contrib import admin

from .models import ChatMessage, ChatSession, Chunk, Document, EmbeddingCache, QueryLog


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "filename", "source_type", "page_count", "ingested_at")
    list_filter = ("source_type",)
    search_fields = ("title", "filename")


@admin.register(Chunk)
class ChunkAdmin(admin.ModelAdmin):
    list_display = ("document", "chunk_index", "page_start", "page_end", "token_count")
    list_filter = ("document",)
    search_fields = ("content", "section_title")
    raw_id_fields = ("document",)


class ChatMessageInline(admin.TabularInline):
    model = ChatMessage
    extra = 0
    readonly_fields = ("role", "content", "sources", "created_at")


@admin.register(EmbeddingCache)
class EmbeddingCacheAdmin(admin.ModelAdmin):
    list_display = ("content_hash", "model_name", "dimensions", "created_at")
    search_fields = ("content_hash",)


@admin.register(QueryLog)
class QueryLogAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "endpoint",
        "query_preview",
        "grounded",
        "retrieved_count",
        "top_score",
        "latency_ms",
        "created_at",
    )
    list_filter = ("endpoint", "grounded", "source_type")
    search_fields = ("query",)
    readonly_fields = ("results", "created_at")

    @admin.display(description="Query")
    def query_preview(self, obj):
        return obj.query[:80]


@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "created_at", "updated_at")
    inlines = [ChatMessageInline]
