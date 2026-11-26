# Dossier per la ricostruzione architettonica — Liceo Casardi, Via d'Aragona

Aggiornato dopo la verifica stretta del 2026-11-26. **Solo 10 immagini** sono attribuite alla sede centrale con evidenza sufficiente; tutte le altre sono in `07_NON_CLASSIFICATO/` e non sono usate per il modello.

## Base di evidenza

- Due foto fornite dall'utente (`00_MASTER_INDEX/REFERENZE_UTENTE/`).
- Quattro foto web della stessa facciata (`00_MASTER_INDEX/EVIDENZE_FACCIATA/`), di cui una registrata con 110 inlier SIFT contro la foto utente.
- Brochure ufficiale POF (facciata/ingresso e laboratorio informatico).
- Una foto del sito ufficiale di una sala interna con finestre.

Dettagli e match: `08_REPORT/model_consistency_check.md`.

## Architettura verificata (fronte)

- Corpo principale a **due livelli** con ali laterali in intonaco chiaro.
- **Due pilastri in pietra chiara**, più alti del cornicione, con testa arrotondata/obliqua: elemento più distintivo, presente in tutte le viste.
- Campata centrale incassata: **balcone con ringhiera** al primo piano, bandiere italiana ed europea, portale d'ingresso in legno scuro con targa “Liceo Classico Statale Alfredo Casardi Barletta”.
- **Fascia rossa** continua sotto il cornicione delle ali.
- Finestre rettangolari a due livelli nelle ali, con cornici chiare e intelaiature scure.
- Gradini di accesso e muretto basso nel piazzale (quote non verificabili).

## Architettura verificata (interni, parziale)

- **Laboratorio informatico**: tavolo/blocco rotondo blu con laptop e sedie blu, pareti divisorie scure, schermo di proiezione (CAS-0062/0063: una sola vista, due crop quasi identici). La vecchia ipotesi di banchi in file è stata scartata come non conforme alla foto.
- **Sala interna** (CAS-0074): tre finestre alte lungo una parete, tavolo rettangolare, pareti chiare.

## Rapporti geometrici usati negli schizzi

Modulo U = larghezza della campata centrale fra i pilastri.

| Rapporto | Valore |
|---|---|
| Larghezza pilastro | ≈ 1,40 U |
| Altezza facciata fino al cornicione | ≈ 2,53 U |
| Altezza pilastri oltre il cornicione | ≈ 0,37 U |
| Larghezza finestra alias | ≈ 0,70 U |
| Altezza finestra | ≈ 0,65 U |

Le quote sono **rapporti**, non metri. Nessuna planimetria affidabile è disponibile.

## Modelli 3D reali prodotti (GLB/OBJ)

La consegna 3D è costituita da mesh con geometria:

- `facade_photo_textured.glb` (con texture incorporata) e `.obj`/`.mtl`/`material_0.png` — facciata fototexturizzata dalla foto registrata CAS-0021; profondità **nominale, non misurata**. Generate da `01_SEDE_CENTRALE/SKETCH_3D/build_photo_facade.py`.
- `interior_lab_hypothesis.glb/.obj` — tavolo rotondo, laptop e sedie blu, schermo; **ipotesi** da CAS-0062/0063.
- `interior_hall_hypothesis.glb/.obj` — aula per orchestra con finestre alte, lavagna, sedie e leggii; **ipotesi** da CAS-0074. Generate da `01_SEDE_CENTRALE/SKETCH_3D/build_models.py`.

Le anteprime `facade_photo_textured_front.png` e `_3q.png` mostrano il fronte da −Y e una vista obliqua (da +Y si vede solo il retro cieco). Coordinate, rapporti U, conteggi e limiti: `08_REPORT/mesh_3d_manifest.md`. I precedenti modelli schematici a scatole sono stati rimossi.

## Diagrammi SVG di supporto (non sostituiscono le mesh)

- `01_SEDE_CENTRALE/SKETCH_3D/facade_elevation.svg` — elevazione frontale, elementi verificati in nero, incognite in rosso tratteggiato.
- `01_SEDE_CENTRALE/SKETCH_3D/massing_isometric.svg` — massa isometrica; la profondità è dichiarata non nota.
- `01_SEDE_CENTRALE/SKETCH_3D/interior_modules.svg` — due moduli interni separati, esplicitamente non collegati.

## Ambienti senza riferimenti

Scale, pianerottoli, uffici, servizi, depositi, facciata posteriore, copertura, impianti, Aula Magna verificata. Qualsiasi ricostruzione di questi ambienti sarebbe invenzione.

## Fotografie più utili (10)

| ID | Ruolo |
|---|---|
| CAS-0021 | Facciata 2560×1440, match geometrico principale |
| CAS-0040 | Facciata, seconda angolazione |
| CAS-0044 | Ingresso e targa |
| CAS-0052 / CAS-0053 | Facciata da brochure ufficiale |
| CAS-0058 / CAS-0059 | Ingresso da brochure ufficiale |
| CAS-0062 / CAS-0063 | Laboratorio informatico (una vista) |
| CAS-0074 | Sala interna con finestre (una vista) |
