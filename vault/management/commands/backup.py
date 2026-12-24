"""Encrypted snapshot and recovery kit. Only restore into a new offline directory."""

import getpass, os, io, zipfile, sqlite3, tempfile, uuid
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag
from vault.audit import verify_chain, record


def protect(password, salt):
    return AESGCM(
        Scrypt(salt=salt, length=32, n=2**15, r=8, p=1).derive(password.encode())
    )


def archive(files, password, label):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, f in files:
            z.write(f, name)
    salt, nonce = os.urandom(16), os.urandom(12)
    return salt + nonce + protect(password, salt).encrypt(nonce, buf.getvalue(), label)


def extract(data, password, label, dest):
    raw = protect(password, data[:16]).decrypt(data[16:28], data[28:], label)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for name in z.namelist():
            path = (dest / name).resolve()
            if dest not in path.parents:
                raise CommandError("Bad archive path")
            path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            with path.open("xb") as f:
                f.write(z.read(name))
            path.chmod(0o600)


def check_db(path):
    if not path.is_file():
        raise CommandError("Missing database")
    with sqlite3.connect(path) as db:
        if db.execute("PRAGMA integrity_check").fetchone() != ("ok",):
            raise CommandError("Invalid database")
    db.close()


class Command(BaseCommand):
    def add_arguments(self, p):
        p.add_argument(
            "action", choices=["save", "keys", "verify", "restore", "recover"]
        )
        p.add_argument("--file", type=Path)
        p.add_argument("--dest", type=Path)

    def handle(self, **o):
        kind = o["action"]
        keys = kind in ("keys", "recover")
        label = b"sv-keys" if keys else b"sv-data"
        path = o["file"] or settings.HOME / "backup.bin"
        if keys and not o["file"]:
            raise CommandError("Specify a separate key archive path")
        password = getpass.getpass("Archive passphrase: ")
        if len(password) < 16:
            raise CommandError("Minimum 16 characters")
        home = settings.HOME
        with tempfile.TemporaryDirectory(dir=home) as temp:
            tmp = Path(temp).resolve()
            try:
                if kind in ("save", "keys"):
                    if getpass.getpass("Confirm passphrase: ") != password:
                        raise CommandError("Passphrases differ")
                    verify_chain()
                    record(None, "operator." + kind)
                    if keys:
                        files = [
                            (str(f.relative_to(home)), f)
                            for f in settings.KEYS.rglob("*")
                            if f.is_file()
                        ]
                    else:
                        db = tmp / "vault.sqlite3"
                        copy = sqlite3.connect(db)
                        connection.connection.backup(copy)
                        copy.execute("DELETE FROM django_session")
                        copy.execute("DELETE FROM vault_ticket")
                        copy.commit()
                        # Read immutable file IDs from the same snapshot. Never include
                        # request temp files or encrypted orphans left after rollback.
                        names = [
                            uuid.UUID(row[0]).hex
                            for row in copy.execute("SELECT id FROM vault_document")
                        ]
                        copy.close()
                        check_db(db)
                        files = [("vault.sqlite3", db)] + [
                            ("files/" + name, home / "files" / name)
                            for name in names
                        ]
                        if (home / "checkpoint").exists():
                            files.append(("checkpoint", home / "checkpoint"))
                    raw = archive(files, password, label)
                    extract(raw, password, label, tmp / "validation")
                    if path.exists() and (keys or o["file"]):
                        raise CommandError("Use a fresh path")
                    pending = path.with_name(path.name + ".new")
                    with pending.open("xb") as output:
                        output.write(raw)
                    pending.chmod(0o600)
                    pending.replace(path)
                elif kind == "verify":
                    extract(path.read_bytes(), password, label, tmp)
                    check_db(tmp / "vault.sqlite3")
                else:
                    if not o["dest"]:
                        raise CommandError("Specify an isolated destination")
                    dest = o["dest"].resolve()
                    if (
                        dest == home
                        or settings.BASE in dest.parents
                        or dest == settings.BASE
                        or home in dest.parents
                    ):
                        raise CommandError("Use an external recovery directory")
                    if keys:
                        if (
                            not (dest / "vault.sqlite3").exists()
                            or (dest / "keys").exists()
                        ):
                            raise CommandError("Restore data first, to a new directory")
                    else:
                        dest.mkdir(mode=0o700)
                        (dest / "files").mkdir(mode=0o700)
                    extract(path.read_bytes(), password, label, dest)
                    check_db(dest / "vault.sqlite3")
            except (InvalidTag, ValueError, zipfile.BadZipFile) as exc:
                raise CommandError("Archive authentication failed") from exc
        self.stdout.write(kind + " completed")
