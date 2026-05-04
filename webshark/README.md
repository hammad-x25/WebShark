# WebShark

WebShark is a real-time web-based packet analyzer that uses TShark to capture live packets, streams them to a browser through WebSockets, provides filtering and protocol summaries, and exports capture reports as CSV, PDF, and PCAPNG.

## Features

- Live packet capture from local interfaces through TShark
- Real-time WebSocket packet streaming into a browser dashboard
- Client-side display filtering and searching
- Live and post-capture protocol, IP, and port summaries
- CSV export, PDF report generation, and PCAPNG download
- SQLite-backed saved session history
- Save or discard completed capture sessions

## Requirements

- Windows 11
- Python 3.10+
- Wireshark and TShark installed
- Npcap installed
- TShark available at `C:\Program Files\Wireshark\tshark.exe`

## Setup

```cmd
cd webshark
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn backend.app:app --reload
```

Open `http://127.0.0.1:8000`.

## Common Interfaces

The current machine reports:

- `4` - Wi-Fi
- `7` - Loopback
- `8` - Ethernet

## Main Endpoints

- `GET /`
- `GET /interfaces`
- `POST /capture/start`
- `POST /capture/stop`
- `GET /capture/status`
- `GET /summary/current`
- `GET /sessions`
- `GET /sessions/{session_id}`
- `POST /sessions/{session_id}/save`
- `GET /sessions/{session_id}/download/{artifact}`
- `DELETE /sessions/{session_id}`
- `GET /ws/packets`

## Notes

- Only one capture is allowed at a time in this MVP.
- The frontend renders only the latest 1000 matching packets for performance.
- The backend keeps the full active packet list in memory until the session is stopped.
- Use the tool only on networks and devices where you have permission to capture traffic.
