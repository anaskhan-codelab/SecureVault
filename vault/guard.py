"""One entry point for request policy and transaction boundaries."""

import time
from functools import wraps
from django.conf import settings
from django.contrib.auth import logout
from django.db import transaction, DatabaseError
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied
from django.shortcuts import redirect, render
from .models import Application, Profile, Role


class Invalid(Exception):
    """Only use fixed display messages here."""


class Untrusted(Exception):
    """Record or dependency failed verification."""


def context(r):
    return {"hosted": settings.MODE == "hosted", "mode": settings.MODE}


def error(r, exception=None, status=404, title="Page unavailable"):
    return render(r, "error.html", {"title": title}, status=status)


def failure(r):
    return error(r, status=500, title="Service unavailable")


def forbidden(r, exception=None):
    return error(r, status=403, title="Access denied")


def csrf_failure(request, reason=""):
    from .audit import record

    record(request.user, "csrf.rejected", outcome="denied")
    return forbidden(request)


class Headers:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, r):
        # Refuse oversized requests before CSRF parses multipart uploads.
        length = r.META.get("CONTENT_LENGTH") or "0"
        if (
            not length.isascii()
            or not length.isdigit()
            or len(length) > 12
            or int(length) > settings.DATA_UPLOAD_MAX_MEMORY_SIZE
        ):
            from django.http import HttpResponse

            response = HttpResponse(
                "Request too large.", status=413, content_type="text/plain"
            )
        else:
            response = self.get_response(r)
        response["Cache-Control"] = "no-store, private"
        response["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
        )
        response["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        return response


def route(*roles, methods=("GET",), public=False):
    def decorate(view):
        @wraps(view)
        def run(r, *args, **kwargs):
            from .audit import record

            try:
                with transaction.atomic():
                    u = r.user
                    now = int(time.time())
                    if u.is_authenticated:
                        u.refresh_from_db()
                        if (
                            not u.is_active
                            or r.session.get("epoch") != u.epoch
                            or now - r.session.get("seen", 0) >= settings.IDLE
                            or now - r.session.get("start", 0)
                            >= settings.SESSION_COOKIE_AGE
                        ):
                            record(u, "session.expired")
                            logout(r)
                            return redirect("login")
                        r.session["seen"] = now
                    if not public and not u.is_authenticated:
                        record(None, "anonymous.denied", outcome="denied")
                        return redirect("login")
                    if (
                        ("pk" in kwargs and kwargs["pk"] > 2**63 - 1)
                        or r.method not in methods
                        or (not public and u.role not in roles)
                    ):
                        raise PermissionDenied
                    return view(r, *args, **kwargs)
            except (
                ObjectDoesNotExist,
                PermissionDenied,
                Invalid,
                Untrusted,
            ) as problem:
                # The failed unit of work has rolled back. Keep the denial separately.
                bad = isinstance(problem, Untrusted)
                refs = [
                    f"{key}:{val}" for key, val in kwargs.items() if len(str(val)) < 40
                ]
                record(
                    r.user,
                    ("integrity." if bad else "denied.") + view.__name__,
                    refs,
                    "alert" if bad else "denied",
                )
                if isinstance(problem, Invalid):
                    return error(r, status=409, title=str(problem))
                if bad:
                    return error(
                        r,
                        status=409,
                        title="Untrusted record. Operation blocked and flagged for review.",
                    )
                return forbidden(r)
            except (OSError, DatabaseError):
                return error(
                    r, status=503, title="Service unavailable. Try again later."
                )

        return run

    return decorate


def profiles(u):
    if u.role == Role.CUSTOMER:
        return Profile.objects.filter(user=u)
    if u.role == Role.OFFICER:
        return Profile.objects.filter(officer=u)
    raise PermissionDenied


def cases(u):
    return Application.objects.filter(customer__in=profiles(u))
