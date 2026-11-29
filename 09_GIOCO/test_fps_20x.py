#!/usr/bin/env python3
"""Test FPS 20 volte — certificazione 60 FPS per la release v10.

Apre test_fps.html 20 volte (ricaricando ogni volta), misura i FPS per
ciascuna esecuzione e salva tutte le prove in una zip per la release v10.

Requisito: almeno 60 FPS in tutte e 20 le esecuzioni.
"""

import json
import os
import sys
import zipfile
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

PORT = 8090
BASE_URL = f"http://localhost:{PORT}"
TEST_PAGE = f"{BASE_URL}/test_fps.html"
N_RUNS = 20
FPS_TARGET = 60


def start_server():
    import subprocess
    proc = __import__('subprocess').Popen(
        [sys.executable, "-m", "http.server", str(PORT)],
        cwd="/home/user/raccoltacasardi/09_GIOCO",
        stdout=__import__('subprocess').DEVNULL,
        stderr=__import__('subprocess').DEVNULL,
    )
    return proc


def wait_for_fps(page, timeout=30):
    """Aspetta che la pagina stampi FPS_RESULT via console."""
    result = {"value": None, "received": False}

    def on_console(msg):
        text = msg.text
        if text.startswith("FPS_RESULT:"):
            try:
                result["value"] = int(text.split(":")[1])
                result["received"] = True
            except (ValueError, IndexError):
                pass

    page.on("console", on_console)

    page.goto(TEST_PAGE, wait_until="domcontentloaded")

    # Aspetta fino a timeout secondi
    import time
    start = time.time()
    while not result["received"]:
        if time.time() - start > timeout:
            break
        page.wait_for_timeout(200)

    return result


def main():
    proc = start_server()
    import time
    time.sleep(1.5)

    results = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=False,
                args=[
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-gpu-sandbox",
                    "--enable-features=WebGL,WebGL2",
                    "--display=:99",
                ],
            )

            for run in range(1, N_RUNS + 1):
                context = browser.new_context(
                    viewport={"width": 1280, "height": 720},
                )
                page = context.new_page()

                print(f"[RUN {run:2d}/{N_RUNS}] Avvio test FPS…", flush=True)
                result = wait_for_fps(page, timeout=45)

                if result["received"]:
                    fps = result["value"]
                    passed = fps >= FPS_TARGET
                    results.append({
                        "run": run,
                        "fps": fps,
                        "passed": passed,
                        "target": FPS_TARGET,
                        "timestamp": datetime.now().isoformat(),
                    })
                    status = "PASS" if passed else "FAIL"
                    print(f"[RUN {run:2d}/{N_RUNS}] FPS = {fps} -> {status}", flush=True)
                else:
                    results.append({
                        "run": run,
                        "fps": None,
                        "passed": False,
                        "target": FPS_TARGET,
                        "error": "timeout",
                        "timestamp": datetime.now().isoformat(),
                    })
                    print(f"[RUN {run:2d}/{N_RUNS}] TIMEOUT -> FAIL", flush=True)

                context.close()

            browser.close()

    finally:
        proc.terminate()
        proc.wait()

    # Riepilogo
    passed_count = sum(1 for r in results if r["passed"])
    all_passed = passed_count == N_RUNS
    fps_values = [r["fps"] for r in results if r["fps"] is not None]

    print()
    print("=" * 50)
    print(f"RISULTATI TEST FPS: {passed_count}/{N_RUNS} superati")
    print(f"Target: {FPS_TARGET} FPS")
    if fps_values:
        print(f"Min: {min(fps_values)} FPS, Max: {max(fps_values)} FPS, "
              f"Media: {sum(fps_values)/len(fps_values):.1f} FPS")
    print("Tutti i test superati:" , all_passed)
    print("=" * 50)

    # Salva risultati JSON
    output_dir = Path("/home/user/raccoltacasardi/09_GIOCO")
    results_file = output_dir / "fps_test_results.json"
    report = {
        "test": "FPS certification",
        "target_fps": FPS_TARGET,
        "n_runs": N_RUNS,
        "passed_count": passed_count,
        "all_passed": all_passed,
        "date": datetime.now().isoformat(),
        "results": results,
    }
    with open(results_file, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"\nRisultati salvati in: {results_file}")

    # Crea zip con le prove
    zip_path = output_dir / "fps_test_proofs.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(results_file, arcname="fps_test_results.json")
        # Aggiungi anche il file di test per riferimento
        test_file = output_dir / "test_fps.html"
        if test_file.exists():
            zf.write(test_file, arcname="test_fps.html")
    print(f"Prove salvate in: {zip_path}")

    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
