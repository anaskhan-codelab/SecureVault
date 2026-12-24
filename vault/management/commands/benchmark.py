"""Local benchmark against disposable synthetic state only."""

import time, statistics, platform, sqlite3, math, secrets, os, sys
from pathlib import Path
import django, cryptography
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from django.contrib.auth.hashers import make_password, check_password
from django.db import transaction
from django.test import Client
from vault.models import User, Application
from vault import crypto, lending
from vault.provision import oaep


class Command(BaseCommand):
    def add_arguments(self, p):
        p.add_argument("--trials", type=int, default=15)

    def handle(self, **opts):
        n = opts["trials"]
        if settings.MODE not in ("dev", "lab") or not 5 <= n <= 100:
            raise CommandError("Use a seeded dev or isolated lab and 5 to 100 trials")
        officer = User.objects.get(username="officer1", role="officer")
        a = Application.objects.filter(
            customer__officer=officer, state="review"
        ).first()
        if not a:
            raise CommandError("Seed one case in review")
        print(
            platform.platform(),
            sys.version.split()[0],
            django.get_version(),
            sqlite3.sqlite_version,
            cryptography.__version__,
        )
        if Path("/proc/cpuinfo").exists():
            print(
                next(
                    (
                        l
                        for l in Path("/proc/cpuinfo").read_text().splitlines()
                        if "model name" in l
                    ),
                    "unknown CPU",
                )
            )
            print(Path("/proc/meminfo").read_text().splitlines()[0])
            for f in ("cpu.max", "memory.max"):
                path = Path("/sys/fs/cgroup") / f
                if path.exists():
                    print(f, path.read_text().strip())
        print(
            "Logical CPUs",
            os.cpu_count(),
            "trials",
            n,
            "customers",
            User.objects.filter(role="customer").count(),
        )
        secret = secrets.token_urlsafe(20)
        encoded = make_password(secret)
        print("Argon2 settings", encoded.split("$")[3])
        v = crypto.current()
        key = secrets.token_bytes(32)
        sym = crypto.AESGCM(key)
        msg = b"x" * 1024
        nonce = secrets.token_bytes(12)
        ciphertext = sym.encrypt(nonce, msg, b"demo")
        priv = crypto.private(crypto.material(v, "wrap"))
        pub = priv.public_key()
        wrapped = pub.encrypt(key, oaep())
        data = {"sample": 1, "decision": "approved"}
        sig = crypto.sign(v, data)

        def approval():
            with transaction.atomic():
                lending.transition(officer, a.pk, "approved", "Benchmark")
                transaction.set_rollback(True)

        client = Client(HTTP_HOST=settings.ALLOWED_HOSTS[0])
        client.force_login(officer)
        session = client.session
        session.update(dict(epoch=officer.epoch, start=time.time(), seen=time.time()))
        session.save()

        def dashboard():
            response = client.get("/dashboard/", secure=True)
            if response.status_code != 200:
                raise CommandError("Dashboard check failed")

        for name, fn in [
            ("Argon2id verification", lambda: check_password(secret, encoded)),
            (
                "AES-256-GCM encrypt 1 KiB",
                lambda: sym.encrypt(secrets.token_bytes(12), msg, b"demo"),
            ),
            (
                "AES-256-GCM decrypt 1 KiB",
                lambda: sym.decrypt(nonce, ciphertext, b"demo"),
            ),
            ("RSA-3072 OAEP wrap", lambda: pub.encrypt(key, oaep())),
            ("RSA-3072 OAEP unwrap", lambda: priv.decrypt(wrapped, oaep())),
            ("RSA-3072 PSS sign", lambda: crypto.sign(v, data)),
            ("RSA-3072 PSS verify", lambda: crypto.verify(v, data, sig)),
            ("Django officer dashboard", dashboard),
            ("Approval with rollback", approval),
        ]:
            fn()
            results = []
            for _ in range(n):
                start = time.perf_counter_ns()
                fn()
                results.append((time.perf_counter_ns() - start) / 1e6)
            print(
                f"{name:32} median {statistics.median(results):10.5f} ms   p95 {sorted(results)[math.ceil(n * 0.95) - 1]:10.5f} ms"
            )
        client.logout()
