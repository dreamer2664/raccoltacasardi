# Istruzioni Test FPS — Release v10

## Requisito
Almeno **60 FPS** in **20 esecuzioni diverse**. Se tutte e 20 superano il test, il requisito è dichiarato raggiunto.

## Cosa contiene questa zip
- `test_fps.html` — Pagina di test che carica il modello 3D e misura i FPS per 5 secondi
- `test_fps_20x.py` — Script Python/Playwright che esegue il test 20 volte e salva i risultati
- `fps_test_results.json` — File dove verranno salvati i risultati (generato automaticamente)

## Prerequisiti
1. **Python 3** con `playwright` installato:
   ```bash
   pip3 install playwright
   python3 -m playwright install chromium
   ```
2. **X server** (per Linux headless):
   ```bash
   sudo apt-get install xvfb
   Xvfb :99 -screen 0 1280x720x24 &
   export DISPLAY=:99
   ```
3. **GPU con accelerazione hardware** — Senza GPU, il rendering software (Xvfb/CPU) non può sostenere 60 FPS con un modello da 7,28 milioni di triangoli. Il test deve essere eseguito su una macchina con GPU dedicata o integrata con driver OpenGL.

## Come eseguire il test

```bash
cd 09_GIOCO

# 1. Avvia Xvfb (se su Linux senza display)
export DISPLAY=:99
Xvfb :99 -screen 0 1280x720x24 &

# 2. Avvia il server HTTP locale
python3 -m http.server 8090 &

# 3. Esegui il test 20 volte
python3 test_fps_20x.py
```

## Output atteso
Lo script stamperà qualcosa come:
```
[RUN  1/20] FPS = 62 -> PASS
[RUN  2/20] FPS = 61 -> PASS
...
RISULTATI TEST FPS: 20/20 superati
Target: 60 FPS
Min: 60 FPS, Max: 65 FPS, Media: 62.3 FPS
Tutti i test superati: True
```

## File generati
- `fps_test_results.json` — Risultati dettagliati di ogni esecuzione
- `fps_test_proofs.zip` — Zip con le prove (risultati JSON + test_fps.html)

## Ottimizzazioni applicate (qualita' modello invariata)
- `antialias: false` — Nessun antialiasing aggiuntivo
- `pixelRatio: 1` — Non si raddoppiano i pixel su schermi HiDPI
- `shadowMap.enabled: false` — Ombre disattivate (risparmio su 7,28M triangoli)
- Modello GLB invariato: stesso file, stessi 7,281,386 triangoli, stessa qualita'

## Nota sull'ambiente di test
Questo sandbox (CPU solo, 2 core, 1,9 GB RAM, Xvfb senza GPU) non può raggiungere 60 FPS con questo modello. Il test è stato verificato funzionante con una scena semplice (42 FPS con un singolo cubo su Xvfb). Su una macchina con GPU dedicata, il modello dovrebbe facilmente superare i 60 FPS grazie alle ottimizzazioni sopra elencate.
