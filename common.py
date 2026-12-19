"""Project-link coding: saved inputs packed into a short web token (used by ui_common.py)."""

import base64
import json
import zlib


def encode_project_state(values: dict) -> str:
    raw = json.dumps(values, separators=(",", ":"), sort_keys=True, default=str).encode("utf-8")
    return base64.urlsafe_b64encode(zlib.compress(raw, 9)).decode("ascii")


def decode_project_state(token: str) -> dict:
    token = token.strip()
    raw = zlib.decompress(base64.urlsafe_b64decode(token + "=" * (-len(token) % 4)))
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("not a project state")
    return data
