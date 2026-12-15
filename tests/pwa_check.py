"""PWA (service worker) ve erişim anahtarı kapısı kontrolü.

Önce token'lı sunucu:
    python agent_office.py --mode demo --port 8770 --token test123
Sonra:
    D:\\Projects\\ajan-ofisi\\.venv\\Scripts\\python.exe tests\\pwa_check.py
"""
from __future__ import annotations

import sys

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8770/"


def main() -> int:
    failures = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)

        # --- URL ile token: kapı görünmemeli, state yüklenmeli ---
        ctx = browser.new_context(viewport={"width": 1200, "height": 800})
        page = ctx.new_page()
        page.goto(BASE + "?t=test123", wait_until="domcontentloaded")
        page.wait_for_function("document.body.dataset.ready === '1'", timeout=15000)
        info = page.evaluate("""() => ({
            gateHidden: document.getElementById('authGate').classList.contains('hidden'),
            url: location.href,
            stored: localStorage.getItem('ajan-ofisi-v2-token'),
            agents: window.__ajanOfisi.state.agents.length
        })""")
        print("token via URL:", info)
        if not info["gateHidden"]:
            failures.append("URL token'ı ile kapı kapanmadı")
        if info["agents"] != 3:
            failures.append("token ile state gelmedi")
        if info["stored"] != "test123":
            failures.append("token localStorage'a yazılmadı")
        if "t=test123" in info["url"]:
            failures.append("token URL'de kaldı")

        # --- service worker + çevrimdışı kabuk ---
        sw = page.evaluate("""async () => {
            if (!('serviceWorker' in navigator)) return 'no-sw';
            try {
                const reg = await navigator.serviceWorker.ready;
                return reg.active ? 'active' : 'pending';
            } catch (e) { return 'error:' + e.message; }
        }""")
        print("service worker:", sw)
        if sw != "active":
            failures.append("service worker aktif değil: %s" % sw)
        ctx.set_offline(True)
        try:
            page.reload(wait_until="domcontentloaded", timeout=15000)
            title_ok = page.title() == "Ajan Ofisi v2"
            has_canvas = page.locator("#scene").count() == 1
            print("offline shell:", title_ok, has_canvas)
            if not (title_ok and has_canvas):
                failures.append("çevrimdışı kabuk yüklenemedi")
        finally:
            ctx.set_offline(False)
        ctx.close()

        # --- token'sız açılış: kapı çıkmalı, sonra girince açılmalı ---
        ctx2 = browser.new_context(viewport={"width": 1200, "height": 800})
        page2 = ctx2.new_page()
        page2.goto(BASE, wait_until="domcontentloaded")
        page2.wait_for_timeout(1200)
        gate_visible = page2.evaluate(
            "!document.getElementById('authGate').classList.contains('hidden')")
        print("gate on plain load:", gate_visible)
        if not gate_visible:
            failures.append("tokensiz açılışta kapı görünmedi")
        page2.fill("#gateToken", "test123")
        page2.click("#gateForm button[type=submit]")
        page2.wait_for_function("document.body.dataset.ready === '1'", timeout=15000)
        gate_hidden = page2.evaluate(
            "document.getElementById('authGate').classList.contains('hidden')")
        print("gate after submit:", gate_hidden)
        if not gate_hidden:
            failures.append("doğru token girilince kapı kapanmadı")
        ctx2.close()

        browser.close()

    if failures:
        print("\nSORUNLAR:")
        for f in failures:
            print(" -", f)
        return 1
    print("\nPWA/token kontrolleri geçti.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
