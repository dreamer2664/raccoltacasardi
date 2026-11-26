# Manifesto dei modelli 3D reali — Liceo Casardi, Via d'Aragona

Data: 2026-11-26. I file seguenti sono **mesh 3D reali** (geometria indicizzata in GLB 2.0 e OBJ), non disegni vettoriali. Gli SVG in `01_SEDE_CENTRALE/SKETCH_3D/` restano soltanto diagrammi di supporto.

| File GLB / OBJ | Contenuto | Stato dell'evidenza |
|---|---|---|
| `facade_verified_front_plus_nominal_depth.glb` / `.obj` | 39 geometrie, 484 triangoli. Fronte della facciata (pilastri, ali, fascia rossa, finestre, balcone, bandiere, portale, targa, gradini) con spessore nominale. | Elementi frontali osservati in almeno due viste; **profondità D = 120 unità non verificata**, così come il profilo della copertura. |
| `facade_verified_front_plane.glb` / `.obj` | 36 geometrie, 448 triangoli. Lo stesso fronte ridotto a un piano quasi bidimensionale, senza spessore e gradini. | Solo elementi frontali verificati; utile come base minima, non come ricostruzione dell'edificio. |
| `interior_lab_hypothesis.glb` / `.obj` | 19 geometrie, 228 triangoli. Laboratorio: tre pareti, finestre, file di banchi e monitor. | **Ipotesi**: ispirata a CAS-0062/0063 (due crop della stessa foto). Dimensioni, numero di postazioni e posizionamento non verificati. |
| `interior_hall_hypothesis.glb` / `.obj` | 21 geometrie, 252 triangoli. Sala: tre pareti, tre finestre, tavolo e sedie. | **Ipotesi**: ispirata a CAS-0074. Dimensioni, arredi e collegamenti con il resto dell'edificio non verificati. |

## Coordinate e unità

- `X` = orizzontale, `Z` = verticale, `Y` = profondità; **il fronte verificato guarda verso −Y**.
- `U` = larghezza della campata centrale = 100 unità del modello. Non esistono misure in metri: tutti i rapporti derivano dalle foto, non da planimetrie.
- La targa e le scritte sono rappresentate come geometria semplificata: il testo leggibile nelle foto non è stato ricostruito come caratteri tipografici.

## Verifica tecnica

- Generazione: `01_SEDE_CENTRALE/SKETCH_3D/build_models.py` (trimesh + shapely/mapbox_earcut).
- Riapertura e conteggio: `python3 99_WORK/verify_meshes.py`; tutti i GLB si caricano, hanno triangoli e un OBJ compagno.
- Anteprima `facade_3d_preview.png`: proiezione ortografica dal fronte (**−Y**, `yaw=0`, `pitch=0`), non dal retro. È una verifica visiva, non una foto.
- Le due mesh interne **non sono agganciate** alla facciata: non esiste evidenza che giungano a quel piano o a quegli ambienti.

## Limiti dichiarati

Non sono ricostruiti: retro dell'edificio, copertura reale, scale, pianerottoli, uffici, servizi, impianti, Aula Magna verificata. Nessuna profondità, quota assoluta o collegamento interno è presentato come dato acquisito. La soglia delle 500 fotografie qualificate resta non raggiunta (315 record in archivio, 10 attribuiti alla sede centrale).
