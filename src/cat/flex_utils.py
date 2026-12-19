
# ---------------------------------------------------------------------------
# VITA-49 helper
# ---------------------------------------------------------------------------
import struct


def parse_vita(data: bytes):
    """Return (stream_id, class_code, payload) or None if malformed."""
    if len(data) < 4:
        return None
    hdr = struct.unpack(">I", data[:4])[0]
    pkt_type = (hdr >> 28) & 0xF
    has_class = (hdr >> 27) & 1
    has_trailer = (hdr >> 26) & 1
    tsi = (hdr >> 22) & 3
    tsf = (hdr >> 20) & 3
    size = (hdr & 0xFFFF) * 4

    off = 4
    stream_id = None
    if pkt_type in (1, 3):
        if len(data) < off + 4:
            return None
        stream_id = struct.unpack(">I", data[off:off + 4])[0]
        off += 4
    class_code = None
    if has_class:
        if len(data) < off + 8:
            return None
        class_code = struct.unpack(">I", data[off + 4:off + 8])[0] & 0xFFFF
        off += 8
    if tsi:
        off += 4
    if tsf:
        off += 8
    end = size if 0 < size <= len(data) else len(data)
    if has_trailer:
        end -= 4
    return stream_id, class_code, data[off:end]
