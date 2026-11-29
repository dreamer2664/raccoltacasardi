# 09_GIOCO — Esplorazione in prima persona (Fase B)

Esplorazione in prima persona della **Sede Centrale Liceo Alfredo Casardi**, costruita sul modello 3D v8 con i dati di gioco generati da `game_export.py` (build GAME=1).

## Cosa contiene

| File | Descrizione |
|------|-------------|
| `index.html` | Paginata di lancio con HUD, mirino, pannello oggetti |
| `game.js` | Motore Three.js: caricamento GLB, controlli FPS (PointerLock), movimento con collisione, raycast selezione, animazione porte/finestre |
| `assets/casardi_sede_centrale.glb` | Modello 3D completo (build GAME=1, ~6,1 M triangoli, Draco) |
| `assets/game_data.json` | Dati di gioco: 31 template, 1248 instanze, 10 rampe, 45 stanze |

## Come avviare

Il gioco richiede un server HTTP locale (Three.js si carica da CDN; il GLB e il JSON vengono caricati via `fetch`):

```bash
cd /home/user/raccoltacasardi/09_GIOCO
python3 -m http.server 8000
```

Apri poi `http://localhost:8000` nel browser.

### Controlli

| Tasto | Azione |
|-------|--------|
| **Clic** su "Entra nell'esplorazione" | Blocca il mouse e avvia la navigazione |
| **WASD** | Muoviti (avanti/indietro/sinistra/destra) |
| **Mouse** | Guarda intorno |
| **Clic sinistro** su un oggetto | Seleziona e apre il pannello info |
| **E / F** | Apri/chiudi l'oggetto selezionato (porte, finestre, scuri) |
| **Esc** | Sblocca il mouse |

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

## Limitazioni attuali (MVP Fase B)

1. Il GLB esporta la geometria unita per materiale: le porte singole non sono mesh separate nel GLB. L'animazione "apri/chiudi" cerca la mesh più vicina all'instance selezionata; in caso di mesh molto grandi (porte unite) il targeting può essere approssimativo.
2. La collisione è basata su raycast orizzontale (4 direzioni + centro) — sufficiente per muri e porte, meno precisa per arredi sottili.
3. Non c'è salvataggio dello stato di apertura tra sessioni.

## Prossimi passi (Fase C)

- Test automatici su porte chiuse/aperte (build → apri → attraversa)
- Render di verifica da punti di controllo (Playwright + screenshot)
- Collisione voxel basata su `ramps` + `rooms` da `game_data.json`
- Mesh separate per porte/finestre (esportazione per-template invece che per materiale)
