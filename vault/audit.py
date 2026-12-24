"""Authenticated ordered events. Serialize with SQLite BEGIN IMMEDIATE."""

import hashlib, hmac, json, re
from django.conf import settings
from django.db import transaction
from .crypto import canonical
from .models import Event, EventItem
from .guard import Untrusted


def mac(data):
    key = (settings.KEYS / "audit").read_bytes()
    if len(key) != 32:
        raise Untrusted
    return hmac.new(key, canonical(data), hashlib.sha256).hexdigest()


def tag(e, refs):
    return mac(
        [
            "event-v1",
            e.pk,
            e.previous,
            e.stamp.isoformat(),
            e.who,
            e.action,
            e.outcome,
            sorted(refs),
        ]
    )


@transaction.atomic
def record(user, action, objects=(), outcome="ok"):
    refs = {o if isinstance(o, str) else f"{type(o).__name__}:{o.pk}" for o in objects}
    if any(
        not re.fullmatch(r"[A-Za-z0-9_.:-]{1,64}", s) for s in [action, outcome, *refs]
    ):
        raise ValueError("Unsafe event")
    prev = Event.objects.order_by("-id").first()
    e = Event(
        id=prev.id + 1 if prev else 1,
        previous=prev.mac if prev else "0" * 64,
        who=getattr(user, "pk", None),
        action=action,
        outcome=outcome,
    )
    e.mac = tag(e, refs)
    e.save(force_insert=True)
    EventItem.objects.bulk_create([EventItem(event=e, ref=ref) for ref in refs])
    return e


def anchor():
    e = Event.objects.order_by("-id").first()
    data = [e.id, e.mac] if e else [0, "0" * 64]
    return canonical([data, mac(["checkpoint", data])])


@transaction.atomic
def verify_chain(checkpoint=None):
    expected = "0" * 64
    sequence = 0
    for e in (
        Event.objects.order_by("pk").prefetch_related("items").iterator(chunk_size=250)
    ):
        sequence += 1
        if (
            e.pk != sequence
            or e.previous != expected
            or not hmac.compare_digest(e.mac, tag(e, [i.ref for i in e.items.all()]))
        ):
            raise Untrusted
        expected = e.mac
    file = checkpoint or settings.HOME / "checkpoint"
    if file.exists() or checkpoint:
        try:
            data, signature = json.loads(file.read_bytes())
            if not hmac.compare_digest(mac(["checkpoint", data]), signature):
                raise Untrusted
            if (
                data != [0, "0" * 64]
                and not Event.objects.filter(pk=data[0], mac=data[1]).exists()
            ):
                raise Untrusted
        except (ValueError, IndexError, TypeError, OSError) as exc:
            raise Untrusted from exc
    return sequence
