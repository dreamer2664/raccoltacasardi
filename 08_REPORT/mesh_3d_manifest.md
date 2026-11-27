# Manifesto dei Modelli 3D — Ricostruzione Blender del Liceo "A. Casardi" (Via d'Aragona 100, Barletta)

Aggiornato il 2026-11-27. Tutti i modelli precedenti con foto incollate (`facade_photo_textured.*`) sono stati **rimossi** come richiesto dall'utente: il complesso è stato **interamente modellato in Blender 4.3.2 con geometria 3D architettonica pulita e materiali PBR procedurali (zero foto incollate)**, basandosi sull'analisi sistematica di **646 immagini georeferenziate** raccolte lungo le 4 vie del perimetro + viste satellitari + impronta metrica OpenStreetMap.

## 1. Modello primario dell'intero plesso scolastico (Blender 4.3.2)

| File | Formato e metrica | Contenuto architettonico verificato |
|---|---|---|
| `01_SEDE_CENTRALE/SKETCH_3D/casardi_sede_centrale.glb` | **glTF 2.0 binario (4,2 MB)**, 25 mesh raggruppate per materiale PBR, **51.960 vertici, 42.299 poligoni**, scala reale **1 unità = 1,00 metro**, **zero foto/texture incollate** | Intero isolato scolastico tra **Via Ferdinando I d'Aragona** (Nord), **Via Ruggiero Vitrani** (Est), **Via Libertà** (Sud) e **Via Alfredo Casardi** (Ovest): corpo storico a C (78,8 × 64,2 m), pronao monumentale con i 2 pilastri semicilindrici a corsi di pietra di Trani, 3 gradoni laterali, scalinata centrale a 7 alzate, portone ligneo con targa, loggia al piano nobile con 3 bandiere, finestre sfondate di 36 cm con infissi tripartiti e vetri, lesene giganti, zoccolo bugnato con griglie seminterrato, cornicione rosso granata, **esedra semicircolare** sul cortile, **corpo Sud a 3 piani** con scala antincendio esterna, **impianti fotovoltaici** sui tetti (Ala Nord-Ovest e Corpo Sud), **2 campi sportivi** nel cortile, piazzale, aiuole con siepi, panchine e cancellate perimetrali. |
| `01_SEDE_CENTRALE/SKETCH_3D/casardi_sede_centrale.blend` | **File nativo Blender 4.3.2 (3,8 MB)** con collezioni ordinate, materiali Principled BSDF e illuminazione solare | Sorgente modificabile direttamente in Blender. |
| `01_SEDE_CENTRALE/SKETCH_3D/casardi_sede_centrale.obj` + `.mtl` | **Wavefront OBJ + MTL (3,4 MB)** | Esportazione universale per software CAD/3D esterni. |
| `01_SEDE_CENTRALE/SKETCH_3D/build_blender_casardi.py` | Script Python `bpy` + `bmesh` riproducibile | Ricostruisce da zero `.blend`, `.glb`, `.obj`/`.mtl` e i 6 render Cycles. |

## 2. Render di controllo ad alta risoluzione (Cycles 1600×1000)

- `render_01_front_via_aragona.png` — Prospetto principale Nord completo su Via Ferdinando I d'Aragona 100
- `render_02_pronao_ingresso_100.png` — Dettaglio ravvicinato del pronao monumentale in pietra di Trani, scalinata, portale e loggia
- `render_03_birdseye_3q_NE.png` — Vista aerea 3/4 da Nord-Est (Via Ferdinando I d'Aragona / Via Ruggiero Vitrani)
- `render_04_birdseye_3q_SW.png` — Vista aerea 3/4 da Sud-Ovest (Via Libertà / Via Alfredo Casardi, rampa, scala esterna, fotovoltaico)
- `render_05_cortile_ed_esedra.png` — Vista del cortile interno con l'esedra semicircolare e i due campi sportivi
- `render_06_zenith_coperture.png` — Vista zenitale delle coperture e del cortile (confrontabile 1:1 con `SAT_02_zoom_intero_plesso.jpg`)

## 3. Modelli interni separati (ipotesi esplicite da singole foto interne)

- `interior_lab_hypothesis.glb/.obj` + `interior_lab_preview.png` — Ipotesi laboratorio informatico da CAS-0062/0063
- `interior_hall_hypothesis.glb/.obj` + `interior_hall_preview.png` — Ipotesi aula musica/prove orchestrali da CAS-0074

## 4. Database fotografico di rilievo (>= 500 immagini superate)

- Totale generale in `00_MASTER_INDEX/images.csv`: **961 immagini** (**656 Sede Centrale** + 305 Non Classificato).
- Rilievo sistematico Mappe / Street View / Satellite in `01_SEDE_CENTRALE/RILIEVO_STREETVIEW_SATELLITE/` e `00_MASTER_INDEX/streetview_survey_index.csv`: **646 immagini verificate** lungo l'intero giro:
  1. `01_VIA_D_ARAGONA_PARTENZA` (dal civico ~100 verso Est)
  2. `02_VIA_RUGGIERO_VITRANI` (da Nord a Sud)
  3. `03_VIA_LIBERTA` (da Est a Ovest)
  4. `04_VIA_ALFREDO_CASARDI` (da Sud a Nord)
  5. `05_VIA_D_ARAGONA_RITORNO` (dall'angolo Ovest fino al civico ~100)
  6. `06_SATELLITE_E_ORTOFOTO` (Google Satellite multi-zoom + Esri World Imagery)
  7. `07_APPLE_LOOKAROUND_E_MAPILLARY` (Apple Look Around via Chromium + Mapillary)

## 5. Rigenerazione e validazione

```bash
blender --background --python 01_SEDE_CENTRALE/SKETCH_3D/build_blender_casardi.py
python3 99_WORK/verify_meshes.py
```
