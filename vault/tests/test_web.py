import io, time, secrets, uuid, pyotp
from datetime import timedelta
from unittest.mock import patch
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, Client, override_settings
from django.utils import timezone
from PIL import Image
from vault import crypto, lending as sv
from vault.accounts import create_profile, ticket
from vault.models import (
    User,
    Device,
    Attempt,
    Event,
    Profile,
    Change,
    Notice,
    Ticket,
    Document,
    Policy,
    Decision,
)
from .test_lending import sample


def signed(user):
    c = Client()
    c.force_login(user)
    session = c.session
    session.update(dict(start=time.time(), seen=time.time(), epoch=user.epoch))
    session.save()
    return c


def png():
    f = io.BytesIO()
    Image.new("RGB", (20, 20)).save(f, "PNG")
    return SimpleUploadedFile("demo.png", f.getvalue())


class LoginTests(TestCase):
    def setUp(self):
        self.password = secrets.token_urlsafe(22)
        self.u = User.objects.create_user("fiction", password=self.password)
        self.data = dict(username="fiction", password=self.password)

    def begin(self):
        self.assertEqual(self.client.post("/login/", self.data).url, "/mfa/")

    def enroll(self):
        self.begin()
        pending = self.client.session["pending"]
        totp = pyotp.TOTP(crypto.unseal(f"pending:{self.u.pk}", pending["seed"]))
        out = self.client.post("/mfa/", {"code": totp.now()})
        return out.context["codes"][0]

    def test_enroll_replay_recovery_logout(self):
        self.begin()
        self.assertRedirects(
            self.client.get("/dashboard/"), "/login/", fetch_redirect_response=False
        )
        self.assertContains(self.client.get("/mfa/"), "data:image/png")
        self.assertContains(
            self.client.post("/mfa/", {"code": "invalid"}), "Code unavailable"
        )
        code = self.enroll()
        self.assertTrue(self.u.password.startswith("argon2"))
        self.assertEqual(self.client.get("/logout/").status_code, 403)
        self.client.post("/logout/")
        self.begin()
        dev = self.u.device
        used = pyotp.TOTP(crypto.unseal(f"device:{self.u.pk}", dev.secret)).at(
            dev.last * 30
        )
        self.assertContains(
            self.client.post("/mfa/", {"code": used}), "Code unavailable"
        )
        self.assertEqual(self.client.post("/mfa/", {"code": code}).url, "/dashboard/")
        self.client.post("/logout/")
        self.begin()
        self.assertContains(
            self.client.post("/mfa/", {"code": code}), "Code unavailable"
        )

    def test_invalid_password_limit_cooldown(self):
        for _ in range(5):
            self.client.post("/login/", dict(self.data, password="incorrect"))
        self.assertContains(self.client.post("/login/", self.data), "Sign-in failed")
        self.assertTrue(Event.objects.filter(action="throttle.password").exists())
        Attempt.objects.update(since=timezone.now() - timedelta(minutes=11))
        self.begin()

    def test_factor_limit_and_expiry(self):
        self.begin()
        for _ in range(6):
            self.client.post("/mfa/", {"code": "wrong"})
        self.assertTrue(Event.objects.filter(action="throttle.factor").exists())
        s = self.client.session
        s["pending"] = {**s["pending"], "time": 1}
        s.save()
        self.assertEqual(self.client.get("/mfa/").url, "/login/")

    def test_reset_preserves_device(self):
        self.enroll()
        self.u.refresh_from_db()
        t = ticket(self.u)
        before = self.u.device.secret
        data = {"ticket": t, "new_password": secrets.token_urlsafe(20)}
        self.assertEqual(Client().post("/reset/", data).status_code, 302)
        self.assertEqual(self.client.get("/dashboard/").url, "/login/")
        self.assertContains(Client().post("/reset/", data), "invalid or expired")
        self.assertEqual(Device.objects.get(user=self.u).secret, before)

    def test_replace(self):
        code = self.enroll()
        self.assertEqual(
            self.client.post("/replace/", dict(code=code, password=self.password)).url,
            "/mfa/",
        )
        self.assertContains(self.client.get("/mfa/"), "data:image/png")

    @override_settings(MODE="hosted")
    def test_invite(self):
        data = dict(
            username="newcomer",
            password=self.password,
            name="Demo",
            identity="TEST-123456",
            role="it",
        )
        self.assertContains(self.client.post("/register/", data), "unavailable")
        data["invitation"] = ticket()
        self.assertEqual(self.client.post("/register/", data).url, "/mfa/")
        self.assertEqual(User.objects.get(username="newcomer").role, "customer")
        self.assertFalse(Ticket.objects.exists())

    def test_timeouts_and_cookie(self):
        for name in ["start", "seen"]:
            c = signed(self.u)
            s = c.session
            s[name] = 1
            s.save()
            self.assertEqual(c.get("/dashboard/").url, "/login/")
        c = signed(self.u)
        c.cookies[settings.SESSION_COOKIE_NAME] = "a" * 32
        self.assertEqual(c.get("/dashboard/").url, "/login/")
        self.assertEqual(signed(self.u).get("/dashboard/").status_code, 200)

    def test_disabled(self):
        c = signed(self.u)
        User.objects.filter(pk=self.u.pk).update(is_active=False)
        self.assertEqual(c.get("/dashboard/").url, "/login/")
        self.assertContains(self.client.post("/login/", self.data), "Sign-in failed")

    @override_settings(CSRF_COOKIE_SECURE=True, SESSION_COOKIE_SECURE=True)
    def test_csrf(self):
        c = Client(enforce_csrf_checks=True)
        self.assertEqual(c.post("/login/", self.data, secure=True).status_code, 403)
        out = c.get("/login/", secure=True)
        self.assertTrue(out.cookies[settings.CSRF_COOKIE_NAME]["secure"])
        self.assertTrue(settings.SESSION_COOKIE_HTTPONLY)


class Routes(TestCase):
    def setUp(self):
        self.u, self.o, self.a = sample()
        self.url = f"/case/{self.a.pk}/"
        self.other = User.objects.create_user("other")
        create_profile(self.other, {"name": "Other"}, self.o)
        self.aud = User.objects.create_user("audit", role="auditor")
        self.it = User.objects.create_user("tech", role="it")
        self.second = User.objects.create_user("second", role="officer")

    def test_cross_account(self):
        for user in (self.other, self.aud, self.it, self.second):
            c = signed(user)
            for url in (
                self.url,
                self.url + "statement.pdf",
                f"/files/{self.a.document_set.first().pk}/",
                f"/customers/{self.u.pk}/",
            ):
                self.assertEqual(c.get(url).status_code, 403)
            self.assertEqual(
                c.post(self.url + "decision/", {"state": "review"}).status_code, 403
            )
        self.assertGreaterEqual(Event.objects.filter(outcome="denied").count(), 20)
        self.assertEqual(signed(self.u).get(self.url).status_code, 200)

    def test_staff_boundaries(self):
        for user in (self.u, self.o, self.it):
            c = signed(user)
            self.assertEqual(c.post("/events/export/").status_code, 403)
            self.assertEqual(c.post("/events/verify/").status_code, 403)
        for user in (self.u, self.o, self.aud):
            self.assertEqual(
                signed(user)
                .post("/operations/change/", {"action": "invite"})
                .status_code,
                403,
            )
        self.assertEqual(signed(self.aud).get("/apply/").status_code, 403)

    def test_two_people_and_assignment(self):
        c = signed(self.it)
        url = "/operations/change/"
        self.assertEqual(
            c.post(url, {"action": "officer", "id": self.it.id}).status_code, 409
        )
        c.post(url, {"action": "auditor", "id": self.second.id})
        data = {"action": "accept", "id": Change.objects.get().pk}
        self.assertEqual(c.post(url, data).status_code, 409)
        original = signed(self.second)
        reviewer = User.objects.create_user("tech2", role="it")
        self.assertEqual(signed(reviewer).post(url, data).status_code, 302)
        self.assertEqual(original.get("/dashboard/").url, "/login/")
        self.assertEqual(User.objects.get(pk=self.second.pk).role, "auditor")
        self.assertEqual(c.post(url, {"action": "policy"}).status_code, 302)
        self.assertFalse(Policy.objects.get().accepting)

    def test_assignment(self):
        c = signed(self.it)
        c.post(
            "/operations/change/",
            dict(id=self.u.id, officer=self.second.id, action="assign"),
        )
        self.assertEqual(signed(self.o).get(self.url).status_code, 403)
        self.assertEqual(signed(self.second).get(self.url).status_code, 200)

    def test_profile_theme(self):
        c = signed(self.u)
        c.post(
            "/profile/", dict(phone="112233", address="Sample", role="it", name="bad")
        )
        data = sv.identity(Profile.objects.get(pk=self.u.pk))
        self.assertEqual(data["name"], "Fiction")
        self.assertEqual(data["phone"], "112233")
        self.assertEqual(c.post("/theme/", {"theme": "dark"}).status_code, 204)
        self.u.refresh_from_db()
        self.assertEqual(self.u.role, "customer")
        self.assertContains(signed(self.u).get("/dashboard/"), 'data-bs-theme="dark"')
        self.assertContains(
            signed(self.other).get("/dashboard/"), 'data-bs-theme="light"'
        )

    def test_document(self):
        c = signed(self.u)
        self.assertEqual(
            c.post(self.url + "upload/", {"document": png()}).status_code, 302
        )
        doc = Document.objects.order_by("-created").first()
        self.assertContains(c.get("/documents/"), "View PNG")
        for suffix in ("", "?save=1"):
            res = c.get(f"/files/{doc.pk}/" + suffix)
            self.assertTrue(res.content.startswith(b"\x89PNG"))
            self.assertIn("no-store", res["Cache-Control"])
        for bad in (
            SimpleUploadedFile("bad.png", b"false"),
            SimpleUploadedFile("file.svg", b"bad"),
            SimpleUploadedFile("big.png", b"1" * 1048577),
        ):
            self.assertEqual(
                c.post(self.url + "upload/", {"document": bad}).status_code, 409
            )

    def test_flow(self):
        customer = signed(self.u)
        data = dict(
            token=uuid.uuid4(),
            amount="1000.03",
            months=3,
            income=2300,
            employment="Demo",
            purpose="Study",
            document=png(),
            customer=self.other.pk,
        )
        response = customer.post("/apply/", data)
        self.assertEqual(response.status_code, 302)
        url = response.url
        c = signed(self.o)
        for state in ["review", "approved"]:
            self.assertEqual(
                c.post(
                    url + "decision/", dict(state=state, reason="Valid")
                ).status_code,
                302,
            )
        self.assertContains(customer.get(url), "Signature verified")
        self.assertEqual(
            c.post(
                url + "payment/", dict(amount="300", token=uuid.uuid4())
            ).status_code,
            302,
        )
        self.assertContains(customer.get(url + "statement/"), "700.03")
        self.assertTrue(customer.get(url + "statement.pdf").content.startswith(b"%PDF"))
        self.assertContains(customer.get("/notices/"), "Payment received")
        self.assertContains(c.get("/applications/?q=client&state=approved"), "700.03")
        self.assertNotContains(signed(self.other).get("/applications/"), "700.03")
        self.assertNotContains(signed(self.aud).get("/applications/"), "700.03")

    def test_auditor(self):
        c = signed(self.aud)
        self.assertContains(
            c.get("/events/?q=upload&from=2001-01-01"), "document.upload"
        )
        self.assertEqual(c.post("/events/verify/").status_code, 302)
        export = c.post("/events/export/?action=upload")
        self.assertIn(b"document.upload", export.content)
        self.assertNotIn(b"Fiction", export.content)
        self.assertNotIn(b"submitted", export.content)
        Event.objects.filter(pk=1).update(outcome="other")
        self.assertEqual(c.post("/events/verify/").status_code, 409)
        self.assertEqual(c.post("/events/export/").status_code, 409)

    def test_tamper_isolated(self):
        sv.transition(self.o, self.a.pk, "review")
        sv.transition(self.o, self.a.pk, "approved", "ok")
        Decision.objects.update(signature=b"changed")
        self.assertContains(signed(self.u).get(self.url), "Untrusted", status_code=409)
        self.assertTrue(Event.objects.filter(outcome="alert").exists())
        self.assertEqual(signed(self.other).get("/profile/").status_code, 200)

    def test_reminders(self):
        sv.transition(self.o, self.a.pk, "review")
        sv.transition(
            self.o, self.a.pk, "approved", "ok", timezone.now() - timedelta(days=40)
        )
        c = signed(self.u)
        for _ in range(2):
            self.assertContains(c.get("/notices/"), "Installment 1 due")
        self.assertEqual(Notice.objects.filter(kind__contains="Installment").count(), 1)

    def test_logging_failure(self):
        with patch("vault.lending.record", side_effect=OSError):
            self.assertEqual(
                signed(self.o)
                .post(self.url + "decision/", {"state": "review"})
                .status_code,
                503,
            )
        self.a.refresh_from_db()
        self.assertEqual(self.a.state, "pending")

    def test_missing_key(self):
        with self.settings(KEYS=settings.HOME / "absent"):
            self.assertEqual(signed(self.u).get(self.url).status_code, 503)
