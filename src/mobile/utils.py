
from datetime import datetime, timezone
import hashlib
import hmac
import json
import os
import socket

from fs.data_file import DataFile
from bands import Bands, is_freq_in_band as _checker


TOKENS_FILE = DataFile("paired_devices.json").full_path


def get_mobile_ip():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(("192.0.2.1", 9))
            address = probe.getsockname()[0]
            return address if not address.startswith("127.") else None
        except OSError:
            return None


def token_to_six_digit_code(token: str, salt: bytes = b"") -> str:
    digest = hmac.new(salt, token.encode("utf-8"), hashlib.sha256).digest()
    offset = digest[-1] & 0x0F
    code_int = (
        ((digest[offset] & 0x7F) << 24)
        | ((digest[offset + 1] & 0xFF) << 16)
        | ((digest[offset + 2] & 0xFF) << 8)
        | (digest[offset + 3] & 0xFF)
    ) % 1_000_000
    return f"{code_int:06d}"


def is_freq_in_band(freq: str, band_id: int) -> bool:
    band = Bands(band_id)
    return _checker(freq, band)


def load_tokens():
    if not os.path.exists(TOKENS_FILE):
        return {}
    with open(TOKENS_FILE, "r") as f:
        return json.load(f)


def save_tokens(tokens):
    with open(TOKENS_FILE, "w") as f:
        json.dump(tokens, f, indent=2)


def is_authenticated(token) -> bool:
    tokens = load_tokens()

    if token not in tokens:
        return False
    else:
        return True


def add_token(permanent_token, user_agent, remote_addr):
    tokens = load_tokens()
    tokens[permanent_token] = {
        "paired_at": datetime.now(tz=timezone.utc).isoformat(),
        "user_agent": user_agent if user_agent else "Unknown Agent",
        "last_seen": datetime.now(timezone.utc).isoformat(),
        "remote_addr": remote_addr
    }
    save_tokens(tokens)


def update_token(token, remote_addr):
    tokens = load_tokens()

    device = tokens.get(token)
    if device:
        device['last_seen'] = datetime.now(timezone.utc).isoformat()
        device['remote_addr'] = remote_addr
        save_tokens(tokens)
    else:
        raise KeyError("No token found to update")
