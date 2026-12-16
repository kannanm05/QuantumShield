"""
Module 6 - Hybrid quantum-resilient secure channel
==================================================
Session link: "Building Quantum Resilience" (hybrid = classical + post-quantum
              together, so if one breaks the other still protects the data).

Final session key = HKDF-SHA256( QKD key  ||  post-quantum shared secret )
Message           = AES-256-GCM(session key)   (AES-256 is Grover-resistant)

ML-KEM-768 (FIPS 203) is used for an actual key-encapsulation demonstration.
The surrounding BB84 simulator remains simplified and this whole example is
not a production protocol: it lacks BB84 reconciliation, authenticated classical
communication, finite-key security analysis, and a reviewed protocol design.
"""
import hashlib
import hmac
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
try:
    from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM768PrivateKey
except ImportError:  # older local environments; requirements.txt installs a supporting release
    MLKEM768PrivateKey = None

from .bb84 import BB84Result


class ChannelCompromised(Exception):
    """Raised when BB84 detects an eavesdropper (QBER above threshold)."""


def bits_to_bytes(bits: list[int]) -> bytes:
    s = "".join(map(str, bits))
    s += "0" * (-len(s) % 8)
    return int(s, 2).to_bytes(len(s) // 8, "big") if s else b""


def hkdf_sha256(ikm: bytes, info: bytes, length: int = 32, salt: bytes = b"") -> bytes:
    """RFC 5869 HKDF (extract + expand) using only the standard library."""
    if not isinstance(ikm, bytes) or not ikm:
        raise ValueError("ikm must be non-empty bytes")
    if not isinstance(info, bytes) or not isinstance(salt, bytes):
        raise TypeError("info and salt must be bytes")
    if not isinstance(length, int) or isinstance(length, bool) or not 1 <= length <= 255 * 32:
        raise ValueError("length must be between 1 and 8160 bytes")
    prk = hmac.new(salt or b"\x00" * 32, ikm, hashlib.sha256).digest()
    okm, t, i = b"", b"", 1
    while len(okm) < length:
        t = hmac.new(prk, t + info + bytes([i]), hashlib.sha256).digest()
        okm += t
        i += 1
    return okm[:length]


def derive_session_key(qkd: BB84Result, pqc_secret: bytes) -> bytes:
    if not isinstance(qkd, BB84Result):
        raise TypeError("qkd must be a BB84Result")
    if not qkd.accepted_for_demo:
        raise ChannelCompromised(f"BB84 demo aborted: QBER {qkd.qber:.1%} exceeds demo threshold")
    if not isinstance(pqc_secret, bytes) or len(pqc_secret) != 32:
        raise ValueError("ML-KEM-768 shared secret must be 32 bytes")
    if not qkd.key_bits or any(bit not in (0, 1) for bit in qkd.key_bits):
        raise ValueError("BB84 demo key must contain at least one bit, each 0 or 1")
    return hkdf_sha256(bits_to_bytes(qkd.key_bits) + pqc_secret, b"QuantumShield session key v1")


def mlkem768_exchange() -> tuple[bytes, bytes, bytes]:
    """Simulate Bob encapsulating and Alice decapsulating an ML-KEM-768 secret.

    Returns (ciphertext, Bob's shared secret, Alice's shared secret).
    This is a local classroom exchange; it does not authenticate Alice's public key.
    """
    if MLKEM768PrivateKey is None:
        raise RuntimeError("ML-KEM-768 needs cryptography>=48.0.0; install requirements.txt")
    alice_private = MLKEM768PrivateKey.generate()
    bob_secret, ciphertext = alice_private.public_key().encapsulate()
    alice_secret = alice_private.decapsulate(ciphertext)
    return ciphertext, bob_secret, alice_secret


def encrypt(message: str, key: bytes) -> tuple[bytes, bytes]:
    if not isinstance(message, str):
        raise TypeError("message must be a string")
    if not isinstance(key, bytes) or len(key) != 32:
        raise ValueError("AES-256-GCM key must be exactly 32 bytes")
    nonce = os.urandom(12)
    return nonce, AESGCM(key).encrypt(nonce, message.encode(), b"QuantumShield")


def decrypt(nonce: bytes, ciphertext: bytes, key: bytes) -> str:
    if not isinstance(nonce, bytes) or len(nonce) != 12:
        raise ValueError("AES-GCM nonce must be 12 bytes")
    if not isinstance(ciphertext, bytes) or not isinstance(key, bytes) or len(key) != 32:
        raise ValueError("ciphertext must be bytes and AES-256-GCM key must be exactly 32 bytes")
    return AESGCM(key).decrypt(nonce, ciphertext, b"QuantumShield").decode()
