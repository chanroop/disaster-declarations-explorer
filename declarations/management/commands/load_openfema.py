from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from declarations.models import Declaration, LoadRun
from declarations.openfema import fetch_declarations, to_model_fields


class Command(BaseCommand):
    help = "Load FEMA disaster declarations from the public OpenFEMA API (full refresh)."

    def add_arguments(self, parser):
        parser.add_argument("--since", type=int, default=2000,
                            help="First declaration year to load (default 2000).")

    def handle(self, *args, **opts):
        run = LoadRun.objects.create()
        try:
            self.stdout.write(f"Fetching declarations since {opts['since']} from OpenFEMA...")
            rows = {r["id"]: r for r in fetch_declarations(opts["since"])}  # drop any duplicates
            objs = [Declaration(**to_model_fields(r)) for r in rows.values()]
            with transaction.atomic():  # swap old data for new in one step
                Declaration.objects.all().delete()
                Declaration.objects.bulk_create(objs, batch_size=2000)
        except Exception as exc:  # record the failure so it is visible in /api/health/
            run.error = str(exc)
            run.finished_at = timezone.now()
            run.save()
            raise CommandError(f"Load failed: {exc}") from exc
        run.rows_loaded = len(objs)
        run.succeeded = True
        run.finished_at = timezone.now()
        run.save()
        self.stdout.write(self.style.SUCCESS(f"Loaded {len(objs):,} rows."))
