from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.core.management import call_command
from django.db import connection


class Command(BaseCommand):
    def add_arguments(self, p):
        p.add_argument("--confirm", required=True)

    def handle(self, **o):
        if (
            settings.MODE != "dev"
            or (settings.KEYS / "mode").read_text() != "dev"
            or o["confirm"] != "ERASE-DEMO"
            or connection.settings_dict["NAME"] != settings.HOME / "vault.sqlite3"
        ):
            raise CommandError("Refusing reset")
        call_command("flush", interactive=False)
        for f in (settings.HOME / "files").iterdir():
            if f.is_file() and len(f.name) == 32:
                f.unlink()
        (settings.HOME / "checkpoint").unlink(missing_ok=True)
        self.stdout.write("Demo records cleared. Retained keys and encrypted backups.")
