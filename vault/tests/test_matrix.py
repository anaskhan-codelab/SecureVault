"""Walk each protected route with all four roles under a seeded session."""

from django.test import TestCase
from vault.models import User, Event
from vault.lending import transition
from vault.audit import verify_chain
from .test_lending import sample
from .test_web import signed, png


class Matrix(TestCase):
    def setUp(self):
        self.customer, self.officer, self.a = sample()
        self.accounts = {
            "C": self.customer,
            "O": self.officer,
            "A": User.objects.create_user("audit", role="auditor"),
            "I": User.objects.create_user("admin", role="it"),
        }
        self.case = f"/case/{self.a.pk}/"

    def test_views_all_roles(self):
        transition(self.officer, self.a.pk, "review")
        transition(self.officer, self.a.pk, "approved", "Demo")
        doc = self.a.document_set.get()
        for role, account in self.accounts.items():
            client = signed(account)
            for path, allowed in [
                ("/dashboard/", "COAI"),
                ("/replace/", "COAI"),
                ("/operations/", "I"),
                ("/profile/", "C"),
                ("/customers/", "O"),
                (f"/customers/{self.customer.pk}/", "CO"),
                ("/applications/", "COA"),
                ("/apply/", "C"),
                (self.case, "CO"),
                (self.case + "statement/", "CO"),
                (self.case + "statement.pdf", "CO"),
                ("/documents/", "CO"),
                (f"/files/{doc.pk}/", "CO"),
                ("/notices/", "CO"),
                ("/events/", "AI"),
            ]:
                with self.subTest(path=path, role=role):
                    self.assertEqual(
                        client.get(path).status_code, 200 if role in allowed else 403
                    )
            self.assertEqual(client.get("/mfa/").url, "/dashboard/")
            self.assertEqual(client.get("/theme/").status_code, 403)
            self.assertEqual(
                client.post("/theme/", dict(theme="dark")).status_code, 204
            )
            self.assertEqual(client.post("/logout/").status_code, 302)
            self.assertEqual(client.get("/dashboard/").url, "/login/")
        verify_chain()

    def test_mutation_denials(self):
        for role, account in self.accounts.items():
            client = signed(account)
            for path, allowed in [
                (self.case + "decision/", "O"),
                (self.case + "payment/", "O"),
                (self.case + "upload/", "C"),
                ("/apply/", "C"),
                ("/profile/", "C"),
                ("/events/verify/", "A"),
                ("/events/export/", "A"),
                ("/operations/change/", "I"),
            ]:
                if role not in allowed:
                    with self.subTest(path=path, role=role):
                        self.assertEqual(client.post(path).status_code, 403)
                        self.assertEqual(Event.objects.last().outcome, "denied")
        verify_chain()

    def test_limit_freeze_and_quota(self):
        client = signed(self.customer)
        url = self.case + "upload/"
        for status in (302, 302, 409):
            self.assertEqual(client.post(url, {"document": png()}).status_code, status)
        self.assertEqual(
            client.post(url, {"document": png()}, CONTENT_LENGTH="3000000").status_code,
            413,
        )
        transition(self.officer, self.a.pk, "review")
        self.assertEqual(client.post(url, {"document": png()}).status_code, 409)
        self.assertEqual(self.a.document_set.count(), 3)

    def test_filtered_evidence(self):
        client = signed(self.officer)
        client.get("/applications/?q=client&state=pending")
        self.assertEqual(
            list(
                Event.objects.filter(action="case.search")
                .last()
                .items.values_list("ref", flat=True)
            ),
            [f"Application:{self.a.pk}"],
        )
        self.assertEqual(client.get("/customers/0/").status_code, 403)
        self.assertEqual(signed(self.customer).get("/customers/0/").status_code, 403)
        verify_chain()
