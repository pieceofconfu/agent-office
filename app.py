"""Entry point for Ajan Ofisi Studio."""
from __future__ import annotations

import argparse
import threading
import webbrowser
from pathlib import Path

from aiohttp import web

from agents import register_default_agents
from core.llm_client import AsyncLLMClient, detect_config_from_env, load_dotenv_file
from core.registry import AgentRegistry
from core.server import create_app

ROOT_DIR = Path(__file__).resolve().parent


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ajan Ofisi Studio — Görsel çoklu ajan kontrol merkezi")
    parser.add_argument("--host", default="127.0.0.1", help="Sunucu adresi (varsayılan: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="Sunucu portu (varsayılan: 8765)")
    parser.add_argument("--no-browser", action="store_true", help="Tarayıcıyı otomatik açma")
    return parser.parse_args(argv)


def build_application() -> tuple[web.Application, AsyncLLMClient]:
    load_dotenv_file(ROOT_DIR / ".env")
    llm_client = AsyncLLMClient(detect_config_from_env())
    registry = AgentRegistry(llm_client)
    register_default_agents(registry, llm_client)
    return create_app(registry, env_path=ROOT_DIR / ".env"), llm_client


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    app, llm_client = build_application()
    url = f"http://{args.host}:{args.port}"
    summary = llm_client.config.public_summary()

    print(f"[Ajan Ofisi Studio] Başlatılıyor: {url}")
    print(f"[Ajan Ofisi Studio] Çalışma modu: {summary['mode'].upper()} ({summary['provider']} / {summary['model']})")
    if summary["mode"] == "demo":
        print("[Ajan Ofisi Studio] İpucu: Canlı LLM için .env dosyasına API anahtarı ekleyebilir veya arayüzdeki 'API Ayarları' düğmesini kullanabilirsin.")

    if not args.no_browser:
        threading.Timer(0.9, lambda: webbrowser.open(url)).start()

    web.run_app(app, host=args.host, port=args.port, print=None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
