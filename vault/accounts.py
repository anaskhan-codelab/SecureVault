"""Password check, MFA binding and recovery. No authentication before factor two."""

import io, base64, secrets, time, hashlib
from datetime import timedelta
import pyotp, qrcode
from django import forms
from django.conf import settings
from django.contrib import auth, messages
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError, PermissionDenied
from django.shortcuts import render, redirect
from django.utils import timezone
from django.views.decorators.debug import sensitive_post_parameters
from .models import User, Role, Device, Recovery, Attempt, Ticket, Profile
from .crypto import seal, unseal
from .audit import record
from .guard import route

BOTH = ("GET", "POST")


def digest(code):
    return hashlib.sha256(code.encode()).hexdigest()


def password():
    return forms.CharField(max_length=128, strip=False, widget=forms.PasswordInput)


class Login(forms.Form):
    username = forms.RegexField(
        r"^[a-zA-Z0-9_-]{3,32}$",
        label="Account name",
        help_text="3–32 letters, numbers, underscores or dashes.",
    )
    password = password()

    def clean_username(self):
        return self.cleaned_data["username"].lower()


class Register(Login):
    name = forms.CharField(max_length=70, label="Fictional full name")
    identity = forms.RegexField(
        r"^TEST-[0-9]{5,10}$",
        label="Demo identity",
        help_text="Use TEST- followed by 5 to 10 digits.",
    )
    invitation = forms.CharField(
        required=False, max_length=120, widget=forms.PasswordInput
    )

    def clean(self):
        data = super().clean()
        if "password" in data:
            validate_password(data["password"], User(username=data.get("username", "")))
        return data


class OTP(forms.Form):
    code = forms.CharField(
        max_length=64,
        widget=forms.PasswordInput(attrs={"autocomplete": "one-time-code"}),
        label="Authenticator or recovery code",
    )


class Reset(forms.Form):
    ticket = forms.CharField(max_length=128, widget=forms.PasswordInput)
    new_password = password()


class Replace(OTP):
    password = password()


def form_page(r, title, form, button, **extra):
    return render(r, "form.html", dict(title=title, form=form, button=button, **extra))


def ticket(u=None):
    raw = secrets.token_urlsafe(32)
    Ticket.objects.create(
        user=u,
        epoch=u.epoch if u else 0,
        digest=digest(raw),
        expires=timezone.now() + timedelta(minutes=15),
    )
    return raw


def create_profile(u, personal, officer=None):
    if not officer:
        from django.db.models import Count

        officer = (
            User.objects.filter(role="officer", is_active=True)
            .annotate(load=Count("assignments"))
            .order_by("load", "id")
            .first()
        )
    return Profile.objects.create(
        user=u, officer=officer, personal=seal(f"profile:{u.id}", personal)
    )


def limits(r, stage, identity):
    # REMOTE_ADDR is the immediate peer. No client-supplied forwarding headers.
    now = timezone.now()
    rows = []
    for key, maximum in [
        ("user/" + identity, settings.ATTEMPTS),
        ("peer/" + str(r.META.get("REMOTE_ADDR")), settings.ATTEMPTS * 8),
    ]:
        row, _ = Attempt.objects.get_or_create(bucket=digest(stage + "/" + key))
        if (now - row.since).total_seconds() >= settings.COOLDOWN:
            row.count = 0
            row.since = now
            row.save()
        if row.count >= maximum:
            record(None, "throttle." + stage, outcome="denied")
            return None
        rows.append(row)
    return rows


def failed(rows, stage, u=None):
    for row in rows:
        row.count += 1
        row.save()
    record(u, stage + ".failed", outcome="denied")


def begin(r, u, replace=False):
    r.session.flush()
    r.session.cycle_key()
    data = {"uid": u.pk, "epoch": u.epoch, "time": int(time.time()), "replace": replace}
    if replace or not Device.objects.filter(user=u).exists():
        data["seed"] = seal(f"pending:{u.pk}", pyotp.random_base32())
    r.session["pending"] = data
    r.session.set_expiry(settings.PENDING)
    return redirect("mfa")


@sensitive_post_parameters()
@route(public=True, methods=BOTH)
def login(r):
    if r.user.is_authenticated:
        return redirect("dashboard")
    f = Login(r.POST or None)
    if f.is_valid():
        d = f.cleaned_data
        rows = limits(r, "password", d["username"])
        if rows:
            u = auth.authenticate(r, **d)
            if u:
                rows[0].delete()
                record(u, "password.accepted")
                return begin(r, u)
            failed(rows, "password")
        f.add_error(None, "Sign-in failed. Check your details or wait ten minutes.")
    return form_page(r, "Welcome back", f, "Continue", login=True)


@sensitive_post_parameters()
@route(public=True, methods=BOTH)
def register(r):
    if r.user.is_authenticated:
        return redirect("dashboard")
    f = Register(r.POST or None)
    if settings.MODE != "hosted":
        f.fields.pop("invitation")
    if f.is_valid():
        d = f.cleaned_data
        invite = Ticket.objects.filter(
            user=None,
            digest=digest(d.get("invitation", "")),
            expires__gt=timezone.now(),
        ).first()
        if (settings.MODE == "hosted" and not invite) or User.objects.filter(
            username=d["username"]
        ).exists():
            record(None, "registration.failed", outcome="denied")
            f.add_error(None, "Account unavailable or invitation invalid.")
        else:
            if invite:
                invite.delete()
            u = User.objects.create_user(d["username"], password=d["password"])
            create_profile(u, {"name": d["name"], "identity": d["identity"]})
            record(u, "customer.registered", [u])
            return begin(r, u)
    return form_page(r, "Create your account", f, "Set up authenticator", register=True)


def accept(u, code):
    device = Device.objects.get(user=u)
    if len(code) == 6 and code.isascii() and code.isdigit():
        step = int(time.time()) // 30
        totp = pyotp.TOTP(unseal(f"device:{u.id}", device.secret))
        for period in (step, step - 1, step + 1):
            if period > device.last and secrets.compare_digest(
                totp.at(period * 30), code
            ):
                return bool(
                    Device.objects.filter(user=u, last__lt=period).update(last=period)
                )
    elif Recovery.objects.filter(user=u, digest=digest(code)).delete()[0]:
        record(u, "recovery.used")
        return True
    return False


@sensitive_post_parameters()
@route(public=True, methods=BOTH)
def mfa(r):
    if r.user.is_authenticated:
        return redirect("dashboard")
    p = r.session.get("pending", {})
    u = User.objects.filter(
        pk=p.get("uid"), epoch=p.get("epoch"), is_active=True
    ).first()
    if not u or time.time() - p.get("time", 0) > settings.PENDING:
        r.session.flush()
        return redirect("login")
    f = OTP(r.POST or None)
    qr = None
    enroll = "seed" in p
    if enroll:
        if Device.objects.filter(user=u).exists() and not p["replace"]:
            raise PermissionDenied
        secret = unseal(f"pending:{u.pk}", p["seed"])
        totp = pyotp.TOTP(secret)
        buf = io.BytesIO()
        qrcode.make(
            totp.provisioning_uri(name=u.username, issuer_name="SecureVault Demo")
        ).save(buf, format="PNG")
        qr = base64.b64encode(buf.getvalue()).decode()
        f.fields["code"].label = "Six-digit code"
    if f.is_valid():
        rows = limits(r, "factor", str(u.pk))
        code = f.cleaned_data["code"]
        valid = False
        if rows:
            if enroll:
                step = int(time.time()) // 30
                valid = (
                    secrets.compare_digest(totp.at(step * 30), code)
                    if code.isascii()
                    else False
                )
                if valid:
                    Device.objects.update_or_create(
                        user=u,
                        defaults=dict(secret=seal(f"device:{u.id}", secret), last=step),
                    )
                    Recovery.objects.filter(user=u).delete()
                    codes = [secrets.token_hex(12) for _ in range(6)]
                    Recovery.objects.bulk_create(
                        [Recovery(user=u, digest=digest(c)) for c in codes]
                    )
                    u.epoch += 1
                    u.save()
                    record(u, "device.replaced" if p["replace"] else "device.enrolled")
            else:
                valid = accept(u, code)
            if not valid:
                failed(rows, "factor", u)
        if valid:
            rows[0].delete()
            r.session.flush()
            auth.login(r, u)
            now = int(time.time())
            r.session.update({"epoch": u.epoch, "start": now, "seen": now})
            record(u, "login.success")
            if enroll:
                return render(r, "codes.html", {"codes": codes})
            return redirect("dashboard")
        f.add_error(
            None,
            "Code unavailable. Use a fresh code or wait ten minutes after repeated failures.",
        )
    return form_page(
        r,
        "Set up your authenticator" if enroll else "Verify your sign-in",
        f,
        "Verify",
        qr=qr,
    )


@sensitive_post_parameters()
@route(*Role.values, methods=BOTH)
def replace(r):
    f = Replace(r.POST or None)
    if f.is_valid():
        rows = limits(r, "factor", str(r.user.pk))
        if rows:
            if r.user.check_password(f.cleaned_data["password"]) and accept(
                r.user, f.cleaned_data["code"]
            ):
                u = r.user
                record(u, "replacement.started")
                uid = u.pk
                auth.logout(r)
                return begin(r, User.objects.get(pk=uid), True)
            failed(rows, "factor", r.user)
        f.add_error(None, "Verification failed.")
    return form_page(r, "Replace authenticator", f, "Verify current credentials")


@sensitive_post_parameters()
@route(public=True, methods=BOTH)
def reset(r):
    if r.user.is_authenticated:
        return redirect("dashboard")
    f = Reset(r.POST or None)
    if f.is_valid():
        rows = limits(r, "reset", "tickets")
        t = Ticket.objects.filter(
            user__isnull=False,
            digest=digest(f.cleaned_data["ticket"]),
            expires__gt=timezone.now(),
        ).first()
        if rows and t and t.user.is_active and t.epoch == t.user.epoch:
            try:
                validate_password(f.cleaned_data["new_password"], t.user)
            except ValidationError as exc:
                f.add_error("new_password", exc)
            else:
                u = t.user
                u.set_password(f.cleaned_data["new_password"])
                u.epoch += 1
                u.save()
                t.delete()
                record(u, "password.reset")
                messages.success(
                    r, "Password updated. Sign in with your existing authenticator."
                )
                return redirect("login")
        else:
            if rows:
                failed(rows, "reset")
            f.add_error(None, "Ticket invalid or expired.")
    return form_page(
        r,
        "Reset password",
        f,
        "Use verified ticket",
        hint="Obtain a one-time ticket in person from the machine operator. Your authenticator remains active.",
    )


@route(*Role.values, methods=("POST",))
def logout(r):
    record(r.user, "logout")
    auth.logout(r)
    return redirect("login")
