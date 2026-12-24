"""Separate masked evidence review from limited IT operations."""

import csv
from datetime import date, datetime, timezone, timedelta
from django.conf import settings
from django.http import HttpResponse
from django.db import connection
from django.db.models import Q
from django.contrib import messages
from django.shortcuts import redirect, render
from .models import Event, Policy, User, Role, Change, Profile
from .views import page, screen
from .guard import route, Invalid
from .audit import record, verify_chain
from .accounts import ticket


def events_for(r):
    q = Event.objects.order_by("-pk")
    if r.user.role == "it":
        q = q.filter(
            Q(outcome__in=["alert", "denied"])
            | Q(action__startswith="it.")
            | Q(action__startswith="login.")
        )
    for key, lookup in [("from", "stamp__date__gte"), ("to", "stamp__date__lte")]:
        if r.GET.get(key):
            try:
                q = q.filter(**{lookup: date.fromisoformat(r.GET[key])})
            except ValueError:
                raise Invalid("Choose a valid date.")
    if r.GET.get("action"):
        q = q.filter(action__icontains=r.GET["action"][:64])
    if r.GET.get("q"):
        value = r.GET["q"][:40]
        match = Q(action__icontains=value)
        if r.user.role == "auditor":
            match |= Q(items__ref__icontains=value)
        if value.isascii() and value.isdigit() and len(value) < 16:
            match |= Q(who=int(value))
        q = q.filter(match).distinct()
    return q


@route("it", "auditor")
def events(r):
    p = page(r, events_for(r))
    record(r.user, "events.search", p)
    return screen(r, "Activity log", events=p, security=True, filters=True, page=p)


def safe(value):
    s = str(value).replace("\r", " ").replace("\n", " ")
    return "'" + s if s.lstrip().startswith(("=", "+", "-", "@")) else s


@route("auditor", methods=("POST",))
def export(r):
    verify_chain()
    data = list(events_for(r).prefetch_related("items"))
    response = HttpResponse(
        content_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="activity.csv"'},
    )
    writer = csv.writer(response)
    writer.writerow(["Event", "UTC", "Actor", "Action", "Outcome", "Records"])
    for e in data:
        writer.writerow(
            [
                e.pk,
                e.stamp.isoformat(),
                e.who or "anonymous",
                safe(e.action),
                safe(e.outcome),
                safe(" ".join(i.ref for i in e.items.all())),
            ]
        )
    record(r.user, "events.export", data)
    return response


@route("auditor", methods=("POST",))
def verify(r):
    n = verify_chain()
    record(r.user, "events.verified")
    checkpoint = (
        "Local checkpoint included."
        if (settings.HOME / "checkpoint").exists()
        else "No local checkpoint."
    )
    messages.success(r, f"Verified {n} events and their record links. " + checkpoint)
    return redirect("events")


@route("it")
def operations(r):
    with connection.cursor() as c:
        c.execute("PRAGMA quick_check")
        db = c.fetchone()[0]
    backup = settings.HOME / "backup.bin"
    stamp = (
        datetime.fromtimestamp(backup.stat().st_mtime, timezone.utc)
        if backup.is_file()
        else None
    )
    users = page(
        r,
        User.objects.filter(username__icontains=r.GET.get("q", "")[:32]).order_by("pk"),
    )
    changes = list(Change.objects.filter(outcome="pending"))
    officers = list(User.objects.filter(role="officer", is_active=True))
    record(r.user, "it.directory", [*users, *changes, *officers])
    return render(
        r,
        "operations.html",
        dict(
            title="Operations",
            db=db,
            backup=stamp,
            users=users,
            page=users,
            policy=Policy.objects.get_or_create(pk=1)[0],
            staff=officers,
            changes=changes,
            roles=Role.choices,
        ),
    )


@route("it", methods=("POST",))
def administer(r):
    u = r.user
    action = r.POST.get("action")
    for field in ("id", "officer"):
        value = r.POST.get(field, "0")
        if not value.isascii() or not value.isdigit() or len(value) > 15:
            raise Invalid("Invalid reference.")
    if action == "invite":
        code = ticket()
        record(u, "it.invitation")
        return render(r, "codes.html", {"invite": code})
    if action == "policy":
        policy, _ = Policy.objects.get_or_create(pk=1)
        policy.accepting = not policy.accepting
        policy.save()
        record(u, "it.intake." + str(policy.accepting))
    elif action in ("accept", "decline"):
        change = Change.objects.get(pk=r.POST.get("id"), outcome="pending")
        target = change.target
        if (
            u in [target, change.proposer]
            or change.proposer.role != "it"
            or not change.proposer.is_active
        ):
            raise Invalid(
                "A different active IT administrator must review this request."
            )
        if action == "accept":
            if target.epoch != change.epoch or datetime.now(
                timezone.utc
            ) - change.created > timedelta(days=1):
                raise Invalid("Stale request. Decline and resubmit.")
            if change.action in ["enable", "disable"]:
                target.is_active = change.action == "enable"
            else:
                if (
                    target.role == "customer"
                    or target.assignments.exists()
                    or change.action not in ("officer", "it", "auditor")
                ):
                    raise Invalid(
                        "Customer roles are fixed. Reassign all customers before changing an officer."
                    )
                target.role = change.action
            target.epoch += 1
            target.save()
        change.reviewer = u
        change.outcome = action
        change.save()
        record(u, "it." + action + "." + change.action, [target, change])
    else:
        key = r.POST.get("id", "")
        if not key.isdigit() or len(key) > 15:
            raise Invalid("Invalid account.")
        target = User.objects.get(pk=key)
        if target == u:
            raise Invalid("Self-changes are prohibited.")
        if action == "assign":
            officer = User.objects.get(
                pk=r.POST.get("officer"), role="officer", is_active=True
            )
            p = Profile.objects.get(user=target)
            old = p.officer_id
            p.officer = officer
            p.save()
            record(u, "it.assigned", [p, officer, f"previous:{old}"])
        elif action in ("officer", "auditor", "it", "enable", "disable"):
            if target.role == "customer" and action not in ("enable", "disable"):
                raise Invalid("Customer roles are fixed.")
            change = Change.objects.create(
                proposer=u, target=target, action=action, epoch=target.epoch
            )
            record(u, "it.propose." + action, [change, target])
        else:
            raise Invalid("Unknown request.")
    messages.success(r, "Operation recorded.")
    return redirect("operations")
