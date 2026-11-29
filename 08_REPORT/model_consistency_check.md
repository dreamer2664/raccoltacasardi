# Verifica di coerenza degli schizzi 3D

Data: 2026-11-26. Oggetto: escludere che schizzi e modelli 3D “rimettano insieme” immagini di edifici diversi.

## Evidenze usate (solo facciata/ingresso della sede di Via d'Aragona)

| ID | File | Risoluzione | Natura |
|---|---|---|---|
| E1 | `00_MASTER_INDEX/REFERENZE_UTENTE/VIA_D_ARAGONA_Facciata_01.jpg` | 739×415 | Foto utente, primo piano |
| E2 | `00_MASTER_INDEX/REFERENZE_UTENTE/VIA_D_ARAGONA_Facciata_02.jpg` | 640×480 | Foto utente, vista obliqua |
| E3 | `00_MASTER_INDEX/EVIDENZE_FACCIATA/n00047.jpg` (= `CAS-0021`) | 2560×1440 | Foto web, primo piano |
| E4 | `00_MASTER_INDEX/EVIDENZE_FACCIATA/n00041.jpg` | 1500×843 | Foto web, primo piano |
| E5 | `n00053/54/55/57/58.jpg` | 799×400 | Cinque crop della **stessa** foto web, vista ampia |
| E6 | `01_SEDE_CENTRALE/Ingressi/CAS-0058…jpeg` (e CAS-0059) | 1074×1074 | Brochure ufficiale POF |
| E7 | `00_MASTER_INDEX/EVIDENZE_FACCIATA/n00348.jpg` | 2040×1536 | **Scartata**: foto di una targa, non dell'edificio |

## Registrazione geometrica (SIFT + RANSAC, soglia 4 px)

| Coppia | Good matches | Inliers | Giudizio |
|---|---|---|---|
| E1 → E3 | 123 | **110** | Stesso piano di facciata, allineamento perfetto |
| E4 → E3 | 42 | **19** | Stesso edificio, punto di vista leggermente diverso |
| CAS-0021 → E3 | 3000 | **3000** | Duplicate esatto (CAS-0021 = E3), non conteggiata due volte |
| CAS-0058 → E3 | 21 | **8** | Brochure: stessa facciata, risoluzione bassa |
| E2 → E3 | 6 | 0 | Vista troppo obliqua per l'auto-registrazione; coerenza verificata a occhio |
| E5 → E3 | 4 | 0 | 799×400, dettaglio insufficiente; coerenza verificata a occhio |
| E7 → E3 | 93 | 58 | **Falso positivo** da trama tipografica: scartata |

Le immagini E1, E3, E4 e CAS-0058 sono quindi riconducibili allo stesso piano di facciata con evidenza geometrica; E2 ed E5 lo sono per corrispondenza visiva di elementi distintivi.

## Elementi usati negli schizzi — tutti osservati in almeno due viste

| Elemento | Viste | Usato in |
|---|---|---|
| Due pilastri in pietra con testa arrotondata/obliqua | E1, E2, E3, E4, E5, E6 | Elevazione + isometrico |
| Campata centrale incassata con balcone e bandiere | E1, E2, E3, E4, E6 | Elevazione + isometrico |
| Portale in legno scuro con targa “Alfredo Casardi” | E1, E3, E4, E6 | Elevazione + isometrico |
| Fascia rossa sotto il cornicione | E2, E3, E5, E6 | Elevazione + isometrico |
| Due file di finestre nelle ali | E2, E3, E5 | Elevazione + isometrico |
| Gradini di accesso | E1, E2, E6 | Elevazione (tratteggiato) |

## Elementi NON usati perché non verificabili

- Profondità dell'edificio, facciata posteriore, copertura reale, numero di scale interne.
- Dimensioni in metri: non esiste una planimetria attendibile (quella del 2021 è 404).
- Interni: solo CAS-0062/0063 (laboratorio informatico, due foto quasi identiche = **una** vista) e CAS-0074 (sala con finestre, **una** vista). Sono schizzati come moduli separati, **non** collegati tra loro.
- Tutte le immagini in `07_NON_CLASSIFICATO/` — incluse quelle che sembrano interni—sono escluse dagli schizzi.

## Conclusione

I diagrammi SVG `01_SEDE_CENTRALE/SKETCH_3D/facade_elevation.svg` e `massing_isometric.svg` usano esclusivamente gli elementi della tabella “osservati in almeno due viste”. Le quote riportate sono **rapporti** (modulo U), non misure assolute. La massa laterale è tratteggiata in rosso proprio per impedire che venga interpretata come dato acquisito.

## Dalle evidenze alle mesh 3D

Su questa stessa base sono state costruite **mesh 3D reali** in GLB/OBJ, non semplici SVG. La facciata (`build_photo_facade.py`) usa la foto registrata come texture su quadri geometrici con fronte rivolto verso −Y; la profondità nominale è dichiarata non verificata e il retro è cieco. I due interni (`build_models.py`) sono mesh separate, esplicitamente ipotetiche e non collegate alla facciata; il laboratorio è stato corretto dopo confronto con CAS-0062 (tavolo rotondo, non file di banchi). Dettagli e verifica tecnica: `08_REPORT/mesh_3d_manifest.md`.
