"""Offline key installation. Never invoked automatically by the web service."""

import os, secrets, sys
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import serialization as ser, hashes

BASE = Path(__file__).resolve().parents[1]
MODE = os.getenv("SV_MODE", "dev")
HOME = Path(os.getenv("SV_HOME", Path.home() / (".securevault-" + MODE))).resolve()
if MODE not in ("dev", "lab", "hosted", "test") or HOME == BASE or BASE in HOME.parents:
    raise RuntimeError("Choose an external SV_HOME and valid mode")


def oaep():
    return padding.OAEP(
        mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None
    )


def write(path, data):
    with path.open("xb") as f:
        f.write(data)
    path.chmod(0o600)


def install(root, mode, rotate=False):
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    keys = root / "keys"
    if not rotate:
        if any(root.iterdir()):
            raise ValueError("Initialize only an empty directory")
        keys.mkdir(mode=0o700)
        (root / "files").mkdir(mode=0o700)
        write(keys / "mode", mode.encode())
        write(keys / "django", secrets.token_urlsafe(64).encode())
        write(keys / "audit", secrets.token_bytes(32))
        version = 1
    else:
        if (keys / "mode").read_text() != mode:
            raise ValueError("Wrong installation")
        version = int((keys / "current").read_text()) + 1
    folder = keys / str(version)
    folder.mkdir(mode=0o700)
    for purpose in ("sign", "wrap"):
        key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
        write(
            folder / purpose,
            key.private_bytes(
                ser.Encoding.PEM, ser.PrivateFormat.PKCS8, ser.NoEncryption()
            ),
        )
        write(
            folder / (purpose + ".pub"),
            key.public_key().public_bytes(
                ser.Encoding.PEM, ser.PublicFormat.SubjectPublicKeyInfo
            ),
        )
        if purpose == "wrap":
            write(
                folder / "wrapped",
                key.public_key().encrypt(secrets.token_bytes(32), oaep()),
            )
    write(keys / "next", str(version).encode())
    (keys / "next").replace(keys / "current")


if __name__ == "__main__":
    if sys.argv[1:] not in (["init"], ["rotate"]):
        sys.exit("Use python -m vault.provision init or rotate")
    install(HOME, MODE, sys.argv[1] == "rotate")
    print("Private installation prepared. Restart any running workers.")
