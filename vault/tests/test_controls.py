from django.test import TestCase, override_settings
from django.core.management import call_command, CommandError
from django.utils import timezone
from io import StringIO
from datetime import timedelta
from unittest.mock import patch
import secrets, uuid
from vault.models import User, Event, Change, Ticket, Decision
from vault.accounts import ticket
from vault import lending, crypto
from vault.guard import Untrusted
from .test_lending import sample
from .test_web import signed


class Controls(TestCase):
    def test_staff_activation(self):
        call_command("staff", "new_officer", "officer", stdout=StringIO())
        target = User.objects.get(username="new_officer")
        self.assertFalse(target.is_active)
        self.assertFalse(target.has_usable_password())
        it = [signed(User.objects.create_user(f"tech{i}", role="it")) for i in range(2)]
        path = "/operations/change/"
        it[0].post(path, dict(action="enable", id=target.pk))
        it[1].post(path, dict(action="accept", id=Change.objects.get().pk))
        target.refresh_from_db()
        self.assertTrue(target.is_active)
        with self.assertRaises(CommandError):
            call_command("issue", reset=target.username)

    def test_weak_password(self):
        response = self.client.post(
            "/register/",
            dict(
                username="newdemo", name="Test", identity="TEST-12345", password="short"
            ),
        )
        self.assertContains(response, "too short")
        self.assertFalse(User.objects.exists())

    @override_settings(MODE="hosted")
    def test_guards(self):
        with self.assertRaises(CommandError):
            call_command("reset_dev", confirm="ERASE-DEMO")
        with self.assertRaises(CommandError):
            call_command("staff", "hosted_user", "officer")

    def test_ticket_expiry(self):
        u = User.objects.create_user("demo")
        t = ticket(u)
        Ticket.objects.update(expires=timezone.now() - timedelta(hours=1))
        self.assertContains(
            self.client.post(
                "/reset/", {"ticket": t, "new_password": secrets.token_urlsafe(22)}
            ),
            "invalid or expired",
        )

    def test_hidden_fields(self):
        u, o, a = sample()
        data = dict(id=u.pk, role="officer", customer=u.id)
        self.assertEqual(signed(u).post("/operations/change/", data).status_code, 403)
        self.assertEqual(signed(o).post(f"/customers/{u.pk}/", data).status_code, 403)
        self.assertEqual(
            signed(o)
            .post(f"/case/{a.pk}/decision/", dict(state="approved", reason="early"))
            .status_code,
            409,
        )

    def test_substitution(self):
        u, o, a = sample()
        b = lending.submit(u, lending.details(a), uuid.uuid4(), b"fixture")
        b.details = a.details
        with self.assertRaises(Untrusted):
            lending.details(b)
        for case in [a, b]:
            lending.transition(o, case.pk, "review")
            lending.transition(o, case.pk, "rejected", "one")
        one, two = Decision.objects.order_by("pk")
        two.signature = one.signature
        two.save()
        b.refresh_from_db()
        with self.assertRaises(Untrusted):
            lending.validate(b)

    def test_wrong_key(self):
        sample_value = crypto.seal("test", "fiction")
        with patch(
            "vault.crypto.aes", return_value=crypto.AESGCM(secrets.token_bytes(32))
        ):
            with self.assertRaises(Untrusted):
                crypto.unseal("test", sample_value)

    def test_expired_change(self):
        u, o, a = sample()
        one, two = [User.objects.create_user(f"admin{i}", role="it") for i in range(2)]
        change = Change.objects.create(
            proposer=one,
            target=u,
            action="disable",
            epoch=u.epoch,
            created=timezone.now() - timedelta(days=2),
        )
        self.assertEqual(
            signed(two)
            .post("/operations/change/", dict(action="accept", id=change.pk))
            .status_code,
            409,
        )

    def test_malformed_requests(self):
        u = User.objects.create_user("admin", role="it")
        c = signed(u)
        for value in ["-5", "1.0", "2" * 120, "²"]:
            self.assertEqual(
                c.post(
                    "/operations/change/", dict(action="accept", id=value)
                ).status_code,
                409,
            )

    def test_filter_integrity(self):
        u, o, a = sample()
        user = User.objects.create_user("outside", role="officer")
        out = signed(user).get("/applications/?q=client")
        self.assertContains(out, "No applications")
        self.assertFalse(
            Event.objects.filter(action="case.search").last().items.exists()
        )
