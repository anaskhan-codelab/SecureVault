"""Create one fictional portfolio without resetting any existing account."""

import secrets, uuid, io
from datetime import timedelta
from django.conf import settings
from django.db import transaction
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from PIL import Image, ImageDraw
from vault.models import User
from vault.accounts import create_profile
from vault.lending import submit, transition, pay
from vault.audit import record


class Command(BaseCommand):
    def add_arguments(self, p):
        p.add_argument("--customers", type=int, default=2)

    @transaction.atomic
    def handle(self, **opt):
        count = opt["customers"]
        if not 2 <= count <= 500:
            raise CommandError("Use 2 to 500 customers")
        if settings.MODE == "hosted" and count > 2:
            raise CommandError("Use the small demo on hosted accounts")
        credentials = []

        def make(name, role, interactive=True):
            if User.objects.filter(username=name).exists():
                raise CommandError("Seed only into a clean sample namespace.")
            pwd = secrets.token_urlsafe(18) if interactive else None
            user = User.objects.create_user(name, password=pwd, role=role)
            if interactive:
                credentials.append(name + "  " + pwd)
            record(None, "seed.account", [user])
            return user

        officers = [make("officer1", "officer"), make("officer2", "officer")]
        make("auditor", "auditor")
        make("it1", "it")
        make("it2", "it")
        image = Image.new("RGB", (420, 140), "#e6f0ff")
        ImageDraw.Draw(image).text(
            (30, 55), "DEMO ONLY   /   Fictional income record", fill="#17325e"
        )
        buf = io.BytesIO()
        image.save(buf, "PNG")
        for i in range(count):
            u = make("customer" + str(i + 1), "customer", i < 2)
            officer = officers[i % 2]
            create_profile(
                u,
                {"name": f"Demo member {i + 1}", "identity": f"TEST-{i + 1:06d}"},
                officer,
            )
            if i >= 2:
                continue
            for index, state in enumerate(
                ["closed", "overdue", "rejected", "review", "approved", "pending"]
            ):
                cents = [240000, 180000, 320000, 150000, 1200000, 360000][index]
                d = dict(
                    amount=cents,
                    months=6,
                    income=4200000,
                    employment="Shopkeeper",
                    purpose=[
                        "Tools",
                        "Inventory",
                        "Supplies",
                        "Market stall",
                        "Workshop equipment",
                        "Packaging",
                    ][index],
                )
                a = submit(u, d, uuid.uuid4(), buf.getvalue())
                when = timezone.now() - timedelta(days=[200, 70, 9, 5, 2, 0][index])
                a.submitted = when - timedelta(hours=6)
                a.save()
                if state == "pending":
                    continue
                transition(officer, a.pk, "review")
                if state == "review":
                    continue
                result = "rejected" if state == "rejected" else "approved"
                transition(
                    officer,
                    a.pk,
                    result,
                    "Income record incomplete"
                    if result == "rejected"
                    else "Fictional affordability check passed",
                    when,
                )
                if state == "closed":
                    pay(officer, a.pk, cents, uuid.uuid4())
                elif state == "approved":
                    pay(officer, a.pk, 200000, uuid.uuid4())
        self.stdout.write(
            "Private one-time display. Store in a password manager before closing.\n"
            + "\n".join(credentials)
        )
