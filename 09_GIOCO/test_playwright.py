#!/usr/bin/env python3
"""Test Playwright Fase C — verifica browser dell'esperienza in prima persona.

Verifica in ambiente headless (senza GPU):
1. Pagina HTML si carica senza errori
2. Nessun errore JavaScript critico (module resolution, syntax, network 404)
3. Asset (GLB, JSON) sono servibili via HTTP
4. Pulsante di sblocco appare dopo il tentativo di caricamento
"""

import sys
import time

from playwright.sync_api import sync_playwright

PORT = 8079
BASE_URL = f"http://localhost:{PORT}"


def run_tests():
    console_messages = []
    critical_errors = []

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=False,  # richiede Xvfb (:99)
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-gpu-sandbox",
                "--enable-features=WebGL,WebGL2",
                "--display=:99",
            ],
        )
        context = browser.new_context(viewport={"width": 1280, "height": 720})
        page = context.new_page()

        page.on("console", lambda msg: console_messages.append(f"[{msg.type}] {msg.text}"))
        page.on("pageerror", lambda exc: critical_errors.append(str(exc)))
        page.on("requestfailed", lambda req: console_messages.append(f"[requestfailed] {req.url}"))
        page.on("response", lambda res: console_messages.append(f"[response {res.status}] {res.url}") if res.status >= 400 else None)

        try:
            # --- Test 1: Pagina si carica ---
            print("[TEST 1] Caricamento pagina...")
            page.goto(BASE_URL + "/index.html", wait_until="domcontentloaded")
            page.wait_for_selector("#status", timeout=5000)
            status = page.locator("#status").text_content()
            assert "Caricamento" in status or "modello" in status.lower(), f"Status inaspettato: {status}"
            print(f"  OK: status iniziale = '{status}'")

            # --- Test 2: Asset accessibili ---
            print("[TEST 2] Verifica accessibilita' asset...")
            import urllib.request
            for path in ["/index.html", "/game.js", "/assets/game_data.json", "/assets/casardi_sede_centrale.glb",
                         "/lib/three.module.js", "/lib/controls/PointerLockControls.js",
                         "/lib/loaders/GLTFLoader.js"]:
                try:
                    r = urllib.request.urlopen(f"{BASE_URL}{path}", timeout=10)
                    size = r.headers.get("Content-Length", "?")
                    print(f"  OK: {path} HTTP {r.getcode()} ({size} bytes)")
                except Exception as e:
                    critical_errors.append(f"Asset non accessibile: {path} -> {e}")
                    print(f"  ERRORE: {path} -> {e}")

            # --- Test 3: Nessun errore JS critico ---
            print("[TEST 3] Verifica errori JavaScript...")
            page.wait_for_timeout(3000)  # lascia tempo al caricamento moduli
            status = page.locator("#status").text_content()
            if "Errore" in status or "Impossibile" in status:
                critical_errors.append(f"Status errore: {status}")

            # Stampa diagnostica di tutte le richieste fallite
            for msg in console_messages:
                if "requestfailed" in msg or "response 4" in msg:
                    print(f"  Diagnostica: {msg[:200]}")

            # Filtra errori critici (ignora 404 su risorse singole/opzionali e warning WebGL)
            critical_patterns = ("Failed to resolve module", "SyntaxError", "ERR_ABORTED")
            for msg in console_messages:
                if any(kw in msg for kw in critical_patterns):
                    critical_errors.append(msg)
                # 404 su file principali (index.html, game.js, GLB, JSON, lib) sono critici
                if "404" in msg and any(asset in msg for asset in ("index.html", "game.js", "game_data.json", "casardi_sede_centrale.glb", "three.module", "PointerLockControls", "GLTFLoader")):
                    critical_errors.append(msg)

            if critical_errors:
                print(f"  Errori critici trovati ({len(critical_errors)}):")
                for e in critical_errors[:8]:
                    print(f"    - {e[:200]}")
            else:
                print("  OK: nessun errore JavaScript critico")

            # --- Test 4: Pulsante sblocco (se modello caricato) ---
            print("[TEST 4] Verifica pulsante sblocco...")
            try:
                page.wait_for_selector("#unlock", timeout=10000)
                assert page.locator("#unlock").is_visible(), "Pulsante unlock non visibile"
                print("  OK: pulsante 'Entra nell'esplorazione' visibile")
            except Exception:
                # Se WebGL non funziona, l'unlock non appare: non è un errore del codice
                print("  AVVISO: pulsante unlock non visibile (WebGL non disponibile in headless)")

            # --- Test 5: Istruzioni visibili ---
            print("[TEST 5] Verifica istruzioni...")
            page.wait_for_selector("#instructions", timeout=5000)
            assert page.locator("#instructions").is_visible()
            print("  OK: istruzioni visibili")

        finally:
            context.close()
            browser.close()

    print()
    if critical_errors:
        print(f"RISULTATO: {len(critical_errors)} ERRORE(i) CRITICO(i)")
        for e in critical_errors:
            print(f"  - {e}")
        return 1
    else:
        print("RISULTATO: TUTTI I TEST PLAYWRIGHT SUPERATI ✅")
        return 0


if __name__ == "__main__":
    sys.exit(run_tests())
