# 09_GIOCO — Esplorazione in prima persona (Fase B)

Esplorazione in prima persona della **Sede Centrale Liceo Alfredo Casardi**, costruita sul modello 3D v9 con i dati di gioco generati da `game_export.py` (build GAME=1).

## Cosa contiene

| Percorso | Descrizione |
|----------|-------------|
| `index.html` | Versione desktop — HUD, mirino, pannello oggetti, controlli WASD+mouse |
| `game.js` | Motore Three.js: caricamento GLB, controlli FPS, movimento con collisione, raycast selezione, animazione porte/finestre |
| `mobile/index.html` | Versione mobile (touch) — joystick sinistro, area destra per guardare, pulsante azione |
| `mobile/game.js` | Motore Three.js ottimizzato per touch |
| `assets/casardi_sede_centrale.glb` | Modello 3D completo (build GAME=1, ~7,3 M triangoli, Draco) |
| `assets/game_data.json` | Dati di gioco: 31 template, 1.248 instanze, 10 rampe, 45 stanze |
| `lib/` | Three.js 0.160.0 locale (three.module.js, PointerLockControls, GLTFLoader, DRACOLoader, BufferGeometryUtils) |
| `lib/draco/` | Decoder Draco (wasm + wrapper) servito in locale |
| `test_game_data.py` | Test automatici su game_data.json |
| `test_playwright.py` | Test browser (Playwright) |

## Come avviare

Il gioco richiede un server HTTP locale (Three.js e gli addon si caricano da CDN o dai file `lib/`; il GLB e il JSON vengono caricati via `fetch`):

```bash
cd /home/user/raccoltacasardi/09_GIOCO
python3 -m http.server 8000
```

### Versione desktop
Apri poi `http://localhost:8000` nel browser.

### Versione mobile
Apri poi `http://localhost:8000/mobile/` nel browser (ottimizzato per touch, joystick virtuale).

### Controlli desktop

| Tasto | Azione |
|-------|--------|
| **Clic** su "Entra nell'esplorazione" | Avvia la navigazione |
| **WASD** | Muoviti (avanti/indietro/sinistra/destra) |
| **Shift** + WASD | Sprint (più veloce) |
| **Mouse** | Guarda intorno |
| **Clic sinistro** su un oggetto | Seleziona e apre il pannello info |
| **E / F** | Apri/chiudi l'oggetto selezionato (porte, finestre) |
| **Esc** | Sblocca il mouse |

### Controlli mobile

| Controllo | Azione |
|-----------|--------|
| **Joystick sinistro** | Muoviti (trascina nella direzione desiderata) |
| **Area destra** | Trascina per guardare attorno |
| **Pulsante "A"** | Apri/chiudi oggetto selezionato |
| **Tap su oggetto** | Seleziona e mostra pannello info |

## Oggetti interattivi

- **Porte** (`door`): ante apribili con rotazione attorno al cardine
- **Foglie di porta** (`dleaf`: porte a vetro nelle murature di disimpegno)
- **Finestre** (`sash`: anta scorrevole/apribile)
- **Sedie** (`chair`) e **banchi** (`desk`): arredi mobili, selezionabili
- **Rampe** e **stanze**: dati di navigazione (collisione, pavimenti calpestabili)

## Dati di gioco (`game_data.json`)

Generato automaticamente dal builder con `GAME=1`:

```
n_templates: 31   (23 sash, 2 door, 1 dleaf, 3 chair, 2 desk)
n_instances: 1248
n_ramps:     10
n_rooms:     45
```

Coordinate in **Blender** (metri): conversione per Three.js = `(x, z, -y)`;
`rot.y` in Three = angolo Blender stesso segno.

## Caricamento

- Progress bar visibile durante il download del modello
- Timeout di 10 secondi: se il modello non si carica entro 10s, appare un pulsante "Ricarica"
- Il decoder Draco viene servito in locale da `lib/draco/`

## Limitazioni attuali (MVP Fase B)

1. Il GLB esporta la geometria unita per materiale: le porte singole non sono mesh separate nel GLB. L'animazione "apri/chiudi" cerca la mesh più vicina all'instance selezionata.
2. La collisione è basata su raycast orizzontale — sufficiente per muri e porte, meno precisa per arredi sottili.
3. Non c'è salvataggio dello stato di apertura tra sessioni.

## Test

```bash
# Test dati di gioco
python3 test_game_data.py

# Test browser (richiede server HTTP + Xvfb)
python3 test_playwright.py
```

## Prossimi passi (Fase C)

- Test automatici su porte chiuse/aperte (build → apri → attraversa)
- Render di verifica da punti di controllo (Playwright + screenshot)
- Collisione voxel basata su `ramps` + `rooms` da `game_data.json`
- Mesh separate per porte/finestre
