"""Storing and checking PINs safely. Pure Python (no Streamlit), so the migration script can use it too.

A stored PIN looks like   pbkdf2_sha256$200000$<salt>$<hash>
and, when a PIN_PEPPER secret is set,   pbkdf2_sha256p$200000$<salt>$<hash>

* Every PIN gets its own random salt, so two children with the same PIN have different hashes.
* PBKDF2 makes each guess slow. A 4-digit PIN is still small, so the optional PIN_PEPPER (a long random
  secret kept in Streamlit secrets, NOT in the database) is what stops someone who steals only the
  database from guessing every PIN offline. Set it once and never change it: hashes made with a pepper
  can only be checked with the same pepper.
"""
import hashlib
import hmac
import os

ITERATIONS = 200_000
PLAIN = "pbkdf2_sha256"
PEPPERED = "pbkdf2_sha256p"


def _digest(pin, salt_hex, iterations, pepper):
    secret = str(pin).encode("utf-8")
    if pepper:
        secret = hmac.new(str(pepper).encode("utf-8"), secret, hashlib.sha256).digest()
    return hashlib.pbkdf2_hmac("sha256", secret, bytes.fromhex(salt_hex), int(iterations)).hex()


def hash_pin(pin, pepper=""):
    salt = os.urandom(16).hex()
    return f"{PEPPERED if pepper else PLAIN}${ITERATIONS}${salt}${_digest(pin, salt, ITERATIONS, pepper)}"


def verify_pin(pin, stored, pepper=""):
    """True if the PIN matches the stored hash. Never raises."""
    try:
        scheme, iterations, salt, expected = str(stored).split("$")
        if scheme not in (PLAIN, PEPPERED):
            return False
        if scheme == PEPPERED and not pepper:
            print("[inky] a PIN was hashed with a pepper, but PIN_PEPPER is not set")
            return False
        actual = _digest(pin, salt, iterations, pepper if scheme == PEPPERED else "")
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def matches_plain(pin, stored):
    """Compare with an old, unhashed PIN (accounts made before hashing). Constant-time."""
    stored = str(stored or "")
    return bool(stored) and hmac.compare_digest(stored.encode("utf-8"), str(pin).encode("utf-8"))
