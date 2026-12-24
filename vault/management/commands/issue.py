from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from vault.accounts import ticket
from vault.models import User
from vault.audit import record


class Command(BaseCommand):
    help = "Issue a customer invitation or a verified in-person password reset"

    def add_arguments(self, p):
        p.add_argument("--reset")
        p.add_argument("--identity-verified", action="store_true")

    @transaction.atomic
    def handle(self, **opt):
        u = None
        if opt["reset"]:
            if not opt["identity_verified"]:
                raise CommandError("Verify identity in person first")
            u = User.objects.get(username=opt["reset"], is_active=True)
            record(None, "operator.reset_ticket", [u])
        else:
            record(None, "operator.invitation")
        self.stdout.write(ticket(u))
