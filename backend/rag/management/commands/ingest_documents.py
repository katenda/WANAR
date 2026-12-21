from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from rag.services.chroma_store import drop_orphan_vectors
from rag.services.embeddings import EmbeddingError, QuotaExhaustedError
from rag.services.ingest import ingest_pdf


class Command(BaseCommand):
    help = "Ingest PDF curriculum documents: extract, chunk, embed, store in SQLite + Chroma."

    def add_arguments(self, parser):
        parser.add_argument(
            "path",
            nargs="?",
            type=str,
            default=str(settings.DOCUMENTS_DIR),
            help="Directory or single PDF file to ingest",
        )
        parser.add_argument(
            "--file",
            type=str,
            help="Ingest only this filename within the directory",
        )
        parser.add_argument(
            "--force",
            action="store_true",
            help="Re-ingest even if file hash is unchanged",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Parse and chunk only; do not call Gemini or write to DB",
        )

    def handle(self, *args, **options):
        target = Path(options["path"]).resolve()
        force = options["force"]
        dry_run = options["dry_run"]

        if target.is_file():
            pdf_files = [target]
        elif target.is_dir():
            pdf_files = sorted(target.glob("*.pdf"))
            if options["file"]:
                pdf_files = [p for p in pdf_files if p.name == options["file"]]
        else:
            raise CommandError(f"Path not found: {target}")

        if not pdf_files:
            raise CommandError(f"No PDF files found at {target}")

        self.stdout.write(
            self.style.NOTICE(
                f"Ingesting {len(pdf_files)} PDF(s) "
                f"(dry_run={dry_run}, force={force})"
            )
        )

        for pdf_path in pdf_files:
            self.stdout.write(f"\n→ {pdf_path.name}")
            try:
                result = ingest_pdf(pdf_path, force=force, dry_run=dry_run)
            except QuotaExhaustedError as exc:
                raise CommandError(str(exc)) from exc
            except EmbeddingError as exc:
                raise CommandError(str(exc)) from exc
            except FileNotFoundError as exc:
                raise CommandError(str(exc)) from exc

            if result.get("skipped"):
                synced = result.get("source_type_synced")
                if synced:
                    self.stdout.write(
                        self.style.SUCCESS(f"  synced source_type ({synced} vectors)")
                    )
                else:
                    self.stdout.write(self.style.WARNING("  skipped (unchanged)"))
                continue

            self.stdout.write(
                f"  pages: {result['pages_with_text']}/{result['page_count']} "
                f"· chunks: {result['chunks']}"
            )
            if result.get("embeddings_cached") is not None:
                self.stdout.write(
                    f"  embeddings: {result.get('embeddings_cached', 0)} cached, "
                    f"{result.get('embeddings_fetched', 0)} from API"
                )
            if not dry_run:
                self.stdout.write(
                    self.style.SUCCESS(
                        f"  stored document_id={result.get('document_id')}"
                    )
                )

        if not dry_run:
            removed = drop_orphan_vectors()
            if removed:
                self.stdout.write(
                    self.style.WARNING(f"Removed {removed} stale vector(s) with no matching chunk.")
                )

        self.stdout.write(self.style.SUCCESS("\nDone."))
