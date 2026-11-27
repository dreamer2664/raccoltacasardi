# Manifesto dei Modelli 3D — Ricostruzione Blender Fotorealistica v4 del Liceo "A. Casardi" (Via d'Aragona 100, Barletta)

Aggiornato il 2026-11-27 (v4 fotorealistico: materiali procedurali PBR, cielo fisico Nishita, sole reale, foschia atmosferica, strada e isolati urbani completi, esterni e interni riallineati alle foto Street View). **Zero foto o texture fotografiche incollate**: l'intero complesso esterno, il contesto urbano tutto intorno e tutti gli ambienti interni sono modellati geometricamente su **Blender 4.3.2** con **58 mesh PBR procedurali** (incluso vetro trasparente reale `alphaMode="BLEND"`), a partire dall'ispezione ravvicinata 1:1 delle **646 immagini georeferenziate** raccolte lungo le 4 vie, da satellite e da Apple Look Around.

## 1. Modello primario v4 (Materiali procedurali + Luce fisica + Esterni da Street View + Interni camminabili)

| File | Formato e metrica | Contenuto architettonico e interno verificato |
|---|---|---|
| `01_SEDE_CENTRALE/SKETCH_3D/casardi_sede_centrale.glb` | **glTF 2.0 binario (29,95 MB)**, **58 mesh PBR procedurali**, **282.042 vertici Blender (1.072.756 vertici glTF), 477.602 triangoli**, estensione urbana **156 × 138 m** + suolo di contesto 1,2 km, scala **1 unità = 1,00 m**, vetro trasparente `BLEND`, **zero foto incollate** | **Esterni da rilievo 1:1**: volume centrale a **pianta a croce continua** innestato sull'**Esedra Semicircolare** con copertura unificata e lucernario centrale; 2 pilastri semicilindrici a 28 corsi in pietra di Trani coronati dalla **pinna/rostro verticale rettangolare**; loggia incassata con cornice modanata, serramento 3×3 oro-champagne, ringhiera e bandiere IT/UE; portale con targhe PON colorate, neon a soffitto, targa marmorea e bussola vetrata aperta; **finestre a doppio profilo** con maniglie, tapparelle avvolgibili a varie quote, grate al piano rialzato (Via Vitrani / Via Libertà) e **vetro realmente trasparente**; lesene doppie su Via Vitrani, faretti su braccio lungo i cornicioni, pluviali con collari, telecamere CCTV; torrino scala + unità HVAC + camini d'aerazione + fotovoltaico; **9 lucernari** sulla galleria Sud, doppia scala antincendio (principale con corrimano giallo + secondaria Ovest), recinzione verde Sud con punte inclinate a 45°; cortile con **2 scalinate simmetriche a muretti rossi**, **2 torri faro**, **serra vetrata NO**, **campo da basket regolamentare FIP** (aree 3s, archi da 3 punti, 2 canestri a collo d'oca con tiranti, tabellone `1,80×1,05 m` con riquadro rosso e protezione inferiore blu, anello arancione `Ø 45 cm` a `3,05 m` e retina a 12 fili) e **campo da pallavolo** con rete a maglie.<br>**Realismo v4**: materiali procedurali con bump reale (intonaco con grana, travertino con bande sedimentarie, zoccolo a bugnato, asfalto con aggregato, lastricato con giunti, corteccia, foglie, metalli, vernici auto con clearcoat); cielo fisico Nishita con emisfero di suolo dedicato; sole a 0,53° di diametro angolare; foschia atmosferica pilotata dalla profondità Z; sagrato a gradoni con parapetti in travertino e camminamenti rialzati laterali; cordoli, caditoie, chiusini, rappezzi d'asfalto, dissuasori e rastrelliere; 5 isolati vicini con finestre, davanzali, cornicioni e balconi + fronte urbano continuo sul lato nord di Via d'Aragona; pini d'Aleppo con ceppaia, tronco rastremato e 115 ciuffi di chioma in tre verdi, palme con 16 fronde pennate; auto con ruote tonde, cerchi, vetri, fari e targhe.<br>**Contesto circostante tutto intorno**: pini domestici ad ombrello, palma alta NE + bacheca blu, palme Yucca SE, recinto tecnico verde su Via Casardi, piste ciclabili rosse, attraversamenti pedonali, linee di mezzeria, stalli con auto parcheggiate, cassonetti, lampioni e isolati urbani adiacenti.<br>**Interni completi camminabili**: **Grande Atrio d'Onore** con colonne, corsie a pavimento, vetrina, portineria e **scalone monumentale a doppia rampa** (`Z=1,16 m → 5,56 m`) + 2 scale secondarie Sud; **Auditorium** ed **Aula Magna** semicircolari nell'Esedra con palco in parquet e poltrone rosse; **anello continuo di corridoi camminabili** su Piano Rialzato e Primo Piano (con boiserie perla, battiscopa scuro, termosifoni, bacheche avvisi, estintori, sopraluce vetrati e targhette classe) + corridoi Corpo Sud e **Palestra interna**; **~28 aule e laboratori** arredati con porte in legno aperte, lavagne, cattedre, banchi e tavoli informatici blu. |
| `01_SEDE_CENTRALE/SKETCH_3D/casardi_sede_centrale.blend` | **File nativo Blender 4.3.2 (21,49 MB)** con collezione ordinata, materiali procedurali, cielo Nishita, sole fisico, luci interne, camera e compositing haze inclusi | Sorgente modificabile direttamente in Blender. |
| `01_SEDE_CENTRALE/SKETCH_3D/casardi_sede_centrale.obj` + `.mtl` | **Wavefront OBJ + MTL (19 MB)** | Esportazione universale per software CAD/3D esterni. |
| `01_SEDE_CENTRALE/SKETCH_3D/build_blender_casardi.py` | Script Python `bpy` + `bmesh` riproducibile | Ricostruisce da zero `.blend`, `.glb`, `.obj`/`.mtl` e configura le 10 viste; `render_view.py` rende una singola vista per processo. |

## 2. Render di controllo ad alta risoluzione (Cycles 1600×1000 — Esterni, Cortile e Interni)

- `render_01_front_via_aragona.png` — Prospetto principale Nord completo su Via Ferdinando I d'Aragona 100 con pini ad ombrello, carreggiata e contesto
- `render_02_pronao_ingresso_100.png` — Primo piano del pronao monumentale: pinne verticali sui pilastri in pietra di Trani, loggia 3×3 con bandiere, targhe PON e portale aperto sull'atrio
- `render_03_birdseye_3q_NE.png` — Vista aerea 3/4 da Nord-Est con pianta a croce continua, palma NE, pista ciclabile rossa e contesto urbano
- `render_04_birdseye_3q_SW.png` — Vista aerea 3/4 da Sud-Ovest con scala antincendio a corrimano giallo, 9 lucernari, parcheggi su Via Libertà, recinto tecnico e rampa su Via Casardi
- `render_05_cortile_canestri_esedra.png` — Cortile interno ravvicinato: canestro da basket regolamentare FIP con retina, esedra semicircolare trasparente, scalinate laterali, torri faro e serra vetrata
- `render_06_zenith_coperture.png` — Vista zenitale completa dell'isolato, delle coperture con giunti/impianti, dei campi sportivi e delle 4 arterie stradali circostanti
- `render_07_interno_corridoio_aule.png` — Vista interna camminabile lungo il corridoio (boiserie, termosifoni, bacheche, estintori, sopraluce vetrati e aula arredata visibile attraverso la porta aperta)
- `render_08_interno_atrio_esedra.png` — Vista interna dal Grande Atrio d'Onore attraverso il portale aperto verso l'Auditorium semicircolare dell'Esedra

## 3. Modelli interni separati di dettaglio

- `interior_lab_hypothesis.glb/.obj` + `interior_lab_preview.png` — Modulo laboratorio informatico da CAS-0062/0063
- `interior_hall_hypothesis.glb/.obj` + `interior_hall_preview.png` — Modulo aula musica/prove orchestrali da CAS-0074

## 4. Database fotografico di rilievo (961 foto totali, 646 da Mappe/Street View/Satellite)

- Totale generale in `00_MASTER_INDEX/images.csv`: **961 immagini** (**656 Sede Centrale** + 305 Non Classificato).
- Rilievo sistematico in `01_SEDE_CENTRALE/RILIEVO_STREETVIEW_SATELLITE/` e `00_MASTER_INDEX/streetview_survey_index.csv`: **646 immagini verificate** lungo le 4 vie + ortofoto satellitari + Apple Look Around + Mapillary.

## 5. Rigenerazione e validazione automatica

```bash
blender --background --python 01_SEDE_CENTRALE/SKETCH_3D/build_blender_casardi.py
python3 99_WORK/verify_meshes.py
```

## 4. Nota sull'export glTF/OBJ (v4.2)

glTF e OBJ non trasportano grafi di nodi procedurali. Se il *Base Color* è pilotato da nodi
(ColorRamp, Brick, Noise...), l'esportatore Blender scrive `baseColorFactor = [1,1,1,1]` e
l'intero modello appare **bianco** nel viewer. Lo script ora:

1. scollega temporaneamente i 124 link procedurali da Base Color / Roughness / Metallic / Normal
   (i valori di default del Principled BSDF contengono già lo stesso colore esatto);
2. esporta `.glb` e `.obj/.mtl`;
3. ricollega i nodi, così `.blend` e render Cycles mantengono la grana procedurale.

Verifica automatica: **0 materiali bianchi su 58** nel GLB di v4.2.
