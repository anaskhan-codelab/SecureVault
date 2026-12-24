"""Check Git's index, or a release ZIP from git archive, before sharing it."""

import argparse
import re
import subprocess
import zipfile
from pathlib import PurePosixPath


def check(name, data):
    path = PurePosixPath(name)
    sensitive_dirs = {
        ".git",
        ".venv",
        "__pycache__",
        "keys",
        "uploads",
        "private",
        "node_modules",
    }
    suffixes = (
        ".key",
        ".pem",
        ".p12",
        ".log",
        ".sqlite",
        ".sqlite3",
        ".db",
        ".credentials",
        ".pyc",
        ".secret",
        ".bak",
        ".bin",
        ".pcap",
        ".pcapng",
        ".zip",
        ".bundle",
    )
    bad = (
        path.is_absolute()
        or ".." in path.parts
        or bool(set(path.parts) & sensitive_dirs)
        or (path.name.startswith(".env") and path.name != ".env.example")
        or path.name.endswith(suffixes)
        or path.name in {"checkpoint", "django", "audit", "wrapped", "sign", "wrap"}
        or data.startswith(b"SQLite format 3")
        or re.search(
            rb"-----BEGIN (?:RSA |EC |OPENSSH |ENCRYPTED )?PRIVATE KEY-----", data
        )
        or re.search(rb"(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]{32,}", data)
        or re.search(rb"otpauth://totp/.{0,130}\?secret=[A-Z2-7]{16,}", data)
    )
    if bad:
        raise SystemExit("Review excluded or sensitive item: " + name)


def scan():
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", nargs="?")
    args = parser.parse_args()
    count = 0
    if args.archive:
        with zipfile.ZipFile(args.archive) as source:
            for item in source.infolist():
                if not item.is_dir():
                    check(item.filename, source.read(item))
                    count += 1
    else:
        entries = subprocess.check_output(["git", "ls-files", "-z", "--stage"])
        for row in entries.split(b"\0"):
            if not row:
                continue
            meta, raw = row.split(b"\t", 1)
            mode, obj, stage = meta.split()
            if mode not in [b"100644", b"100755"] or stage != b"0":
                raise SystemExit("Review non-regular or conflicted entry")
            check(
                raw.decode(),
                subprocess.check_output(["git", "cat-file", "blob", obj.decode()]),
            )
            count += 1
    if not count:
        raise SystemExit("No packaged files")
    print(f"Checked {count} files for restricted paths and known secret patterns.")


if __name__ == "__main__":
    scan()
