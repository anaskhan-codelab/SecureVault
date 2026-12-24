"""Versioned envelopes bind ciphertext to its row and purpose."""

import base64, hashlib, json, secrets
from functools import lru_cache
from django.conf import settings
from cryptography.exceptions import InvalidTag, InvalidSignature
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.asymmetric import padding
from .provision import oaep
from .guard import Untrusted
from .models import KeyVersion


def canonical(data):
    return json.dumps(
        data, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode()


def current():
    return int((settings.KEYS / "current").read_text())


def material(version, name):
    return (settings.KEYS / str(int(version)) / name).read_bytes()


@lru_cache(maxsize=12)
def private(raw):
    return serialization.load_pem_private_key(raw, password=None)


def public(v, name):
    return serialization.load_pem_public_key(material(v, name + ".pub"))


@lru_cache(maxsize=4)
def unwrap(wrapped, raw):
    return private(raw).decrypt(wrapped, oaep())


def aes(v):
    return AESGCM(unwrap(material(v, "wrapped"), material(v, "wrap")))


def seal(context, value):
    v = current()
    KeyVersion.objects.get_or_create(
        version=v,
        defaults={"fingerprint": hashlib.sha256(material(v, "sign.pub")).hexdigest()},
    )
    nonce = secrets.token_bytes(12)
    ciphertext = aes(v).encrypt(nonce, canonical(value), canonical([1, v, context]))
    return str(v) + "." + base64.b64encode(nonce + ciphertext).decode()


def unseal(context, blob):
    try:
        prefix, encoded = blob.split(".", 1)
        v = int(prefix)
        data = base64.b64decode(encoded, validate=True)
        return json.loads(
            aes(v).decrypt(data[:12], data[12:], canonical([1, v, context]))
        )
    except (InvalidTag, ValueError, TypeError, OverflowError) as exc:
        raise Untrusted from exc


def pss():
    return padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=32)


def sign(v, payload):
    return private(material(v, "sign")).sign(canonical(payload), pss(), hashes.SHA256())


def verify(v, payload, signature):
    try:
        public(v, "sign").verify(signature, canonical(payload), pss(), hashes.SHA256())
    except (ValueError, InvalidSignature) as exc:
        raise Untrusted from exc
