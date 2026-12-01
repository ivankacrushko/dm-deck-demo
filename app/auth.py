"""Role-based authentication and token management for DM Deck.

Roles
------
dm          Full panel (requires PIN).
soundboard  Mobile audio controller (requires PIN).
player      Read-only Table Display (no PIN).

Token strategy (demo-grade, not cryptographic):
  A valid token is a HMAC-SHA256 hex-digest of  <role>:<DM_PIN>  signed with
  DM_PIN as key.  Tokens are generated once per login and stored in the
  client's localStorage; the backend verifies them on every protected request
  / WS upgrade.
"""

from __future__ import annotations

import hashlib
import hmac
import os

DM_PIN: str = os.environ.get("DM_PIN", "1234")

ROLE_REQUIRES_PIN: set[str] = {"dm", "soundboard"}
VALID_ROLES: set[str] = {"dm", "soundboard", "player"}


def _sign(role: str) -> str:
    """Return a deterministic HMAC token for <role> authenticated against DM_PIN."""
    msg = f"{role}:{DM_PIN}".encode()
    return hmac.new(DM_PIN.encode(), msg, hashlib.sha256).hexdigest()


# Pre-compute valid tokens at startup (they depend only on DM_PIN)
VALID_TOKENS: dict[str, str] = {
    "dm": _sign("dm"),
    "soundboard": _sign("soundboard"),
}


def verify_token(role: str, token: str) -> bool:
    """Return True when the token is valid for the given role."""
    if role not in ROLE_REQUIRES_PIN:
        return True  # player role needs no token
    expected = VALID_TOKENS.get(role)
    if not expected:
        return False
    return hmac.compare_digest(token, expected)


def generate_token(role: str, pin: str) -> str | None:
    """Return the token for <role> when the supplied PIN matches DM_PIN, else None."""
    if pin != DM_PIN:
        return None
    return VALID_TOKENS.get(role)
