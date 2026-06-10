from django.core.management.base import BaseCommand

from rag.services.eval import run_evaluation


class Command(BaseCommand):
    help = "Run retrieval evaluation set and report pass rate (target ≥80%)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--top-k",
            type=int,
            default=None,
            help="Override RAG_TOP_K for evaluation",
        )
        parser.add_argument(
            "--show-failures",
            action="store_true",
            help="Print failed questions only",
        )

    def handle(self, *args, **options):
        report = run_evaluation(top_k=options["top_k"])
        pct = report["pass_rate"] * 100

        self.stdout.write(
            self.style.NOTICE(
                f"Eval: {report['passed']}/{report['total']} passed ({pct:.1f}%) "
                f"— target {report['target']*100:.0f}%"
            )
        )

        for item in report["results"]:
            if options["show_failures"] and item["passed"]:
                continue
            style = self.style.SUCCESS if item["passed"] else self.style.ERROR
            mark = "PASS" if item["passed"] else "FAIL"
            self.stdout.write(style(f"  [{mark}] {item['id']}: {item['reason']}"))

        if report["meets_target"]:
            self.stdout.write(self.style.SUCCESS("\nMeets ≥80% retrieval target."))
        else:
            self.stdout.write(self.style.WARNING("\nBelow 80% target — tune RAG_MIN_SCORE or eval expectations."))
