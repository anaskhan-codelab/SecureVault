import hashlib
from django.core.management.base import BaseCommand
from vault import crypto
from vault.guard import Untrusted


class Command(BaseCommand):
    def handle(self, **options):
        v = crypto.current()
        data = {"schema": 1, "case": 100, "decision": "approved", "demo": True}
        payload = crypto.canonical(data)
        self.stdout.write(payload.decode())
        self.stdout.write("SHA-256 " + hashlib.sha256(payload).hexdigest())
        wrapped = crypto.seal("demo:100", data)
        if crypto.unseal("demo:100", wrapped) != data:
            raise RuntimeError("Round trip failed")
        self.stdout.write(f"AES-GCM round trip with OAEP-unwrapped key {v}")
        sig = crypto.sign(v, data)
        crypto.verify(v, data, sig)
        self.stdout.write(f"RSA-PSS verified ({len(sig)} bytes)")
        try:
            crypto.verify(v, {**data, "decision": "rejected"}, sig)
        except Untrusted:
            self.stdout.write("Modified copy rejected")
        else:
            raise RuntimeError("Tampering missed")
