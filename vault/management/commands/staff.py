"""Start staff onboarding offline. Two separate IT users approve activation."""

import re
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.conf import settings
from vault.models import User
from vault.audit import record


class Command(BaseCommand):
    def add_arguments(self, p):
        p.add_argument("username")
        p.add_argument("role", choices=["it", "auditor", "officer"])

    @transaction.atomic
    def handle(self, **o):
        name = o["username"]
        if (
            settings.MODE == "hosted"
            or not re.fullmatch("[a-z0-9_-]{3,32}", name)
            or User.objects.filter(username=name).exists()
        ):
            raise CommandError("Use a fresh lowercase account name in dev or lab.")
        u = User.objects.create_user(name, role=o["role"], is_active=False)
        record(None, "operator.created." + u.role, [u])
        self.stdout.write(
            "Disabled account created. Obtain two IT approvals, then issue an in-person password ticket."
        )
