"""Check a seeded, recovered installation in a new process, without printing customer fields."""

import sys, os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "vault.settings")
import django

django.setup()
from vault import audit, lending
from vault.models import Application, Document, Profile, Device
from vault.crypto import unseal
from django.conf import settings
from django.db import transaction

with transaction.atomic():
    for p in Profile.objects.all():
        lending.identity(p)
    for a in Application.objects.all():
        lending.details(a)
        lending.validate(a)
        if a.state == "approved":
            lending.statement(a)
    for d in Document.objects.all():
        lending.document_data(d)
    for d in Device.objects.all():
        unseal(f"device:{d.user_id}", d.secret)
    print(
        "Readable profiles",
        Profile.objects.count(),
        "applications",
        Application.objects.count(),
        "documents",
        Document.objects.count(),
        "events",
        audit.verify_chain(),
    )
    audit.record(None, "operator.restore_check", Application.objects.all())
    data = (settings.HOME / "vault.sqlite3").read_bytes()
    if any(
        marker in data
        for marker in [
            b"TEST-000001",
            b"Shopkeeper",
            b"Workshop equipment",
            b"Fictional affordability",
            b"Demo member",
        ]
    ):
        raise ValueError("Seed markers found")
    print("No sample plaintext markers in SQLite")
