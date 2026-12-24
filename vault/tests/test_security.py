from django.test import TestCase
from vault import crypto, audit
from vault.guard import Untrusted


class Security(TestCase):
    def test_envelope(self):
        blob = crypto.seal("a", "fiction")
        self.assertEqual(crypto.unseal("a", blob), "fiction")
        for scope, data in [("b", blob), ("a", blob[:-6] + "AAAAAA")]:
            with self.assertRaises(Untrusted):
                crypto.unseal(scope, data)

    def test_signature(self):
        sig = crypto.sign(1, {"id": 1})
        crypto.verify(1, {"id": 1}, sig)
        with self.assertRaises(Untrusted):
            crypto.verify(1, {"id": 2}, sig)

    def test_chain(self):
        audit.record(None, "first")
        e = audit.record(None, "second", ["Test:1"])
        self.assertEqual(audit.verify_chain(), 2)
        e.items.all().delete()
        with self.assertRaises(Untrusted):
            audit.verify_chain()
