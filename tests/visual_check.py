"""Ajan Ofisi v2 — Playwright ile görsel/akış kontrolü.

Çalıştırma (sunucu 8768'de açıkken):
    D:\\Projects\\ajan-ofisi\\.venv\\Scripts\\python.exe tests\\visual_check.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8768/"
OUT = Path(__file__).resolve().parent / "artifacts"
OUT.mkdir(parents=True, exist_ok=True)


def wait_ready(page, timeout=15000):
    page.wait_for_function("document.body.dataset.ready === '1'", timeout=timeout)


def collect_errors(page):
    errors = []

    def on_console(msg):
        if msg.type == "error":
            errors.append("console: " + msg.text)

    def on_pageerror(err):
        errors.append("pageerror: " + str(err))

    page.on("console", on_console)
    page.on("pageerror", on_pageerror)
    return errors


def main() -> int:
    failures = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)

        # ---------------- masaüstü ----------------
        desktop = browser.new_context(viewport={"width": 1440, "height": 900})
        page = desktop.new_page()
        errs = collect_errors(page)
        page.goto(BASE, wait_until="domcontentloaded")
        wait_ready(page)
        page.wait_for_timeout(1200)
        page.screenshot(path=str(OUT / "pw-desktop.png"))
        info = page.evaluate("""() => ({
            agents: window.__ajanOfisi.state.agents.map(a => ({id:a.id, status:a.status})),
            selected: window.__ajanOfisi.state.selected,
            ready: document.body.dataset.ready,
            hasError: !!document.getElementById('jsError'),
            minimap: (() => { const r = document.getElementById('minimap').getBoundingClientRect();
                              return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)}; })(),
            canvas: (() => { const r = document.getElementById('scene').getBoundingClientRect();
                             return {w: Math.round(r.width), h: Math.round(r.height)}; })()
        })""")
        print("desktop:", info)
        if len(info["agents"]) != 3:
            failures.append("masaüstünde 3 ajan yok")
        if info["hasError"]:
            failures.append("masaüstü JS hatası var")

        # zoom in iki kez
        page.click('[data-cam="in"]')
        page.click('[data-cam="in"]')
        page.wait_for_timeout(600)
        page.screenshot(path=str(OUT / "pw-desktop-zoom.png"))

        # prompt gönder (editör)
        page.select_option("#target", "editor")
        page.fill("#prompt", "Playwright testi: kısa bir not yaz")
        page.click("#send")
        page.wait_for_timeout(3000)
        page.screenshot(path=str(OUT / "pw-desktop-after-send.png"))
        sent_info = page.evaluate("""() => {
            const a = window.__ajanOfisi.state.agents.find(x => x.id === 'editor');
            return {status:a.status, logs:a.logs.length, prompt:a.last_prompt};
        }""")
        print("editor after send:", sent_info)
        if sent_info["logs"] < 1:
            failures.append("editör görevi günlük üretmedi")
        if errs:
            failures.append("masaüstü konsol: " + "; ".join(errs[:3]))
        desktop.close()

        # ---------------- mobil ----------------
        mobile = browser.new_context(
            viewport={"width": 390, "height": 844},
            device_scale_factor=2,
            is_mobile=True,
            has_touch=True,
            user_agent=("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                        "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"),
        )
        mpage = mobile.new_page()
        merrs = collect_errors(mpage)
        mpage.goto(BASE, wait_until="domcontentloaded")
        wait_ready(mpage)
        mpage.wait_for_timeout(1200)
        mpage.screenshot(path=str(OUT / "pw-mobile.png"))
        minfo = mpage.evaluate("""() => {
            const mini = document.getElementById('minimap').getBoundingClientRect();
            const panel = document.getElementById('panel').getBoundingClientRect();
            return {
                innerWidth: window.innerWidth,
                innerHeight: window.innerHeight,
                mini: {x: Math.round(mini.x), y: Math.round(mini.y), w: Math.round(mini.width)},
                panelBottom: Math.round(panel.bottom),
                panelTop: Math.round(panel.top),
                selected: window.__ajanOfisi.state.selected,
                hasError: !!document.getElementById('jsError')
            };
        }""")
        print("mobile:", minfo)
        if minfo["innerWidth"] != 390:
            failures.append("mobil viewport 390 değil: %s" % minfo["innerWidth"])
        if minfo["mini"]["x"] + minfo["mini"]["w"] > 391:
            failures.append("minimap ekran dışına taşıyor")
        if minfo["hasError"]:
            failures.append("mobil JS hatası var")

        # minimap'te araştırma ajanının noktasına dokun → sheet açılmalı
        mini = mpage.locator("#minimap").bounding_box()
        if mini:
            # ajan konumu bilinmiyor; ilk masa bölgesine (world x=330) dokun
            wx, wy = 330 / 1440, 0.34
            mpage.mouse.click(mini["x"] + mini["width"] * wx, mini["y"] + mini["height"] * wy)
            mpage.wait_for_timeout(900)
            opened = mpage.evaluate("document.getElementById('panel').classList.contains('open')")
            print("mobile sheet open:", opened)
            if not opened:
                failures.append("mobil ajan detayı açılmadı")
            mpage.screenshot(path=str(OUT / "pw-mobile-sheet.png"))
            # kapat
            mpage.click("#panelClose")
            mpage.wait_for_timeout(400)

        # mobil prompt gönder
        mpage.fill("#prompt", "Mobil test görevi")
        mpage.click("#send")
        mpage.wait_for_timeout(1500)
        mpage.screenshot(path=str(OUT / "pw-mobile-after-send.png"))
        if merrs:
            failures.append("mobil konsol: " + "; ".join(merrs[:3]))
        mobile.close()

        # ---------------- dolaşma (gerçek zaman) ----------------
        wander = browser.new_context(viewport={"width": 1440, "height": 900})
        wpage = wander.new_page()
        werrs = collect_errors(wpage)
        wpage.goto(BASE, wait_until="domcontentloaded")
        wait_ready(wpage)
        wpage.wait_for_timeout(24000)
        wpage.screenshot(path=str(OUT / "pw-desktop-wander.png"))
        statuses = wpage.evaluate("window.__ajanOfisi.state.agents.map(a => a.id + ':' + a.status)")
        print("wander statuses:", statuses)
        if werrs:
            failures.append("dolaşma konsol: " + "; ".join(werrs[:3]))
        wander.close()

        browser.close()

    if failures:
        print("\nSORUNLAR:")
        for f in failures:
            print(" -", f)
        return 1
    print("\nTüm kontroller geçti.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
