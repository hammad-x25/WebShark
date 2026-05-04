from __future__ import annotations

from collections import Counter
from datetime import datetime

from backend.config import PROTOCOL_ORDER
from backend.models import PacketRecord


class SummaryTracker:
    def __init__(self) -> None:
        self.total_packets = 0
        self.total_bytes = 0
        self.protocol_counts: Counter[str] = Counter()
        self.source_counts: Counter[str] = Counter()
        self.destination_counts: Counter[str] = Counter()
        self.port_counts: Counter[str] = Counter()

    def update(self, packet: PacketRecord) -> None:
        protocol = normalize_protocol(packet.protocol)
        self.total_packets += 1
        self.total_bytes += packet.length
        self.protocol_counts[protocol] += 1
        self.source_counts[packet.source] += 1
        self.destination_counts[packet.destination] += 1

        if packet.src_port is not None:
            self.port_counts[str(packet.src_port)] += 1
        if packet.dst_port is not None:
            self.port_counts[str(packet.dst_port)] += 1

    def snapshot(
        self,
        started_at: datetime,
        stopped_at: datetime | None = None,
    ) -> dict[str, object]:
        end_time = stopped_at or datetime.now()
        duration_seconds = max((end_time - started_at).total_seconds(), 0.0)
        protocol_breakdown = {name: self.protocol_counts.get(name, 0) for name in PROTOCOL_ORDER}

        return {
            "total_packets": self.total_packets,
            "total_bytes": self.total_bytes,
            "capture_duration_seconds": duration_seconds,
            "average_packets_per_second": round(self.total_packets / duration_seconds, 2) if duration_seconds else 0.0,
            "protocol_breakdown": protocol_breakdown,
            "top_source_ips": self.source_counts.most_common(10),
            "top_destination_ips": self.destination_counts.most_common(10),
            "top_ports": self.port_counts.most_common(10),
            "top_protocols": self.protocol_counts.most_common(10),
        }


def normalize_protocol(protocol: str) -> str:
    text = (protocol or "").upper()
    if "DNS" in text:
        return "DNS"
    if "HTTP" in text:
        return "HTTP"
    if "TLS" in text or "SSL" in text:
        return "TLS"
    if "ARP" in text:
        return "ARP"
    if "ICMP" in text:
        return "ICMP"
    if "UDP" in text:
        return "UDP"
    if "TCP" in text:
        return "TCP"
    return "OTHER"
