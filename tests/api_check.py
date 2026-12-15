"""Ajan Ofisi v2 — HTTP API ve token kontrolü (stdlib, Playwright gerekmez).

Çalıştırma:
    D:\\Projects\\ajan-ofisi\\.venv\\Scripts\\python.exe tests\\api_check.py
"""
from __future__ import annotations

import json
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def request(url: str, method: str = "GET", body: dict | None = None,
            token: str | None = None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if body is not None:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=10) as res:
            raw = res.read()
            ctype = res.headers.get("Content-Type", "")
            return res.status, ctype, raw
    except urllib.error.HTTPError as exc:
        return exc.code, exc.headers.get("Content-Type", ""), exc.read()


def wait_up(base: str, timeout: float = 20.0) -> dict:
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        try:
            status, _, raw = request(base + "/api/state")
            if status == 200:
                return json.loads(raw)
            last = status
        except Exception as exc:  # sunucu henüz açılmadı
            last = exc
        time.sleep(0.25)
    raise RuntimeError(f"sunucu açılmadı: {last}")


def start(port: int, extra: list[str]) -> subprocess.Popen:
    return subprocess.Popen(
        [PY, str(ROOT / "agent_office.py"), "--mode", "demo", "--port", str(port), *extra],
        cwd=str(ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def stop(proc: subprocess.Popen) -> None:
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()


def check(cond: bool, label: str, failures: list[str]) -> None:
    print(("OK   " if cond else "FAIL ") + label)
    if not cond:
        failures.append(label)


def main() -> int:
    failures: list[str] = []

    # ---------------- tokensiz sunucu ----------------
    port = free_port()
    base = f"http://127.0.0.1:{port}"
    proc = start(port, [])
    try:
        state = wait_up(base)
        check(state.get("mode") == "demo", "mod demo", failures)
        agents = state.get("agents", [])
        ids = [a["id"] for a in agents]
        check(ids == ["research", "planning", "editor"], "ajan listesi: " + ",".join(ids), failures)
        keys = set(agents[0])
        for key in ("status", "queue", "busy", "tool_calls", "logs", "output",
                    "last_prompt", "allowed_tools", "status_color"):
            check(key in keys, f"snapshot alanı: {key}", failures)

        for path, ctype in [
            ("/", "text/html"),
            ("/styles.css", "text/css"),
            ("/app.js", "text/javascript"),
            ("/scene.js", "text/javascript"),
            ("/manifest.webmanifest", "application/manifest+json"),
            ("/sw.js", "text/javascript"),
            ("/icons/icon-192.png", "image/png"),
            ("/apple-touch-icon.png", "image/png"),
        ]:
            status, got, _ = request(base + path)
            check(status == 200 and ctype in got, f"statik {path} ({status}, {got.split(';')[0]})", failures)

        status, _, raw = request(base + "/api/ping")
        check(status == 200 and json.loads(raw).get("ok") is True, "/api/ping", failures)

        status, _, raw = request(base + "/api/prompt", "POST", {"agent_id": "research", "prompt": "API testi"})
        check(status == 200 and json.loads(raw).get("queued") == ["research"], "prompt kuyruğa alındı", failures)

        status, _, _ = request(base + "/api/prompt", "POST", {"agent_id": "yok", "prompt": "x"})
        check(status == 400, "bilinmeyen ajan 400", failures)
        status, _, _ = request(base + "/api/prompt", "POST", {"agent_id": "editor", "prompt": "   "})
        check(status == 400, "boş prompt 400", failures)

        done = False
        deadline = time.time() + 25
        last_status = ""
        while time.time() < deadline:
            _, _, raw = request(base + "/api/state")
            data = json.loads(raw)
            research = next(a for a in data["agents"] if a["id"] == "research")
            last_status = research["status"]
            if research["status"] == "done":
                done = True
                check(len(research["tool_calls"]) >= 5, "demo araç çağrıları üretildi", failures)
                check("Demo raporu" in research["output"], "demo çıktısı üretildi", failures)
                check(any("Demo raporu hazır" in l["text"] for l in research["logs"]), "tamamlanma günlüğü", failures)
                break
            if research["status"] == "error":
                break
            time.sleep(0.5)
        check(done, f"research demo akışı tamamlandı (son: {last_status})", failures)

        status, _, raw = request(base + "/api/clear", "POST", {"agent_id": "research"})
        check(status == 200 and json.loads(raw).get("cleared") == ["research"], "clear", failures)
        _, _, raw = request(base + "/api/state")
        research = next(a for a in json.loads(raw)["agents"] if a["id"] == "research")
        check(len(research["logs"]) == 0 and research["output"] == "", "clear sonrası panel boş", failures)
    finally:
        stop(proc)

    # ---------------- tokenlı sunucu ----------------
    port2 = free_port()
    base2 = f"http://127.0.0.1:{port2}"
    proc2 = start(port2, ["--token", "s3cret"])
    try:
        deadline = time.time() + 20
        while time.time() < deadline:
            try:
                status, _, _ = request(base2 + "/")
                if status == 200:
                    break
            except Exception:
                pass
            time.sleep(0.25)

        status, _, _ = request(base2 + "/api/state")
        check(status == 401, "tokensiz /api/state 401", failures)
        status, _, _ = request(base2 + "/api/state", token="s3cret")
        check(status == 200, "bearer token 200", failures)
        status, _, _ = request(base2 + "/api/state", token="yanlis")
        check(status == 401, "yanlış token 401", failures)
        status, _, raw = request(base2 + f"/api/ping?t=s3cret")
        check(status == 200 and json.loads(raw).get("ok") is True, "query token /api/ping", failures)
        status, _, _ = request(base2 + "/")
        check(status == 200, "statik HTML token istemez", failures)
        status, _, _ = request(base2 + "/api/prompt", "POST",
                               {"agent_id": "editor", "prompt": "x"}, token="s3cret")
        check(status == 200, "tokenlı prompt 200", failures)
    finally:
        stop(proc2)

    if failures:
        print("\nSORUNLAR:")
        for f in failures:
            print(" -", f)
        return 1
    print("\nTüm API kontrolleri geçti.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
