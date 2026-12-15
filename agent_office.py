r"""Ajan Ofisi v2 - PWA + canvas ofis sahnesi icin yerel HTTP sunucusu.

Calistirma:
    .\run.ps1 --open
    ..\ajan-ofisi\.venv\Scripts\python.exe agent_office.py --mode demo --open
    python agent_office.py --host 0.0.0.0 --port 8765

Mevcut uclar korunur: GET /api/state, POST /api/prompt, POST /api/clear.
Ek olarak /api/ping (token dogrulama), statik PWA dosyalari ve
service worker sunulur.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import secrets
import socket
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs

from office import Office

BASE_DIR = Path(__file__).resolve().parent
UI_DIR = BASE_DIR / "ui"
ICON_FILE = UI_DIR / "icon.ico"
WORKSPACE = BASE_DIR / "workspace"

# path -> (dosya, content-type)
STATIC_ROUTES: dict[str, tuple[str, str]] = {
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/scene.js": ("scene.js", "text/javascript; charset=utf-8"),
    "/manifest.webmanifest": ("manifest.webmanifest", "application/manifest+json; charset=utf-8"),
    "/sw.js": ("sw.js", "text/javascript; charset=utf-8"),
}
ICON_NAME_RE = re.compile(r"^[A-Za-z0-9._-]+\.png$")


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ajan Ofisi v2 (PWA)")
    parser.add_argument("--port", type=int, default=8765, help="yerel port (varsayilan 8765)")
    parser.add_argument("--host", default="127.0.0.1",
                        help="dinlenecek adres; telefonda LAN icin 0.0.0.0")
    parser.add_argument(
        "--mode", choices=["auto", "demo", "live"], default="auto",
        help="auto: ANTHROPIC_API_KEY varsa canli, yoksa demo",
    )
    parser.add_argument("--open", action="store_true", help="tarayiciyi otomatik ac")
    parser.add_argument("--token", default=None,
                        help="API erisim anahtari (AGENT_OFFICE_TOKEN ortam degiskeni de okunur)")
    parser.add_argument("--insecure", action="store_true",
                        help="loopback disina tokensiz baglanmaya izin ver (onerilmez)")
    return parser.parse_args(argv)


def is_loopback(host: str) -> bool:
    return host in ("127.0.0.1", "localhost", "::1")


def lan_addresses() -> list[str]:
    """En iyi caba ile bu makinenin LAN IPv4 adreslerini bul."""
    found: set[str] = set()
    try:
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        probe.settimeout(0.4)
        probe.connect(("8.8.8.8", 80))
        found.add(probe.getsockname()[0])
        probe.close()
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            addr = info[4][0]
            if not addr.startswith("127."):
                found.add(addr)
    except OSError:
        pass
    return sorted(found)


class OfficeHandler(BaseHTTPRequestHandler):
    office: Office | None = None
    token: str | None = None

    def log_message(self, fmt, *args):  # terminali temiz tut
        pass

    # ------------------------------------------------------------- helpers
    def _send_bytes(self, body: bytes, content_type: str, status: int = 200,
                    extra_headers: dict[str, str] | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        for key, value in (extra_headers or {}).items():
            self.send_header(key, value)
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

    def _provided_token(self) -> str | None:
        auth = self.headers.get("Authorization") or ""
        if auth.lower().startswith("bearer "):
            return auth[7:].strip()
        query = parse_qs(self.path.split("?", 1)[1]) if "?" in self.path else {}
        values = query.get("t") or []
        return values[0].strip() if values else None

    def _authorized(self) -> bool:
        expected = self.token
        if not expected:
            return True
        provided = self._provided_token()
        return bool(provided) and secrets.compare_digest(provided, expected)

    def _require_auth(self) -> bool:
        if self._authorized():
            return True
        self._json({"error": "yetkisiz: gecerli erisim anahtari gerekli"}, 401)
        return False

    def _serve_file(self, rel_path: str, content_type: str,
                    extra_headers: dict[str, str] | None = None) -> None:
        target = (UI_DIR / rel_path).resolve()
        try:
            target.relative_to(UI_DIR.resolve())
        except ValueError:
            self.send_error(404)
            return
        try:
            body = target.read_bytes()
        except OSError:
            self.send_error(404)
            return
        self._send_bytes(body, content_type, 200, extra_headers)

    # ---------------------------------------------------------------- routes
    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]

        if path in ("/", "/index.html"):
            self._serve_file("index.html", "text/html; charset=utf-8")

        elif path.startswith("/api/"):
            if not self._require_auth():
                return
            if path == "/api/state":
                if self.office is None:
                    self._json({"error": "ofis hazir degil"}, 503)
                    return
                self._json(self.office.snapshot())
            elif path == "/api/ping":
                self._json({
                    "ok": True,
                    "mode": "live" if (self.office and self.office.live) else "demo",
                })
            else:
                self.send_error(404)

        elif path in ("/icon.ico", "/favicon.ico"):
            try:
                icon = ICON_FILE.read_bytes()
            except OSError:
                self.send_response(204)
                self.end_headers()
                return
            self._send_bytes(icon, "image/x-icon")

        elif path.startswith("/icons/"):
            name = path[len("/icons/"):]
            if not ICON_NAME_RE.match(name):
                self.send_error(404)
                return
            self._serve_file(f"icons/{name}", "image/png")

        elif path == "/apple-touch-icon.png":
            self._serve_file("icons/apple-touch-icon.png", "image/png")

        elif path in STATIC_ROUTES:
            rel, ctype = STATIC_ROUTES[path]
            headers = {"Service-Worker-Allowed": "/"} if path == "/sw.js" else None
            self._serve_file(rel, ctype, headers)

        else:
            self.send_error(404)

    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0]
        if not self._require_auth():
            return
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
            print(r"  D:\Projects\ajan-ofisi\.venv\Scripts\python.exe agent_office.py --mode live --open")
            print(f"  Ayrinti: {exc}")
            return 1

        if not os.getenv("ANTHROPIC_API_KEY") and not (
            os.getenv("ANTHROPIC_AUTH_TOKEN") and os.getenv("ANTHROPIC_BASE_URL")
        ):
            print("[UYARI] Kimlik dogrulama bulunamadi:")
            print("        ANTHROPIC_API_KEY ya da ANTHROPIC_AUTH_TOKEN + ANTHROPIC_BASE_URL tanimlayin.")
            print("        Aksi halde ajan gorevleri 'Not logged in' hatasi verebilir.")

    # ---- erisim anahtari -------------------------------------------------
    token = args.token or os.getenv("AGENT_OFFICE_TOKEN") or None
    token_source = "parametre" if token else ""
    if not token and not is_loopback(args.host) and not args.insecure:
        token = secrets.token_urlsafe(24)
        token_source = "otomatik"
    if args.insecure:
        token = None
        token_source = ""

    loop = asyncio.new_event_loop()
    threading.Thread(
        target=loop.run_forever, daemon=True, name="agent-office-loop"
    ).start()

    office = Office(WORKSPACE, live)
    office.bind_loop(loop)
    asyncio.run_coroutine_threadsafe(office.start(), loop).result(timeout=10)

    OfficeHandler.office = office
    OfficeHandler.token = token
    try:
        server = ThreadingHTTPServer((args.host, args.port), OfficeHandler)
    except OSError as exc:
        print(f"[HATA] {args.host}:{args.port} kullanilamiyor: {exc}")
        loop.call_soon_threadsafe(loop.stop)
        return 1

    host_label = "127.0.0.1" if args.host in ("0.0.0.0", "::") else args.host
    url = f"http://{host_label}:{args.port}/"
    suffix = f"?t={token}" if token else ""
    mode_label = "CANLI" if live else "DEMO"
    print("=" * 62)
    print("  AJAN OFISI v2  (PWA + canvas sahne)")
    print(f"  Adres : {url}{suffix}")
    print(f"  Mod   : {mode_label}")
    print(f"  Ajan  : {', '.join(a.name for a in office.agents.values())}")
    print(f"  Dinle : {args.host}:{args.port}")
    if not is_loopback(args.host):
        for addr in lan_addresses():
            print(f"  LAN   : http://{addr}:{args.port}/{suffix}")
    if token:
        print(f"  Token : {token}  ({token_source})")
        print("  Not   : Telefonda ilk acilista bu anahtari girin; tarayici hatirlar.")
    elif not is_loopback(args.host):
        print("  UYARI : Token kapali (--insecure). Bu makine disindan erisime acik.")
    if not live:
        print("  Not   : Canli mod icin ANTHROPIC_API_KEY tanimlayin veya --mode live kullanin.")
    print("  Kapat : Ctrl+C")
    print("=" * 62, flush=True)

    if args.open:
        webbrowser.open(url + suffix)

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
