"""Financial domain rules. The web layer supplies a fully authenticated actor."""

import base64, uuid, io, shutil
from datetime import timedelta
from decimal import Decimal
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from PIL import Image
from . import crypto
from .audit import record
from .guard import Invalid, Untrusted, cases, profiles
from .models import (
    Application,
    Decision,
    Loan,
    Installment,
    Receipt,
    Notice,
    Document,
    Policy,
    Role,
)


def money(cents):
    return format(Decimal(cents) / 100, ",.2f")


def identity(profile):
    return crypto.unseal(f"profile:{profile.pk}", profile.personal)


def details(a):
    return crypto.unseal(f"application:{a.pk}:{a.customer_id}", a.details)


def notify(a, kind):
    for uid in (a.customer_id, a.customer.officer_id):
        if uid:
            Notice.objects.get_or_create(user_id=uid, application=a, kind=kind)


def clean_image(upload):
    if (
        not upload
        or upload.size > 1024 * 1024
        or not upload.name.lower().endswith(".png")
    ):
        raise Invalid("Choose a PNG no larger than 1 MiB.")
    try:
        with Image.open(upload, formats=["PNG"]) as img:
            if img.width * img.height > 2_000_000 or img.is_animated:
                raise Invalid("Use one image up to two megapixels.")
            out = io.BytesIO()
            pixels = img.convert("RGB")
            pixels.info.clear()
            pixels.save(out, "PNG")
            if out.tell() > 1024 * 1024:
                raise Invalid("The cleaned image exceeds 1 MiB.")
            return out.getvalue()
    except (OSError, ValueError, Image.DecompressionBombError, SyntaxError) as exc:
        raise Invalid("The file is not a readable PNG.") from exc


def document_data(d):
    return base64.b64decode(
        crypto.unseal(
            f"png:{d.pk}:{d.application_id}",
            (settings.HOME / "files" / d.pk.hex).read_text(),
        )
    )


def attach(u, a, image):
    if a.state != "pending" or a.customer_id != u.pk:
        raise Invalid("Documents are frozen after review begins.")
    if a.document_set.count() >= 3:
        raise Invalid("Up to three documents per application.")
    folder = settings.HOME / "files"
    if shutil.disk_usage(folder).free < 16 * 1024**2 or (
        settings.MODE == "hosted"
        and sum(f.stat().st_size for f in folder.iterdir()) + len(image) * 2
        > 48 * 1024**2
    ):
        raise Invalid("Upload space low. Contact the operator.")
    d = Document.objects.create(application=a)
    payload = crypto.seal(f"png:{d.pk}:{a.pk}", base64.b64encode(image).decode())
    with (folder / d.pk.hex).open("x") as f:
        f.write(payload)
    record(u, "document.upload", [a, d])
    return d


@transaction.atomic
def submit(u, values, token, image):
    profile = profiles(u).get(user=u)
    if not profile.officer or not profile.officer.is_active:
        raise Invalid("An active officer must be assigned first.")
    if not Policy.objects.get_or_create(pk=1)[0].accepting:
        raise Invalid("Applications are temporarily paused.")
    if Application.objects.filter(token=token).exists():
        raise Invalid("This submission was already processed.")
    a = Application.objects.create(customer=profile, token=token)
    a.details = crypto.seal(f"application:{a.pk}:{u.id}", values)
    a.save()
    attach(u, a, image)
    notify(a, "Submitted")
    record(u, "application.submitted", [a, profile])
    return a


def signed_data(a, d):
    data = details(a)
    return dict(
        schema=1,
        application=a.pk,
        customer=a.customer_id,
        terms=data,
        currency="SVC",
        fee=0,
        officer=d.officer_id,
        outcome=d.outcome,
        reason=crypto.unseal(f"decision:{a.pk}", d.reason),
        timestamp=d.decided.isoformat(),
        key=d.version,
    )


def validate(a):
    d = Decision.objects.filter(application=a).first()
    if d:
        data = signed_data(a, d)
        crypto.verify(d.version, data, d.signature)
        if (
            d.outcome != a.state
            or (a.state == "approved") != Loan.objects.filter(pk=a.pk).exists()
        ):
            raise Untrusted
        return data
    if a.state not in ("pending", "review"):
        raise Untrusted


def schedule(principal, months):
    share = principal // months
    return [share] * (months - 1) + [principal - share * (months - 1)]


@transaction.atomic
def transition(u, key, target, reason="", when=None):
    if u.role != Role.OFFICER:
        raise Invalid("Officer required.")
    a = cases(u).get(pk=key)
    if validate(a) or (a.state, target) not in [
        ("pending", "review"),
        ("review", "approved"),
        ("review", "rejected"),
    ]:
        raise Invalid("That transition is unavailable. Refresh the case.")
    if not Application.objects.filter(pk=key, state=a.state).update(state=target):
        raise Invalid("Another officer updated this case.")
    a.state = target
    if target != "review":
        if not reason.strip():
            raise Invalid("Enter a decision reason.")
        d = Decision(
            application=a,
            officer=u,
            outcome=target,
            decided=when or timezone.now(),
            reason=crypto.seal(f"decision:{a.pk}", reason),
            version=crypto.current(),
        )
        data = signed_data(a, d)
        d.signature = crypto.sign(d.version, data)
        crypto.verify(d.version, data, d.signature)
        d.save(force_insert=True)
        if target == "approved":
            loan = Loan.objects.create(decision=d)
            values = data["terms"]
            for i, cents in enumerate(schedule(values["amount"], values["months"]), 1):
                due = d.decided.date() + timedelta(days=30 * i)
                Installment.objects.create(
                    loan=loan,
                    number=i,
                    due=due,
                    amount=crypto.seal(f"due:{a.pk}:{i}:{due}", cents),
                )
        validate(a)
    notify(a, target.title())
    record(u, "case." + target, [a, a.customer])
    return a


def receipt_context(p):
    return f"receipt:{p.loan_id}:{p.token}:{p.officer_id}:{p.paid.isoformat()}"


def statement(a):
    signed = validate(a)
    if not signed or a.state != "approved":
        raise Invalid("No approved loan here.")
    loan = Loan.objects.get(pk=a.pk)
    paid = 0
    payments = []
    for p in loan.receipt_set.order_by("paid", "pk"):
        value = crypto.unseal(receipt_context(p), p.details)
        paid += value["amount"]
        payments.append(
            dict(
                ref=value["reference"],
                date=p.paid,
                amount=money(value["amount"]),
                id=p.pk,
            )
        )
    total = signed["terms"]["amount"]
    balance = total - paid
    if balance < 0 or bool(loan.closed) != (balance == 0):
        raise Untrusted
    remaining = paid
    installments = []
    today = timezone.localdate()
    expected = schedule(total, signed["terms"]["months"])
    rows = list(loan.installment_set.order_by("number"))
    if len(rows) != len(expected):
        raise Untrusted
    for i, row in enumerate(rows, 1):
        value = crypto.unseal(f"due:{a.pk}:{row.number}:{row.due}", row.amount)
        if (
            row.number != i
            or value != expected[i - 1]
            or row.due != loan.decision.decided.date() + timedelta(days=30 * i)
        ):
            raise Untrusted
        left = max(0, value - remaining)
        remaining = max(0, remaining - value)
        state = (
            "Paid"
            if left == 0
            else "Overdue"
            if row.due < today
            else "Partial"
            if left < value
            else "Scheduled"
        )
        installments.append(
            dict(
                number=i,
                date=row.due,
                amount=money(value),
                left=money(left),
                status=state,
            )
        )
    status = (
        "Closed"
        if loan.closed
        else "Overdue"
        if any(i["status"] == "Overdue" for i in installments)
        else "Active"
    )
    return dict(
        loan=loan,
        balance=money(balance),
        paid=money(paid),
        total=money(total),
        raw=balance,
        progress=paid * 100 // total,
        installments=installments,
        payments=payments,
        status=status,
        opened=loan.decision.decided,
    )


@transaction.atomic
def pay(u, key, amount, token):
    if u.role != Role.OFFICER:
        raise Invalid("Officer required.")
    a = cases(u).get(pk=key)
    s = statement(a)
    if amount <= 0 or amount > s["raw"]:
        raise Invalid("Enter a positive amount within the outstanding balance.")
    if Receipt.objects.filter(token=token).exists():
        raise Invalid("Payment reference already processed.")
    loan = s["loan"]
    p = Receipt(loan=loan, officer=u, token=token)
    p.details = crypto.seal(
        receipt_context(p),
        {"amount": amount, "reference": "SV-" + uuid.uuid4().hex[:12].upper()},
    )
    p.save(force_insert=True)
    if amount == s["raw"]:
        loan.closed = p.paid
        loan.save()
    notify(a, f"Payment received · {p.pk}")
    record(u, "payment.posted", [a, p])
    return p


def reminders(u, a, s):
    for row in s["installments"]:
        if row["status"] != "Paid" and row["date"] <= timezone.localdate() + timedelta(
            days=3
        ):
            _, new = Notice.objects.get_or_create(
                user=u, application=a, kind=f"Installment {row['number']} due"
            )
            if new:
                record(u, "notice.reminder", [a])
