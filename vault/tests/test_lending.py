from django.test import TestCase
from uuid import uuid4
from vault import lending as service
from vault.accounts import create_profile
from vault.models import User, Application, Decision, Loan, Notice
from vault.guard import Invalid, Untrusted


def sample():
    o = User.objects.create_user("staff", role="officer")
    u = User.objects.create_user("client")
    create_profile(u, {"name": "Fiction"}, o)
    a = service.submit(
        u,
        {
            "amount": 10003,
            "months": 3,
            "income": 420000,
            "employment": "Demo",
            "purpose": "Test",
        },
        uuid4(),
        b"fixture",
    )
    return u, o, a


class Lending(TestCase):
    def setUp(self):
        self.u, self.o, self.a = sample()

    def decide(self, result="approved"):
        service.transition(self.o, self.a.pk, "review")
        return service.transition(self.o, self.a.pk, result, "Eligible")

    def test_schedule_and_payments(self):
        a = self.decide()
        self.assertEqual(service.schedule(10003, 3), [3334, 3334, 3335])
        key = uuid4()
        service.pay(self.o, a.pk, 500, key)
        self.assertEqual(service.statement(a)["installments"][0]["status"], "Partial")
        with self.assertRaises(Invalid):
            service.pay(self.o, a.pk, 500, key)
        with self.assertRaises(Invalid):
            service.pay(self.o, a.pk, 9504, uuid4())
        service.pay(self.o, a.pk, 9503, uuid4())
        self.assertEqual(service.statement(a)["status"], "Closed")

    def test_rejection_final(self):
        a = self.decide("rejected")
        self.assertFalse(Loan.objects.exists())
        with self.assertRaises(Invalid):
            service.transition(self.o, a.pk, "approved", "later")

    def test_forged(self):
        a = self.decide()
        Decision.objects.update(signature=b"bad")
        with self.assertRaises(Untrusted):
            service.pay(self.o, a.pk, 1, uuid4())

    def test_wrong_officer(self):
        other = User.objects.create_user("other", role="officer")
        with self.assertRaises(Application.DoesNotExist):
            service.transition(other, self.a.pk, "review")

    def test_duplicate(self):
        with self.assertRaises(Invalid):
            service.submit(self.u, {}, self.a.token, b"")
        self.assertEqual(Notice.objects.count(), 2)
