from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from backend.config import PDF_PACKET_PREVIEW_LIMIT
from backend.models import PacketRecord, SessionMetadata


def export_pdf_report(
    metadata: SessionMetadata,
    summary: dict[str, object],
    packets: list[PacketRecord],
    output_path: Path,
) -> None:
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        leftMargin=12 * mm,
        rightMargin=12 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "WebSharkTitle",
        parent=styles["Title"],
        fontSize=24,
        textColor=colors.HexColor("#0d1b2a"),
        spaceAfter=8,
    )
    heading_style = ParagraphStyle(
        "WebSharkHeading",
        parent=styles["Heading2"],
        fontSize=14,
        textColor=colors.HexColor("#17324d"),
        spaceBefore=10,
        spaceAfter=6,
    )
    body_style = styles["BodyText"]

    story = [
        Paragraph("WebShark Capture Report", title_style),
        Paragraph(f"Session: {metadata.name} ({metadata.id})", body_style),
        Spacer(1, 5),
    ]

    info_rows = [
        ["Interface", metadata.interface_name, "Capture Filter", metadata.capture_filter or "All traffic"],
        ["Start Time", metadata.start_time.strftime("%Y-%m-%d %H:%M:%S"), "Stop Time", metadata.stop_time.strftime("%Y-%m-%d %H:%M:%S") if metadata.stop_time else "-"],
        ["Duration", f"{metadata.duration_seconds:.2f} s", "Total Packets", str(metadata.total_packets)],
        ["Total Bytes", str(metadata.total_bytes), "Average PPS", str(summary.get("average_packets_per_second", 0.0))],
    ]
    story.append(_styled_table(info_rows, [32 * mm, 58 * mm, 32 * mm, 58 * mm]))

    story.append(Paragraph("Protocol Breakdown", heading_style))
    protocol_rows = [["Protocol", "Packets"]]
    for protocol, count in summary.get("protocol_breakdown", {}).items():
        protocol_rows.append([protocol, str(count)])
    story.append(_styled_table(protocol_rows, [60 * mm, 30 * mm], header=True))

    story.append(Paragraph("Top Sources", heading_style))
    story.append(_kv_table(summary.get("top_source_ips", []), "Source IP"))

    story.append(Paragraph("Top Destinations", heading_style))
    story.append(_kv_table(summary.get("top_destination_ips", []), "Destination IP"))

    story.append(Paragraph("Packet Preview", heading_style))
    preview_rows = [["No", "Time", "Source", "Destination", "Protocol", "Length", "Info"]]
    for packet in packets[:PDF_PACKET_PREVIEW_LIMIT]:
        preview_rows.append(
            [
                str(packet.no),
                packet.time,
                packet.source,
                packet.destination,
                packet.protocol,
                str(packet.length),
                packet.info[:70],
            ]
        )
    story.append(
        _styled_table(
            preview_rows,
            [12 * mm, 19 * mm, 35 * mm, 35 * mm, 20 * mm, 14 * mm, 48 * mm],
            header=True,
            font_size=7,
        )
    )

    doc.build(story)


def _kv_table(items: list[tuple[str, int]], label: str) -> Table:
    rows = [[label, "Count"]]
    if not items:
        rows.append(["No data", "0"])
    else:
        rows.extend([[name, str(count)] for name, count in items])
    return _styled_table(rows, [80 * mm, 20 * mm], header=True)


def _styled_table(
    rows: list[list[str]],
    col_widths: list[float],
    *,
    header: bool = False,
    font_size: int = 9,
) -> Table:
    table = Table(rows, colWidths=col_widths, repeatRows=1 if header else 0)
    style = [
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#11283d")),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#b5c7d8")),
        ("BACKGROUND", (0, 0), (-1, -1), colors.white),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f7fbff"), colors.HexColor("#edf4fa")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    if header:
        style.extend(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17324d")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ]
        )
    table.setStyle(TableStyle(style))
    return table
