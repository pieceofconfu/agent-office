r"""Ajan Ofisi - yerel web arayüzlü çoklu ajan kontrol paneli.

Çalıştırma:
    .\.venv\Scripts\python.exe agent_office.py --mode live --open
    python agent_office.py --port 8765 --mode demo
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from office import Office

BASE_DIR = Path(__file__).resolve().parent
UI_FILE = BASE_DIR / "ui" / "index.html"
ICON_FILE = BASE_DIR / "ui" / "icon.ico"
WORKSPACE = BASE_DIR / "workspace"


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ajan Ofisi yerel kontrol paneli")
    parser.add_argument("--port", type=int, default=8765, help="yerel port (varsayılan 8765)")
    parser.add_argument(
        "--mode", choices=["auto", "demo", "live"], default="auto",
        help="auto: ANTHROPIC_API_KEY varsa canlı, yoksa demo",
    )
    parser.add_argument("--open", action="store_true", help="tarayıcıyı otomatik aç")
    return parser.parse_args(argv)


class OfficeHandler(BaseHTTPRequestHandler):
    office: Office | None = None

    def log_message(self, fmt, *args):  # terminali temiz tut
        pass

    # ------------------------------------------------------------- helpers
    def _send_bytes(self, body: bytes, content_type: str, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, payload: dict, status: int = 200) -> None:
        self._send_bytes(
            json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            "application/json; charset=utf-8",
            status,
        )

    def _read_json(self) -> dict | None:
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        try:
            data = json.loads(raw.decode("utf-8") or "{}")
            return data if isinstance(data, dict) else None
        except Exception:
            return None

    # ---------------------------------------------------------------- routes
    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            try:
                html = UI_FILE.read_text(encoding="utf-8")
            except OSError:
                self.send_error(500, "UI dosyasi okunamadi")
                return
            self._send_bytes(html.encode("utf-8"), "text/html; charset=utf-8")
        elif path == "/api/state":
            if self.office is None:
                self._json({"error": "ofis hazir degil"}, 503)
                return
            self._json(self.office.snapshot())
        elif path in ("/icon.ico", "/favicon.ico"):
            try:
                icon = ICON_FILE.read_bytes()
            except OSError:
                self.send_response(204)
                self.end_headers()
                return
            self._send_bytes(icon, "image/x-icon")
        else:
            self.send_error(404)

    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0]
        data = self._read_json()
        if data is None:
            self._json({"error": "gecersiz JSON govdesi"}, 400)
            return
        if self.office is None:
            self._json({"error": "ofis hazir degil"}, 503)
            return

        if path == "/api/prompt":
            agent_id = str(data.get("agent_id") or "")
            prompt = str(data.get("prompt") or "").strip()
            if not prompt:
                self._json({"error": "prompt bos olamaz"}, 400)
                return
            if agent_id != "all" and agent_id not in self.office.agents:
                self._json({"error": "bilinmeyen ajan"}, 400)
                return
            try:
                queued = self.office.submit(agent_id, prompt)
            except Exception as exc:
                self._json({"error": str(exc)}, 500)
                return
            self._json({"ok": True, "queued": queued})

        elif path == "/api/clear":
            agent_id = str(data.get("agent_id") or "")
            try:
                cleared = self.office.clear(agent_id)
            except KeyError:
                self._json({"error": "bilinmeyen ajan"}, 400)
                return
            self._json({"ok": True, "cleared": cleared})

        else:
            self.send_error(404)


def main(argv=None) -> int:
    args = parse_args(argv)

    WORKSPACE.mkdir(parents=True, exist_ok=True)
    (WORKSPACE / "reports").mkdir(exist_ok=True)
    (WORKSPACE / "outputs").mkdir(exist_ok=True)

    if args.mode == "live":
        live = True
    elif args.mode == "demo":
        live = False
    else:
        live = bool(os.getenv("ANTHROPIC_API_KEY"))

    if live:
        try:
            import claude_agent_sdk  # noqa: F401
        except Exception as exc:
            print("[HATA] Canli mod icin 'claude-agent-sdk' bu Python'da bulunamadi.")
            print("  Proje venv'i ile calistir:")
            print(r"  .\.venv\Scripts\python.exe agent_office.py --mode live --open")
            print(r"  (veya once: .\.venv\Scripts\Activate.ps1)")
            print(f"  Ayrinti: {exc}")
            return 1

        if not os.getenv("ANTHROPIC_API_KEY") and not (
            os.getenv("ANTHROPIC_AUTH_TOKEN") and os.getenv("ANTHROPIC_BASE_URL")
        ):
            print("[UYARI] Kimlik dogrulama bulunamadi:")
            print("        ANTHROPIC_API_KEY ya da ANTHROPIC_AUTH_TOKEN + ANTHROPIC_BASE_URL tanimlayin.")
            print("        Aksi halde ajan gorevleri 'Not logged in' hatasi verebilir.")

    loop = asyncio.new_event_loop()
    threading.Thread(
        target=loop.run_forever, daemon=True, name="agent-office-loop"
    ).start()

    office = Office(WORKSPACE, live)
    office.bind_loop(loop)
    asyncio.run_coroutine_threadsafe(office.start(), loop).result(timeout=10)

    OfficeHandler.office = office
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), OfficeHandler)
    except OSError as exc:
        print(f"[HATA] {args.port} portu kullanilamiyor: {exc}")
        loop.call_soon_threadsafe(loop.stop)
        return 1

    url = f"http://127.0.0.1:{args.port}/"
    mode_label = "CANLI" if live else "DEMO"
    print("=" * 58)
    print("  AJAN OFISI")
    print(f"  Adres : {url}")
    print(f"  Mod   : {mode_label}")
    print(f"  Ajan  : {', '.join(a.name for a in office.agents.values())}")
    if not live:
        print("  Not   : Canli mod icin ANTHROPIC_API_KEY tanimlayin veya --mode live kullanin.")
    print("  Kapat : Ctrl+C")
    print("=" * 58, flush=True)

    if args.open:
        webbrowser.open(url)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[OFIS] Kapatiliyor...", flush=True)
    finally:
        server.server_close()
        try:
            asyncio.run_coroutine_threadsafe(office.shutdown(), loop).result(timeout=5)
        except Exception:
            pass
        loop.call_soon_threadsafe(loop.stop)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
