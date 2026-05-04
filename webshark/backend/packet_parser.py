from __future__ import annotations

import csv
from io import StringIO

from backend.models import PacketRecord


TSHARK_FIELDS = [
    "frame.number",
    "frame.time_relative",
    "ip.src",
    "ipv6.src",
    "ip.dst",
    "ipv6.dst",
    "_ws.col.Protocol",
    "frame.len",
    "_ws.col.Info",
    "tcp.srcport",
    "tcp.dstport",
    "udp.srcport",
    "udp.dstport",
]


def build_fields_args() -> list[str]:
    args = ["-T", "fields", "-E", "header=n", "-E", "separator=|", "-E", "quote=d"]
    for field in TSHARK_FIELDS:
        args.extend(["-e", field])
    return args


def parse_packet_line(line: str) -> PacketRecord | None:
    raw = line.strip()
    if not raw:
        return None

    row = next(csv.reader(StringIO(raw), delimiter="|", quotechar='"'))
    if len(row) < len(TSHARK_FIELDS):
        row.extend([""] * (len(TSHARK_FIELDS) - len(row)))

    frame_no = _safe_int(row[0])
    if frame_no is None:
        return None

    source = row[2] or row[3] or "N/A"
    destination = row[4] or row[5] or "N/A"
    protocol = (row[6] or "OTHER").strip().upper()
    length = _safe_int(row[7]) or 0
    info = row[8].strip() or "No additional info"

    src_port = _safe_int(row[9]) or _safe_int(row[11])
    dst_port = _safe_int(row[10]) or _safe_int(row[12])

    return PacketRecord(
        no=frame_no,
        time=row[1] or "0.000000",
        source=source,
        destination=destination,
        protocol=protocol,
        length=length,
        info=info,
        src_port=src_port,
        dst_port=dst_port,
    )


def _safe_int(value: str) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
