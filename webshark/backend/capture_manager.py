from __future__ import annotations

import asyncio
import json
import shutil
import subprocess
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from backend import database
from backend.config import MAX_IMPORT_FILE_SIZE, SUMMARY_BROADCAST_INTERVAL, TSHARK_PATH
from backend.export_csv import export_packets_csv
from backend.export_pdf import export_pdf_report
from backend.input_validation import validate_session_name
from backend.models import InterfaceInfo, PacketRecord, SessionMetadata
from backend.packet_parser import (
    build_fields_args,
    parse_packet_line,
    parse_packets_csv,
    parse_packets_json,
    parse_saved_packets_csv,
    serialize_packets,
)
from backend.summary import SummaryTracker


class CaptureError(RuntimeError):
    pass


class BroadcasterProtocol:
    async def broadcast(self, payload: dict[str, object]) -> None:  # pragma: no cover - protocol-style stub
        raise NotImplementedError


@dataclass
class CaptureSessionState:
    session_id: str
    session_name: str
    interface_id: str
    interface_name: str
    capture_filter: str
    directory: Path
    pcapng_path: Path
    csv_path: Path
    pdf_path: Path
    summary_path: Path
    started_at: datetime
    origin: str = "live"
    packets: list[PacketRecord] = field(default_factory=list)
    summary_tracker: SummaryTracker = field(default_factory=SummaryTracker)
    process: subprocess.Popen[str] | None = None
    stdout_thread: threading.Thread | None = None
    stderr_thread: threading.Thread | None = None
    stderr_lines: list[str] = field(default_factory=list)
    stop_requested: threading.Event = field(default_factory=threading.Event)
    saved: bool = False
    stopped_at: datetime | None = None

    def metadata(self) -> SessionMetadata:
        stopped_at = self.stopped_at or datetime.now()
        snapshot = self.summary_tracker.snapshot(self.started_at, stopped_at)
        return SessionMetadata(
            id=self.session_id,
            name=self.session_name,
            interface_id=self.interface_id,
            interface_name=self.interface_name,
            capture_filter=self.capture_filter,
            start_time=self.started_at,
            stop_time=stopped_at,
            duration_seconds=float(snapshot["capture_duration_seconds"]),
            total_packets=int(snapshot["total_packets"]),
            total_bytes=int(snapshot["total_bytes"]),
            pcapng_path=str(self.pcapng_path),
            csv_path=str(self.csv_path),
            pdf_path=str(self.pdf_path),
            summary_path=str(self.summary_path),
            saved=self.saved,
        )


class CaptureManager:
    def __init__(self, broadcaster: BroadcasterProtocol) -> None:
        self._broadcaster = broadcaster
        self._loop: asyncio.AbstractEventLoop | None = None
        self._lock = threading.Lock()
        self._active: CaptureSessionState | None = None
        self._completed: dict[str, CaptureSessionState] = {}

    def bind_event_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    def list_interfaces(self) -> list[dict[str, str]]:
        if not TSHARK_PATH.exists():
            raise CaptureError(f"TShark not found at {TSHARK_PATH}")

        result = subprocess.run(
            [str(TSHARK_PATH), "-D"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if result.returncode != 0:
            raise CaptureError(result.stderr.strip() or "Failed to enumerate interfaces")

        interfaces: list[dict[str, str]] = []
        for line in result.stdout.splitlines():
            line = line.strip()
            if not line or ". " not in line:
                continue
            interface_id, remainder = line.split(". ", 1)
            display_name = remainder
            if "(" in remainder and remainder.endswith(")"):
                display_name = remainder.rsplit("(", 1)[1].rstrip(")")

            interfaces.append(
                InterfaceInfo(
                    id=interface_id.strip(),
                    name=display_name.strip(),
                    description=remainder,
                ).model_dump()
            )

        return interfaces

    def start_capture(
        self,
        *,
        interface_id: str,
        capture_filter: str,
        session_name: str,
    ) -> dict[str, object]:
        with self._lock:
            if self._active and self._active.process and self._active.process.poll() is None:
                raise CaptureError("Capture is already running")

            interface = next((item for item in self.list_interfaces() if item["id"] == interface_id), None)
            if interface is None:
                raise CaptureError("Invalid interface selected")

            state = self._build_session_state(
                interface_id=interface_id,
                interface_name=interface["name"],
                capture_filter=capture_filter.strip(),
                session_name=validate_session_name(session_name),
            )

            command = [str(TSHARK_PATH), "-i", interface_id]
            if state.capture_filter:
                command.extend(["-f", state.capture_filter])
            command.extend(["-w", str(state.pcapng_path), "-P", "-l"])
            command.extend(build_fields_args())

            process = subprocess.Popen(
                ["powershell.exe", "-NoProfile", "-Command", self._to_powershell_command(command)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
            )
            state.process = process
            state.stderr_thread = threading.Thread(
                target=self._stderr_reader,
                args=(state,),
                daemon=True,
                name=f"stderr-{state.session_id}",
            )
            state.stdout_thread = threading.Thread(
                target=self._stdout_reader,
                args=(state,),
                daemon=True,
                name=f"stdout-{state.session_id}",
            )
            state.stderr_thread.start()
            state.stdout_thread.start()

            time.sleep(0.8)
            if process.poll() is not None:
                state.stop_requested.set()
                error_output = "".join(state.stderr_lines).strip() or "TShark exited before capture could start"
                self._cleanup_directory(state.directory)
                raise CaptureError(error_output)

            self._active = state

        self._broadcast_from_thread(
            {
                "type": "status",
                "message": "Capture started",
                "session_id": state.session_id,
            }
        )
        return {
            "message": "Capture started",
            "session_id": state.session_id,
            "interface": interface,
        }

    def stop_capture(self) -> dict[str, object]:
        with self._lock:
            state = self._active
            if state is None:
                raise CaptureError("No active capture to stop")
            self._active = None

        self._terminate_process(state)
        state.stopped_at = datetime.now()
        summary = self._finalize_completed_state(state)

        self._broadcast_from_thread(
            {
                "type": "status",
                "message": "Capture stopped",
                "session_id": state.session_id,
            }
        )
        self._broadcast_from_thread(
            {
                "type": "summary",
                "session_id": state.session_id,
                "data": summary,
            }
        )
        return {
            "message": "Capture stopped successfully",
            "session": state.metadata().to_dict(),
            "summary": summary,
        }

    def import_packets(
        self,
        *,
        filename: str,
        content: bytes,
        session_name: str,
    ) -> dict[str, object]:
        with self._lock:
            if self._active and self._active.process and self._active.process.poll() is None:
                raise CaptureError("Stop the active capture before importing a file")

        if len(content) > MAX_IMPORT_FILE_SIZE:
            raise CaptureError(f"Imported file must be smaller than {MAX_IMPORT_FILE_SIZE // (1024 * 1024)} MB")

        suffix = Path(filename).suffix.lower()
        if suffix == ".csv":
            packets = parse_packets_csv(content)
            interface_name = "Imported CSV"
        elif suffix == ".json":
            packets = parse_packets_json(content)
            interface_name = "Imported JSON"
        else:
            raise CaptureError("Only CSV and JSON packet imports are supported")

        state = self._build_session_state(
            interface_id="import",
            interface_name=interface_name,
            capture_filter="",
            session_name=validate_session_name(session_name),
        )
        state.origin = "import"
        state.stopped_at = datetime.now()
        state.packets = packets

        for packet in packets:
            state.summary_tracker.update(packet)

        summary = self._finalize_completed_state(state)
        return {
            "message": f"Imported {len(packets)} packets from {filename}",
            "session": state.metadata().to_dict(),
            "summary": summary,
            "packets": serialize_packets(state.packets),
        }

    def save_session(self, session_id: str) -> dict[str, object]:
        state = self._completed.get(session_id)
        if state is None:
            saved = database.get_session(session_id)
            if saved is None:
                raise CaptureError("Session not found")
            return saved

        if not state.saved:
            metadata = state.metadata()
            database.save_session(metadata)
            state.saved = True
        return state.metadata().to_dict()

    def delete_session(self, session_id: str) -> dict[str, object]:
        state = self._completed.pop(session_id, None)
        if state:
            metadata = state.metadata().to_dict()
            self._cleanup_directory(state.directory)
            if state.saved:
                database.delete_session(session_id)
            return metadata

        existing = database.delete_session(session_id)
        if existing is None:
            raise CaptureError("Session not found")

        summary_path = existing.get("summary_path")
        if summary_path:
            self._cleanup_directory(Path(summary_path).parent)
        return existing

    def get_current_summary(self) -> dict[str, object] | None:
        state = self._active
        if state is None:
            return None
        return state.summary_tracker.snapshot(state.started_at)

    def get_status(self) -> dict[str, object]:
        state = self._active
        if state and state.process and state.process.poll() is None:
            return {
                "running": True,
                "session_id": state.session_id,
                "interface_id": state.interface_id,
                "interface_name": state.interface_name,
                "capture_filter": state.capture_filter,
                "packet_count": len(state.packets),
                "last_error": "".join(state.stderr_lines[-5:]).strip(),
            }

        last_pending = None
        if self._completed:
            session = list(self._completed.values())[-1]
            last_pending = session.metadata().to_dict()

        return {"running": False, "pending_session": last_pending}

    def get_session(self, session_id: str) -> dict[str, object] | None:
        state = self._completed.get(session_id)
        if state:
            summary = self._load_summary(state.summary_path)
            payload = state.metadata().to_dict()
            payload["summary"] = summary
            payload["packets"] = serialize_packets(state.packets)
            return payload

        saved = database.get_session(session_id)
        if saved is None:
            return None
        summary_path = saved.get("summary_path")
        saved["summary"] = self._load_summary(Path(summary_path)) if summary_path else None
        saved["packets"] = self._load_saved_packets(saved)
        return saved

    def list_saved_sessions(self) -> list[dict[str, object]]:
        return database.list_sessions()

    def resolve_download_path(self, session_id: str, artifact: str) -> Path:
        state = self._completed.get(session_id)
        if state:
            return self._artifact_path(state, artifact)

        saved = database.get_session(session_id)
        if saved is None:
            raise CaptureError("Session not found")

        path_value = saved.get(f"{artifact}_path")
        if not path_value:
            raise CaptureError(f"No {artifact} file available")

        path = Path(str(path_value))
        if not path.exists():
            raise CaptureError(f"{artifact.upper()} file not found on disk")
        return path

    def shutdown(self) -> None:
        state = self._active
        if state is not None:
            self._terminate_process(state)
            self._active = None

    def _build_session_state(
        self,
        *,
        interface_id: str,
        interface_name: str,
        capture_filter: str,
        session_name: str,
    ) -> CaptureSessionState:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        session_id = f"session_{timestamp}_{uuid4().hex[:6]}"
        directory = Path(__file__).resolve().parent / "sessions" / session_id
        directory.mkdir(parents=True, exist_ok=True)

        return CaptureSessionState(
            session_id=session_id,
            session_name=session_name,
            interface_id=interface_id,
            interface_name=interface_name,
            capture_filter=capture_filter,
            directory=directory,
            pcapng_path=directory / "capture.pcapng",
            csv_path=directory / "packets.csv",
            pdf_path=directory / "report.pdf",
            summary_path=directory / "summary.json",
            started_at=datetime.now(),
        )

    def _finalize_completed_state(self, state: CaptureSessionState) -> dict[str, object]:
        summary = state.summary_tracker.snapshot(state.started_at, state.stopped_at)
        export_packets_csv(state.packets, state.csv_path)
        state.summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        self._write_packets_json(state)
        export_pdf_report(state.metadata(), summary, state.packets, state.pdf_path)
        self._completed[state.session_id] = state
        return summary

    def _stdout_reader(self, state: CaptureSessionState) -> None:
        process = state.process
        if process is None or process.stdout is None:
            return

        for line in process.stdout:
            packet = parse_packet_line(line)
            if packet is None:
                continue

            state.packets.append(packet)
            state.summary_tracker.update(packet)
            self._broadcast_from_thread({"type": "packet", "data": packet.to_dict()})

            if state.summary_tracker.total_packets % SUMMARY_BROADCAST_INTERVAL == 0:
                self._broadcast_from_thread(
                    {
                        "type": "summary",
                        "session_id": state.session_id,
                        "data": state.summary_tracker.snapshot(state.started_at),
                    }
                )

            if state.stop_requested.is_set():
                break

    def _stderr_reader(self, state: CaptureSessionState) -> None:
        process = state.process
        if process is None or process.stderr is None:
            return

        for line in process.stderr:
            state.stderr_lines.append(line)
            if len(state.stderr_lines) > 50:
                state.stderr_lines = state.stderr_lines[-50:]

    def _terminate_process(self, state: CaptureSessionState) -> None:
        state.stop_requested.set()
        process = state.process
        if process and process.poll() is None:
            try:
                subprocess.run(
                    ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                    check=False,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=8,
                )
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=3)
            else:
                process.wait(timeout=3)

        for thread in (state.stdout_thread, state.stderr_thread):
            if thread and thread.is_alive():
                thread.join(timeout=2)

    def _artifact_path(self, state: CaptureSessionState, artifact: str) -> Path:
        mapping = {
            "csv": state.csv_path,
            "pdf": state.pdf_path,
            "pcapng": state.pcapng_path,
        }
        path = mapping.get(artifact)
        if path is None or not path.exists():
            raise CaptureError(f"{artifact.upper()} file not found")
        return path

    def _load_summary(self, path: Path) -> dict[str, object] | None:
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def _load_saved_packets(self, saved: dict[str, object]) -> list[dict[str, object]]:
        packets_path = self._packets_json_path_from_saved(saved)
        if packets_path.exists():
            return json.loads(packets_path.read_text(encoding="utf-8"))

        csv_path = saved.get("csv_path")
        if csv_path and Path(str(csv_path)).exists():
            return parse_saved_packets_csv(str(csv_path))
        return []

    def _packets_json_path_from_saved(self, saved: dict[str, object]) -> Path:
        for key in ("summary_path", "csv_path", "pdf_path", "pcapng_path"):
            value = saved.get(key)
            if value:
                return Path(str(value)).parent / "packets.json"
        return Path("__missing_packets_json__")

    def _write_packets_json(self, state: CaptureSessionState) -> None:
        packets_path = state.directory / "packets.json"
        packets_path.write_text(json.dumps(serialize_packets(state.packets), indent=2), encoding="utf-8")

    def _broadcast_from_thread(self, payload: dict[str, object]) -> None:
        if self._loop is None:
            return
        asyncio.run_coroutine_threadsafe(self._broadcaster.broadcast(payload), self._loop)

    def _cleanup_directory(self, directory: Path) -> None:
        if directory.exists():
            shutil.rmtree(directory, ignore_errors=True)

    def _to_powershell_command(self, args: list[str]) -> str:
        quoted = " ".join(self._ps_quote(arg) for arg in args)
        return f"& {quoted}"

    def _ps_quote(self, value: str) -> str:
        return "'" + value.replace("'", "''") + "'"
