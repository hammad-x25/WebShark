from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.capture_manager import CaptureError, CaptureManager
from backend.config import FRONTEND_DIR, ensure_directories
from backend.database import init_db
from backend.models import StartCaptureRequest


class WebSocketHub:
    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections.add(websocket)

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            self._connections.discard(websocket)

    async def broadcast(self, payload: dict[str, object]) -> None:
        async with self._lock:
            connections = list(self._connections)

        stale: list[WebSocket] = []
        for connection in connections:
            try:
                await connection.send_json(payload)
            except Exception:
                stale.append(connection)

        if stale:
            async with self._lock:
                for connection in stale:
                    self._connections.discard(connection)


ws_hub = WebSocketHub()
capture_manager = CaptureManager(ws_hub)


@asynccontextmanager
async def lifespan(_: FastAPI):
    ensure_directories()
    init_db()
    capture_manager.bind_event_loop(asyncio.get_running_loop())
    yield
    capture_manager.shutdown()


app = FastAPI(title="WebShark", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/interfaces")
async def get_interfaces() -> dict[str, object]:
    try:
        return {"interfaces": capture_manager.list_interfaces()}
    except CaptureError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/capture/start")
async def start_capture(request: StartCaptureRequest) -> dict[str, object]:
    try:
        return capture_manager.start_capture(
            interface_id=request.interface_id,
            capture_filter=request.capture_filter,
            session_name=request.session_name,
        )
    except CaptureError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/capture/stop")
async def stop_capture() -> dict[str, object]:
    try:
        return capture_manager.stop_capture()
    except CaptureError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/capture/import")
async def import_capture(
    file: UploadFile = File(...),
    session_name: str = Form(""),
) -> dict[str, object]:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Select a CSV or JSON file to import")

    try:
        content = await file.read()
        return capture_manager.import_packets(
            filename=file.filename,
            content=content,
            session_name=session_name,
        )
    except CaptureError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        await file.close()


@app.get("/capture/status")
async def capture_status() -> dict[str, object]:
    return capture_manager.get_status()


@app.get("/summary/current")
async def current_summary() -> dict[str, object]:
    return {"summary": capture_manager.get_current_summary()}


@app.get("/sessions")
async def list_sessions() -> dict[str, object]:
    return {"sessions": capture_manager.list_saved_sessions()}


@app.get("/sessions/{session_id}")
async def get_session(session_id: str) -> dict[str, object]:
    session = capture_manager.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@app.post("/sessions/{session_id}/save")
async def save_session(session_id: str) -> dict[str, object]:
    try:
        return {"session": capture_manager.save_session(session_id)}
    except CaptureError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/sessions/{session_id}/download/{artifact}")
async def download_artifact(session_id: str, artifact: str) -> FileResponse:
    if artifact not in {"csv", "pdf", "pcapng"}:
        raise HTTPException(status_code=404, detail="Unsupported download artifact")

    try:
        path = capture_manager.resolve_download_path(session_id, artifact)
    except CaptureError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    media_type = {
        "csv": "text/csv",
        "pdf": "application/pdf",
        "pcapng": "application/octet-stream",
    }[artifact]
    return FileResponse(path, media_type=media_type, filename=path.name)


@app.get("/sessions/{session_id}/download/csv")
async def download_csv(session_id: str) -> FileResponse:
    return await download_artifact(session_id, "csv")


@app.get("/sessions/{session_id}/download/pdf")
async def download_pdf(session_id: str) -> FileResponse:
    return await download_artifact(session_id, "pdf")


@app.get("/sessions/{session_id}/download/pcapng")
async def download_pcapng(session_id: str) -> FileResponse:
    return await download_artifact(session_id, "pcapng")


@app.delete("/sessions/{session_id}")
async def delete_session(session_id: str) -> dict[str, object]:
    try:
        return {"deleted": capture_manager.delete_session(session_id)}
    except CaptureError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.websocket("/ws/packets")
async def packets_socket(websocket: WebSocket) -> None:
    await ws_hub.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await ws_hub.disconnect(websocket)
