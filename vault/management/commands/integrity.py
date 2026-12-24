from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from django.db import transaction
from vault import audit
from vault.guard import Untrusted


class Command(BaseCommand):
    def add_arguments(self, p):
        p.add_argument("--checkpoint", action="store_true")
        p.add_argument("--against", type=Path)

    @transaction.atomic
    def handle(self, **o):
        try:
            n = audit.verify_chain(o["against"])
        except Untrusted:
            raise CommandError("Audit mismatch. Preserve evidence and investigate.")
        audit.record(None, "operator.verified")
        if o["checkpoint"]:
            temp = settings.HOME / "next-checkpoint"
            temp.write_bytes(audit.anchor())
            temp.replace(settings.HOME / "checkpoint")
        self.stdout.write(f"Verified {n} events before this check.")
