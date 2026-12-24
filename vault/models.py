import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models as m
from django.utils import timezone


class Role(m.TextChoices):
    CUSTOMER = "customer", "Customer"
    OFFICER = "officer", "Loan officer"
    AUDITOR = "auditor", "Auditor"
    IT = "it", "IT administrator"


class User(AbstractUser):
    role = m.CharField(max_length=10, choices=Role.choices, default=Role.CUSTOMER)
    theme = m.CharField(
        max_length=5, choices=[("light", "Light"), ("dark", "Dark")], default="light"
    )
    epoch = m.PositiveIntegerField(default=1)

    class Meta:
        constraints = [
            m.CheckConstraint(
                condition=m.Q(role__in=Role.values, is_superuser=False, is_staff=False),
                name="app_roles_only",
            )
        ]


def actor(**kwargs):
    return m.ForeignKey(User, on_delete=m.PROTECT, **kwargs)


class Device(m.Model):
    user = m.OneToOneField(User, on_delete=m.CASCADE)
    secret = m.TextField()
    last = m.BigIntegerField(default=-1)


class Recovery(m.Model):
    user = actor()
    digest = m.CharField(max_length=64, unique=True)


class Attempt(m.Model):
    bucket = m.CharField(primary_key=True, max_length=64)
    count = m.PositiveIntegerField(default=0)
    since = m.DateTimeField(default=timezone.now)


class Ticket(m.Model):
    digest = m.CharField(primary_key=True, max_length=64)
    user = actor(null=True)
    expires = m.DateTimeField()
    epoch = m.PositiveIntegerField(default=0)


class Change(m.Model):
    proposer = actor(related_name="proposals")
    target = actor(related_name="changes")
    reviewer = actor(null=True, related_name="reviews")
    action = m.CharField(max_length=20)
    epoch = m.PositiveIntegerField()
    created = m.DateTimeField(default=timezone.now)
    outcome = m.CharField(max_length=12, default="pending")


class Profile(m.Model):
    user = m.OneToOneField(User, on_delete=m.PROTECT, primary_key=True)
    officer = actor(related_name="assignments", null=True)
    personal = m.TextField()


class Application(m.Model):
    customer = m.ForeignKey(Profile, on_delete=m.PROTECT)
    token = m.UUIDField(default=uuid.uuid4, unique=True)
    submitted = m.DateTimeField(default=timezone.now, db_index=True)
    state = m.CharField(max_length=10, default="pending", db_index=True)
    details = m.TextField()

    class Meta:
        constraints = [
            m.CheckConstraint(
                condition=m.Q(state__in=["pending", "review", "approved", "rejected"]),
                name="known_state",
            )
        ]


class Decision(m.Model):
    application = m.OneToOneField(Application, on_delete=m.PROTECT, primary_key=True)
    officer = actor()
    outcome = m.CharField(max_length=10)
    reason = m.TextField()
    decided = m.DateTimeField(default=timezone.now)
    version = m.PositiveIntegerField()
    signature = m.BinaryField()

    class Meta:
        constraints = [
            m.CheckConstraint(
                condition=m.Q(outcome__in=["approved", "rejected"]), name="final_only"
            )
        ]


class Loan(m.Model):
    decision = m.OneToOneField(Decision, on_delete=m.PROTECT, primary_key=True)
    closed = m.DateTimeField(null=True)


class Installment(m.Model):
    loan = m.ForeignKey(Loan, on_delete=m.PROTECT)
    number = m.PositiveSmallIntegerField()
    due = m.DateField(db_index=True)
    amount = m.TextField()

    class Meta:
        constraints = [
            m.UniqueConstraint(fields=["loan", "number"], name="one_installment")
        ]


class Receipt(m.Model):
    loan = m.ForeignKey(Loan, on_delete=m.PROTECT)
    officer = actor()
    paid = m.DateTimeField(default=timezone.now)
    token = m.UUIDField(unique=True)
    details = m.TextField()


class Document(m.Model):
    id = m.UUIDField(primary_key=True, default=uuid.uuid4)
    application = m.ForeignKey(Application, on_delete=m.PROTECT)
    created = m.DateTimeField(default=timezone.now)


class Notice(m.Model):
    user = actor()
    application = m.ForeignKey(Application, on_delete=m.PROTECT)
    kind = m.CharField(max_length=50)
    created = m.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            m.UniqueConstraint(
                fields=["user", "application", "kind"], name="once_per_notice"
            )
        ]


class Event(m.Model):
    id = m.PositiveBigIntegerField(primary_key=True)
    who = m.PositiveBigIntegerField(null=True)
    stamp = m.DateTimeField(default=timezone.now)
    action = m.CharField(max_length=64, db_index=True)
    outcome = m.CharField(max_length=16)
    previous = m.CharField(max_length=64)
    mac = m.CharField(max_length=64)


class EventItem(m.Model):
    event = m.ForeignKey(Event, on_delete=m.PROTECT, related_name="items")
    ref = m.CharField(max_length=80, db_index=True)


class Policy(m.Model):
    accepting = m.BooleanField(default=True)


class KeyVersion(m.Model):
    version = m.PositiveIntegerField(primary_key=True)
    first_used = m.DateTimeField(default=timezone.now)
    fingerprint = m.CharField(max_length=64)
