"""
FlexRadio native API client (SmartSDR TCP API, port 4992)

  * discover() - find Flex radios via UDP discovery broadcasts

This is AI code, but pretty straight forward. It opens up a UDP socket on the
default port 4992 which is the flex discovery mechanism. It then parses packets
for a few seconds looking for IP addresses.
"""

# ---------------------------------------------------------------------------
# UDP discovery
# ---------------------------------------------------------------------------
import socket
import time
from typing import Dict, List, Optional
import logging as L

from cat.flex_utils import parse_vita

log = L.getLogger(__name__)

DISCOVERY_PORT = 4992


def _p(debug: bool, msg: str):
    if debug:
        log.debug(msg)


def _discovery_socket(debug=False) -> socket.socket:
    _p(debug, 'opening discovery socket...')

    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    if hasattr(socket, "SO_REUSEPORT"):
        try:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
        except OSError as ose:
            _p(debug, f'error on setsockopt {ose}')
            pass
    s.bind(("", DISCOVERY_PORT))
    _p(debug, f'discovery socket bound {s}')
    return s


def _parse_discovery(data: bytes, debug=False) -> Optional[Dict[str, str]]:
    parsed = parse_vita(data)
    if not parsed:
        _p(debug, 'vita packet not parsed')
        return None

    _p(debug, f'parsed vita pkt {parsed}')
    text = parsed[2].decode("ascii", errors="replace").strip("\x00 \r\n")

    _p(debug, f'parsed vita text {text}')
    info = {}
    for token in text.split():
        k, sep, v = token.partition("=")
        if sep:
            info[k] = v
    return info if "ip" in info else None


def discover(timeout: float = 3.0, debug=False) -> List[Dict[str, str]]:
    """Listen for discovery broadcasts for `timeout` seconds."""
    found: Dict[str, Dict[str, str]] = {}

    sock = _discovery_socket(debug)
    sock.settimeout(0.5)

    end = time.time() + timeout

    try:
        _p(debug, 'starting receive loop...')
        while time.time() < end:
            try:
                data, _ = sock.recvfrom(4096)
            except socket.timeout:
                continue
            info = _parse_discovery(data, debug)
            if info:
                _p(debug, f'found discovery pkt {info}')
                found[info.get("serial", info["ip"])] = info
    finally:
        sock.close()
        _p(debug, 'socket closed')

    return list(found.values())
