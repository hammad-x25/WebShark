from __future__ import annotations

import csv
import json
from io import StringIO
from typing import Any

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

PACKET_FIELD_ALIASES = {
    "no": ["no", "number", "packet_number", "frame_number", "frame.number"],
    "time": ["time", "timestamp", "relative_time", "frame_time_relative", "frame.time_relative"],
    "source": ["source", "src", "source_ip", "src_ip", "ip_src", "ip.src"],
    "destination": ["destination", "dst", "destination_ip", "dst_ip", "ip_dst", "ip.dst"],
    "protocol": ["protocol", "_ws.col.protocol"],
    "length": ["length", "len", "frame_len", "frame.length", "frame.len"],
    "info": ["info", "details", "summary", "_ws.col.info"],
    "src_port": ["src_port", "source_port", "sport", "tcp_srcport", "udp_srcport"],
    "dst_port": ["dst_port", "destination_port", "dport", "tcp_dstport", "udp_dstport"],
}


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


def parse_packets_csv(content: bytes) -> list[PacketRecord]:
    text = _decode_text(content)
    reader = csv.DictReader(StringIO(text))
    if not reader.fieldnames:
        raise ValueError("CSV import requires a header row")

    packets: list[PacketRecord] = []
    for index, row in enumerate(reader, start=1):
        if _row_is_empty(row):
            continue
        packets.append(_packet_from_mapping(row, index))

    if not packets:
        raise ValueError("CSV import did not contain any packet rows")
    return packets


def parse_packets_json(content: bytes) -> list[PacketRecord]:
    text = _decode_text(content)
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError("JSON import is not valid JSON") from exc

    if isinstance(payload, dict):
        payload = payload.get("packets")

    if not isinstance(payload, list):
        raise ValueError("JSON import must be an array of packets or an object with a 'packets' array")

    packets: list[PacketRecord] = []
    for index, item in enumerate(payload, start=1):
        if not isinstance(item, dict):
            raise ValueError("Each imported JSON packet must be an object")
        packets.append(_packet_from_mapping(item, index))

    if not packets:
        raise ValueError("JSON import did not contain any packet rows")
    return packets


def serialize_packets(packets: list[PacketRecord]) -> list[dict[str, object]]:
    return [packet.to_dict() for packet in packets]


def parse_saved_packets_csv(path: str) -> list[dict[str, object]]:
    with open(path, newline="", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        packets: list[dict[str, object]] = []
        for index, row in enumerate(reader, start=1):
            if _row_is_empty(row):
                continue
            packets.append(_packet_from_mapping(row, index).to_dict())
        return packets


def _packet_from_mapping(mapping: dict[str, Any], fallback_no: int) -> PacketRecord:
    source = _lookup(mapping, "source") or "N/A"
    destination = _lookup(mapping, "destination") or "N/A"
    protocol = (_lookup(mapping, "protocol") or "OTHER").strip().upper()
    info = (_lookup(mapping, "info") or "Imported packet").strip() or "Imported packet"
    time_value = str(_lookup(mapping, "time") or "0.000000").strip() or "0.000000"

    frame_no = _safe_int(_lookup(mapping, "no")) or fallback_no
    length = _safe_int(_lookup(mapping, "length")) or 0
    src_port = _safe_int(_lookup(mapping, "src_port"))
    dst_port = _safe_int(_lookup(mapping, "dst_port"))

    return PacketRecord(
        no=frame_no,
        time=time_value,
        source=source,
        destination=destination,
        protocol=protocol,
        length=length,
        info=info,
        src_port=src_port,
        dst_port=dst_port,
    )


def _lookup(mapping: dict[str, Any], field_name: str) -> str:
    normalized = {str(key).strip().lower(): value for key, value in mapping.items() if key is not None}
    for alias in PACKET_FIELD_ALIASES[field_name]:
        if alias in normalized and normalized[alias] not in (None, ""):
            return str(normalized[alias]).strip()
    return ""


def _row_is_empty(mapping: dict[str, Any]) -> bool:
    return not any(str(value or "").strip() for value in mapping.values())


def _decode_text(content: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "cp1252"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError("Imported file could not be decoded as text")


def _safe_int(value: str) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
