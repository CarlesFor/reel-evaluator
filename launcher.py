from __future__ import annotations

import os
import socket
import sys
from pathlib import Path


def resource_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent


def configure_bundled_tools() -> None:
    base_dir = resource_base_dir()
    tools_dir = base_dir / ".tools"
    ffmpeg_dir = tools_dir / "ffmpeg"
    tesseract_dir = tools_dir / "Tesseract-OCR"
    tessdata_dir = tools_dir / "tessdata"
    whisper_dir = tools_dir / "whisper"

    path_parts = []
    if ffmpeg_dir.exists():
        path_parts.append(str(ffmpeg_dir))
    if tesseract_dir.exists():
        path_parts.append(str(tesseract_dir))
        os.environ.setdefault("TESSERACT_CMD", str(tesseract_dir / "tesseract.exe"))
    if path_parts:
        os.environ["PATH"] = os.pathsep.join(path_parts + [os.environ.get("PATH", "")])
    if tessdata_dir.exists():
        os.environ.setdefault("TESSDATA_PREFIX", str(tessdata_dir))
    if whisper_dir.exists():
        os.environ.setdefault("XDG_CACHE_HOME", str(tools_dir))


def main() -> None:
    configure_bundled_tools()
    base_dir = resource_base_dir()
    dashboard_path = base_dir / "dashboard.py"
    port = os.environ.get("REEL_EVALUATOR_PORT") or str(find_free_port(8501))

    sys.argv = [
        "streamlit",
        "run",
        str(dashboard_path),
        "--global.developmentMode",
        "false",
        "--server.port",
        port,
        "--server.headless",
        "false",
        "--browser.gatherUsageStats",
        "false",
    ]

    from streamlit.web.cli import main as streamlit_main

    streamlit_main()


def find_free_port(start_port: int) -> int:
    for port in range(start_port, start_port + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.2)
            if sock.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise RuntimeError("No se encontro un puerto local libre para iniciar Reel Evaluator.")


if __name__ == "__main__":
    main()
