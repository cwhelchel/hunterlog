"""
FlexRadio native API client (SmartSDR TCP API, port 4992)

  * FlexClient      - TCP command/status connection with auto-reconnect,
                      meter listing, and per-meter subscriptions
                      (values arrive as VITA-49 over UDP)

This is AI code, it's overly wrought IMO but it works to get SWR meter.                       
"""

import socket
import struct
import threading
import time
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional

from cat.flex_discovery import discover
from cat.flex_utils import parse_vita

DISCOVERY_PORT = 4992
METER_STREAM_ID = 0x00000700


@dataclass
class Meter:
    id: int
    source: str = ""        # e.g. "TX-", "SLC", "RAD", "COD-"
    num: int = 0
    name: str = ""          # e.g. "SWR", "FWDPWR", "LEVEL"
    low: float = 0.0
    hi: float = 0.0
    desc: str = ""
    unit: str = ""
    fps: int = 0
    value: Optional[float] = None


def scale_meter(raw: int, unit: str) -> float:
    """Convert raw int16 meter data to engineering units (per FlexLib)."""
    u = unit.lower()
    if u in ("volts", "amps"):
        return raw / 256.0
    if u in ("degc", "degf"):
        return raw / 64.0
    if u in ("dbm", "dbfs", "db", "swr"):
        return raw / 128.0
    return float(raw)


@dataclass
class _Target:
    """A meter we want to subscribe to, resolved by name/source each connect."""
    name: str
    source: Optional[str]
    num: Optional[int]
    callback: Callable[[Meter, float], None]
    min_interval: float
    last_call: float = 0.0
    meter_id: Optional[int] = None


class FlexClient:
    """
    Client for the FlexRadio native SmartSDR TCP and UDP APIs.

    The client maintains a TCP command and status connection, periodically
    sends keepalives, and optionally reconnects after a connection failure.
    Meter values are received over a dynamically allocated local UDP port.

    :param host: IP address or hostname of the FlexRadio.
    :param port: SmartSDR TCP API port.
    :param program: Application name sent during the radio handshake.
    :param auto_reconnect: Whether to retry the TCP connection after a failure.
    :param timeout: Maximum time in seconds to wait for commands and startup.

    :ivar on_status: Callback invoked with status object and property values.
    :ivar on_message: Callback invoked with response codes and messages.
    :ivar on_connect: Callback invoked after a successful radio handshake.
    :ivar on_disconnect: Callback invoked when an established connection closes.
    :ivar on_meter_list: Callback invoked with the radio's current meter definitions.
    :ivar meters: Meter definitions keyed by meter ID.
    :ivar connected: True while the TCP connection is established.
    """

    def __init__(self, host: str, port: int = 4992, program: str = "PyFlex",
                 auto_reconnect: bool = True, timeout: float = 5.0):
        self.host, self.port = host, port
        self.program = program
        self.auto_reconnect = auto_reconnect
        self.timeout = timeout

        # Callbacks run on the reader thread: don't wait for command
        # responses inside them (use wait=False).
        self.on_status: Optional[Callable[[str, Dict[str, str]], None]] = None
        self.on_message: Optional[Callable[[str, str], None]] = None
        self.on_connect: Optional[Callable[[], None]] = None
        self.on_disconnect: Optional[Callable[[], None]] = None
        self.on_meter_list: Optional[Callable[[List[Meter]], None]] = None

        self.version: Optional[str] = None
        self.handle: Optional[str] = None
        self.meters: Dict[int, Meter] = {}

        self._sock: Optional[socket.socket] = None
        self._udp: Optional[socket.socket] = None
        self._udp_port = 0
        self._connected = threading.Event()
        self._stop = threading.Event()

        self._seq = 0
        self._lock = threading.Lock()
        self._pending: Dict[int, dict] = {}
        # non-meter subs, replayed on reconnect
        self._subs: List[str] = []
        # meter subs, re-resolved on reconnect
        self._targets: List[_Target] = []

    # -- lifecycle ----------------------------------------------------------
    def start(self, wait: bool = True):
        self._open_udp()
        threading.Thread(target=self._supervisor, daemon=True).start()
        threading.Thread(target=self._udp_loop, daemon=True).start()
        threading.Thread(target=self._ping_loop, daemon=True).start()
        if wait and not self._connected.wait(self.timeout * 2):
            raise TimeoutError(f"Could not connect to {self.host}:{self.port}")

    def stop(self):
        self._stop.set()
        self._close_tcp()
        if self._udp:
            self._udp.close()

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *exc):
        self.stop()

    @property
    def connected(self) -> bool:
        return self._connected.is_set()

    # -- commands & subscriptions ---------------------------------------------
    def send_command(self, command: str, wait: bool = True) -> Optional[dict]:
        """Returns {"code": int, "message": str} when wait=True (0 = success)."""
        if not self._sock:
            raise ConnectionError("Not connected")
        with self._lock:
            self._seq += 1
            seq = self._seq
        entry = {"event": threading.Event(), "response": None}
        if wait:
            self._pending[seq] = entry
        self._sock.sendall(f"C{seq}|{command}\n".encode("ascii"))
        if not wait:
            return None
        if not entry["event"].wait(self.timeout):
            self._pending.pop(seq, None)
            raise TimeoutError(f"No response to: {command}")
        self._pending.pop(seq, None)
        return entry["response"]

    def subscribe(self, topic: str):
        """Non-meter topics, e.g. 'slice all', 'tx all'. Replayed on reconnect."""
        cmd = f"sub {topic}"
        if cmd not in self._subs:
            self._subs.append(cmd)
        if self.connected:
            self.send_command(cmd, wait=False)

    def list_meters(self) -> List[Meter]:
        """Ask the radio for its meter definitions (blocking; not from a callback)."""
        resp = self.send_command("meter list")
        if resp and resp["code"] == 0 and resp["message"]:
            self._parse_meter_body(resp["message"])
        return sorted(self.meters.values(), key=lambda m: m.id)

    def subscribe_meter(self, callback: Callable[[Meter, float], None], *,
                        name: str, source: Optional[str] = None,
                        num: Optional[int] = None, min_interval: float = 0.0):
        """
        Subscribe to ONE meter (e.g. name="SWR", source="TX-").
        The meter ID is looked up from the radio's meter list on every
        connect, since IDs can change between sessions.
        """
        target = _Target(name, source, num, callback, min_interval)
        self._targets.append(target)
        if self.connected:
            threading.Thread(target=self._resolve_targets, daemon=True).start()

    # -- connection supervisor -------------------------------------------------
    def _supervisor(self):
        while not self._stop.is_set():
            try:
                self._sock = socket.create_connection(
                    (self.host, self.port), self.timeout)
                self._sock.settimeout(None)
                self._read_loop()
            except OSError:
                pass
            was_connected = self._connected.is_set()
            self._connected.clear()
            self.meters.clear()
            for t in self._targets:
                t.meter_id = None
            self._close_tcp()
            if was_connected and self.on_disconnect:
                self.on_disconnect()
            if not self.auto_reconnect:
                break
            self._stop.wait(3.0)

    def _close_tcp(self):
        s, self._sock = self._sock, None
        if s:
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            s.close()

    def _read_loop(self):
        buf = b""
        while not self._stop.is_set():
            data = self._sock.recv(4096)
            if not data:
                return
            buf += data
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                text = line.decode("ascii", errors="replace").strip()
                if text:
                    self._handle_line(text)

    # -- TCP line handling -----------------------------------------------------
    def _handle_line(self, line: str):
        kind, rest = line[0], line[1:]

        if kind == "V":
            self.version = rest
        elif kind == "H":
            self.handle = rest
            self._handshake()
        elif kind == "R":
            parts = rest.split("|", 2)
            try:
                seq = int(parts[0])
                entry = self._pending.get(seq)
                if entry:
                    entry["response"] = {"code": int(parts[1], 16),
                                         "message": parts[2] if len(parts) > 2 else ""}
                    entry["event"].set()
            except (ValueError, IndexError):
                pass
        elif kind == "S":
            _, _, status = rest.partition("|")
            self._handle_status(status)
        elif kind == "M":
            code, _, text = rest.partition("|")
            if self.on_message:
                self.on_message(code, text)

    def _handshake(self):
        # Reader thread: never wait for responses here.
        self.send_command(f"client program {self.program}", wait=False)
        self.send_command(f"client udpport {self._udp_port}", wait=False)
        self.send_command("keepalive enable", wait=False)
        for cmd in self._subs:
            self.send_command(cmd, wait=False)
        self._connected.set()
        if self.on_connect:
            self.on_connect()
        # Meter listing needs to wait for a response, so use a worker thread.
        threading.Thread(target=self._resolve_targets, daemon=True).start()

    def _resolve_targets(self):
        try:
            meters = self.list_meters()
            if self.on_meter_list:
                self.on_meter_list(meters)
            for t in self._targets:
                m = self._match(t)
                if m is None:
                    if self.on_message:
                        self.on_message(
                            "local", f"Meter not found: {t.source}/{t.name}")
                    continue
                t.meter_id = m.id
                self.send_command(f"sub meter {m.id}", wait=False)
        except (TimeoutError, ConnectionError, OSError):
            pass

    @staticmethod
    def _match_fields(m: Meter, name, source, num) -> bool:
        return (m.name.upper() == name.upper() and
                (source is None or m.source.upper() == source.upper()) and
                (num is None or m.num == num))

    def _match(self, t: _Target) -> Optional[Meter]:
        for m in self.meters.values():
            if self._match_fields(m, t.name, t.source, t.num):
                return m
        return None

    def _handle_status(self, status: str):
        if status.startswith("meter "):
            self._parse_meter_body(status[6:])
            return
        obj_parts, props = [], {}
        for t in status.split():
            k, sep, v = t.partition("=")
            if sep:
                props[k] = v
            elif not props:
                obj_parts.append(t)
        if self.on_status:
            self.on_status(" ".join(obj_parts), props)

    def _parse_meter_body(self, body: str):
        words = body.split()
        if len(words) == 2 and words[1] == "removed":
            if words[0].isdigit():
                self.meters.pop(int(words[0]), None)
            return
        fields: Dict[int, Dict[str, str]] = {}
        for item in body.split("#"):
            key, sep, val = item.partition("=")
            mid, dot, k = key.partition(".")
            if sep and dot and mid.strip().isdigit():
                fields.setdefault(int(mid), {})[k.strip()] = val
        for mid, f in fields.items():
            m = self.meters.setdefault(mid, Meter(id=mid))
            m.source = f.get("src", m.source)
            m.name = f.get("nam", m.name)
            m.desc = f.get("desc", m.desc)
            m.unit = f.get("unit", m.unit)
            try:
                m.num = int(f.get("num", m.num))
                m.low = float(f.get("low", m.low))
                m.hi = float(f.get("hi", m.hi))
                m.fps = int(f.get("fps", m.fps))
            except ValueError:
                pass

    # -- UDP meter stream ----------------------------------------------------------
    def _open_udp(self):
        self._udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._udp.bind(("", 0))
        self._udp.settimeout(1.0)
        self._udp_port = self._udp.getsockname()[1]

    def _udp_loop(self):
        while not self._stop.is_set():
            try:
                data, _ = self._udp.recvfrom(65535)
            except socket.timeout:
                continue
            except OSError:
                break
            parsed = parse_vita(data)
            if not parsed or parsed[0] != METER_STREAM_ID:
                continue
            payload = parsed[2]
            payload = payload[:len(payload) // 4 * 4]
            now = time.time()
            for meter_id, raw in struct.iter_unpack(">Hh", payload):
                m = self.meters.get(meter_id)
                if not m:
                    continue
                m.value = scale_meter(raw, m.unit)
                for t in self._targets:
                    if t.meter_id == meter_id and now - t.last_call >= t.min_interval:
                        t.last_call = now
                        t.callback(m, m.value)

    # -- keepalive -------------------------------------------------------------------
    def _ping_loop(self):
        while not self._stop.wait(5.0):
            if self.connected:
                try:
                    self.send_command("ping", wait=False)
                except OSError:
                    pass


# ---------------------------------------------------------------------------
# Example
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("Searching for radios...")
    radios = discover(timeout=4)
    if not radios:
        raise SystemExit(
            "No radios found (check network / firewall for UDP 4992)")
    for r in radios:
        print(f"  {r.get('model')} '{r.get('nickname')}' {r['ip']} "
              f"fw {r.get('version')} status={r.get('status')}")
    radio = radios[0]

    client = FlexClient(radio["ip"], int(
        radio.get("port", 4992)), program="PyFlexDemo")

    client.on_connect = lambda: print("Connected, handle", client.handle)
    client.on_disconnect = lambda: print("Disconnected - will retry")
    client.on_message = lambda code, text: print(f"[MSG] {code}: {text}")

    def print_meters(meters):
        print(f"\n{len(meters)} meters available:")
        print(
            f"  {'ID':>4}  {'SRC':<5} {'NUM':>3}  {'NAME':<12} {'UNIT':<6} {'LOW':>8} {'HIGH':>8}  DESC")
        for m in meters:
            print(f"  {m.id:>4}  {m.source:<5} {m.num:>3}  {m.name:<12} {m.unit:<6} "
                  f"{m.low:>8.1f} {m.hi:>8.1f}  {m.desc}")
        print()

    client.on_meter_list = print_meters

    # Subscribe to the SWR meter ONLY
    client.subscribe_meter(lambda m, v: print(f"SWR {v:5.2f}"),
                           name="SWR", source="TX-", min_interval=0.25)

    client.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        client.stop()
