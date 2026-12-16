"""
Module 6 - Hybrid quantum-resilient secure channel
==================================================
Session link: "Building Quantum Resilience" (hybrid = classical + post-quantum
              together, so if one breaks the other still protects the data).

Final session key = HKDF-SHA256( QKD key  ||  post-quantum shared secret )
Message           = AES-256-GCM(session key)   (AES-256 is Grover-resistant)

Placeholder warning
-------------------
`pqc_secret` stands in for the shared secret of an ML-KEM (FIPS 203) key
exchange.  Here it is random bytes; a real system would get it from a PQC
library such as liboqs.  This is an educational prototype, not production crypto.
"""
import hashlib
import hmac
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .bb84 import BB84Result


class ChannelCompromised(Exception):
    """Raised when BB84 detects an eavesdropper (QBER above threshold)."""


def bits_to_bytes(bits: list[int]) -> bytes:
    s = "".join(map(str, bits))
    s += "0" * (-len(s) % 8)
    return int(s, 2).to_bytes(len(s) // 8, "big") if s else b""


def hkdf_sha256(ikm: bytes, info: bytes, length: int = 32, salt: bytes = b"") -> bytes:
    """RFC 5869 HKDF (extract + expand) using only the standard library."""
    prk = hmac.new(salt or b"\x00" * 32, ikm, hashlib.sha256).digest()
    okm, t, i = b"", b"", 1
    while len(okm) < length:
        t = hmac.new(prk, t + info + bytes([i]), hashlib.sha256).digest()
        okm += t
        i += 1
    return okm[:length]


def derive_session_key(qkd: BB84Result, pqc_secret: bytes) -> bytes:
    if not qkd.secure:
        raise ChannelCompromised(f"BB84 aborted: QBER {qkd.qber:.1%} exceeds threshold")
    return hkdf_sha256(bits_to_bytes(qkd.key_bits) + pqc_secret, b"QuantumShield session key v1")


def encrypt(message: str, key: bytes) -> tuple[bytes, bytes]:
    nonce = os.urandom(12)
    return nonce, AESGCM(key).encrypt(nonce, message.encode(), b"QuantumShield")


def decrypt(nonce: bytes, ciphertext: bytes, key: bytes) -> str:
    return AESGCM(key).decrypt(nonce, ciphertext, b"QuantumShield").decode()
