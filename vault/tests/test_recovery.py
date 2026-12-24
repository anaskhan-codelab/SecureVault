import uuid, tempfile, io
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from django.test import TransactionTestCase
from django.db import connections
from django.core.management import call_command
from vault.models import Event, Loan, Receipt
from vault import audit, lending as svc
from vault.guard import Invalid, Untrusted
from .test_lending import sample


class Resilience(TransactionTestCase):
    def test_checkpoint_tail(self):
        audit.record(None, "first")
        e = audit.record(None, "second")
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "checkpoint"
            p.write_bytes(audit.anchor())
            e.delete()
            with self.assertRaises(Untrusted):
                audit.verify_chain(p)

    def test_reorder(self):
        a = audit.record(None, "one")
        b = audit.record(None, "two")
        Event.objects.filter(pk=a.pk).update(id=10)
        Event.objects.filter(pk=b.pk).update(id=a.pk)
        Event.objects.filter(pk=10).update(id=b.pk)
        with self.assertRaises(Untrusted):
            audit.verify_chain()

    def test_concurrent(self):
        u, o, a = sample()
        svc.transition(o, a.pk, "review")

        def race(fn):
            def worker(_):
                try:
                    fn()
                except Invalid:
                    return False
                finally:
                    connections.close_all()
                return True

            with ThreadPoolExecutor(2) as pool:
                self.assertEqual(sorted(pool.map(worker, range(2))), [False, True])

        race(lambda: svc.transition(o, a.pk, "approved", "test"))
        self.assertEqual(Loan.objects.count(), 1)
        key = uuid.uuid4()
        race(lambda: svc.pay(o, a.pk, 100, key))
        self.assertEqual(Receipt.objects.count(), 1)
        audit.verify_chain()

    def test_restore(self):
        u, o, a = sample()
        svc.transition(o, a.pk, "review")
        a = svc.transition(o, a.pk, "approved", "ok")
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / "restore"
            data = Path(folder) / "data"
            keys = Path(folder) / "keys"
            from django.conf import settings

            (settings.HOME / "files" / "orphan").write_bytes(b"exclude")
            for cmd, file, phrase in [
                ("save", data, "a"),
                ("verify", data, "a"),
                ("keys", keys, "b"),
                ("restore", data, "a"),
                ("recover", keys, "b"),
            ]:
                with patch("getpass.getpass", return_value=phrase * 22):
                    call_command(
                        "backup", cmd, file=file, dest=dest, stdout=io.StringIO()
                    )
            self.assertFalse((dest / "files" / "orphan").exists())
            with self.settings(HOME=dest, KEYS=dest / "keys"):
                self.assertEqual(svc.statement(a)["raw"], 10003)
                self.assertEqual(svc.document_data(a.document_set.first()), b"fixture")
            self.assertTrue((dest / "vault.sqlite3").is_file())
