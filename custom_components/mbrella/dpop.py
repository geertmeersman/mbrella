"""DPoP (Demonstrating Proof of Possession) proof generation for Mbrella."""

from __future__ import annotations

import base64
import hashlib
import json
import time
import uuid

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def generate_dpop_keypair() -> tuple[str, str]:
    """Generate an EC P-256 keypair, return (private_pem, public_jwk_json)."""
    key = ec.generate_private_key(ec.SECP256R1())
    private_pem = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()
    pub = key.public_key().public_numbers()
    jwk = {
        "kty": "EC",
        "crv": "P-256",
        "x": _b64url(pub.x.to_bytes(32, "big")),
        "y": _b64url(pub.y.to_bytes(32, "big")),
    }
    return private_pem, json.dumps(jwk, separators=(",", ":"))


def generate_dpop_proof(
    private_pem: str,
    public_jwk_json: str,
    http_method: str,
    http_url: str,
    access_token: str | None = None,
    nonce: str | None = None,
) -> str:
    """Generate a DPoP proof JWT (ES256) for the given request."""
    key = serialization.load_pem_private_key(private_pem.encode(), password=None)
    jwk = json.loads(public_jwk_json)

    header = _b64url(
        json.dumps(
            {"typ": "dpop+jwt", "alg": "ES256", "jwk": jwk}, separators=(",", ":")
        ).encode()
    )

    payload: dict = {
        "jti": str(uuid.uuid4()),
        "htm": http_method.upper(),
        "htu": _clean_url(http_url),
        "iat": int(time.time()),
    }
    if access_token:
        payload["ath"] = _b64url(hashlib.sha256(access_token.encode()).digest())
    if nonce:
        payload["nonce"] = nonce

    body = _b64url(json.dumps(payload, separators=(",", ":")).encode())
    signing_input = f"{header}.{body}".encode()

    der_sig = key.sign(signing_input, ec.ECDSA(hashes.SHA256()))
    r, s = decode_dss_signature(der_sig)
    raw_sig = r.to_bytes(32, "big") + s.to_bytes(32, "big")

    return f"{header}.{body}.{_b64url(raw_sig)}"


def _clean_url(url: str) -> str:
    """Strip query string and fragment from URL."""
    return url.split("?")[0].split("#")[0]
