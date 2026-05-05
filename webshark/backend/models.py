from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from backend.input_validation import validate_capture_filter, validate_session_name


class StartCaptureRequest(BaseModel):
    interface_id: str = Field(..., min_length=1)
    capture_filter: str = ""
    session_name: str = "Capture Session"

    @field_validator("capture_filter")
    @classmethod
    def _validate_capture_filter(cls, value: str) -> str:
        return validate_capture_filter(value)

    @field_validator("session_name")
    @classmethod
    def _validate_session_name(cls, value: str) -> str:
        return validate_session_name(value)


class InterfaceInfo(BaseModel):
    id: str
    name: str
    description: str


@dataclass(slots=True)
class PacketRecord:
    no: int
    time: str
    source: str
    destination: str
    protocol: str
    length: int
    info: str
    src_port: int | None = None
    dst_port: int | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "no": self.no,
            "time": self.time,
            "source": self.source,
            "destination": self.destination,
            "protocol": self.protocol,
            "length": self.length,
            "info": self.info,
        }


@dataclass(slots=True)
class SessionPaths:
    directory: str
    pcapng_path: str
    csv_path: str
    pdf_path: str
    summary_path: str


@dataclass(slots=True)
class SessionMetadata:
    id: str
    name: str
    interface_id: str
    interface_name: str
    capture_filter: str
    start_time: datetime
    stop_time: datetime | None
    duration_seconds: float
    total_packets: int
    total_bytes: int
    pcapng_path: str
    csv_path: str
    pdf_path: str
    summary_path: str
    saved: bool = False

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "name": self.name,
            "interface_id": self.interface_id,
            "interface_name": self.interface_name,
            "capture_filter": self.capture_filter,
            "start_time": self.start_time.isoformat(),
            "stop_time": self.stop_time.isoformat() if self.stop_time else None,
            "duration_seconds": self.duration_seconds,
            "total_packets": self.total_packets,
            "total_bytes": self.total_bytes,
            "pcapng_path": self.pcapng_path,
            "csv_path": self.csv_path,
            "pdf_path": self.pdf_path,
            "summary_path": self.summary_path,
            "saved": self.saved,
        }
