from __future__ import annotations

import csv
from pathlib import Path

from backend.models import PacketRecord


def export_packets_csv(packets: list[PacketRecord], output_path: Path) -> None:
    with output_path.open("w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(
            csvfile,
            fieldnames=["No", "Time", "Source", "Destination", "Protocol", "Length", "Info"],
        )
        writer.writeheader()
        for packet in packets:
            writer.writerow(
                {
                    "No": packet.no,
                    "Time": packet.time,
                    "Source": packet.source,
                    "Destination": packet.destination,
                    "Protocol": packet.protocol,
                    "Length": packet.length,
                    "Info": packet.info,
                }
            )
