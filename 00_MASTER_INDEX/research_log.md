# Registro delle ricerche — OPERAZIONE CASARDI

Data inizio: 2026-11-26 (Europa/Rome).

## Verifica repository
- Token GitHub verificato via API (`GET /user`): account `dreamer2664`. Il token non viene mai stampato né versionato.
- Repository `raccoltacasardi` individuato: `https://github.com/dreamer2664/raccoltacasardi`, proprietario `dreamer2664`, branch predefinito `main`. Unico risultato della ricerca per nome.
- Stato iniziale: repository vuoto, nessun commit, nessun file. Clonato in `/home/user/raccoltacasardi`.
- `git-lfs` non disponibile nell'ambiente: da valutare installazione prima di file di grandi dimensioni.

## Ricerche effettuate
_(aggiornato man mano; ogni voce riporta query, fonte, esito e numero di immagini utili)_

| # | Data | Fonte / query | Esito |
|---|---|---|---|
| 1 | 2026-11-26 | GitHub API: `/user/repos`, `/user/orgs`, `/search/repositories?q=raccoltacasardi+in:name` | Repository corretto identificato e clonato |

## Fonti non accessibili / limitazioni
_(da compilare)_

## 2026-11-26 — Acquisizione e verifica (aggiornamento)

| # | Data | Fonte / query | Esito |
|---|---|---|---|
| 2 | 2026-11-26 | `liceocasardi.edu.it/wp-json/wp/v2/media` (19 pagine, offset) | 1.295 media item accessibili; 127 immagini; 271 URL candidati scaricati; 12 ritenute pertinenti |
| 3 | 2026-11-26 | `/wp-json/wp/v2/posts` (420) + `/pages` (36) | 172 URL immagini aggiuntivi |
| 4 | 2026-11-26 | Estrazione immagini da 9 PDF ufficiali (POF/brochure/PTOF) | 61 immagini estratte; 12 pertinenti |
| 5 | 2026-11-26 | BarlettaViva `/cerca/?search=Casardi` (116 articoli) | 640 URL immagini; 332 scaricate |
| 6 | 2026-11-26 | WP API: BarlettaLive (405), News24City (219), AntennaSud (13), BarlettaWeb24 (99) | 2.238 URL immagini; 351 scaricate |
| 7 | 2026-11-26 | BarlettaViva categorie (5.666 articoli, 196 candidati) | 368 URL; 187 scaricate |
| 8 | 2026-11-26 | DuckDuckGo Images, 33 query | Prima query 100 risultati, poi blocco anti-bot; nessun contributo conteggiato |
| 9 | 2026-11-26 | Google/Bing/Brave Images | Bloccati o irrilevanti; esclusi |
| 10 | 2026-11-26 | Archive.org `liceo-casardi-barletta` | 1 foto storica 1936 |
| 11 | 2026-11-26 | Verifica con foto utente (SIFT+RANSAC) | 1.236 immagini confrontate; 62 match >=20, ridotte a 29 ALTA dopo revisione |

## Correzione utente (importante)

L'utente ha segnalato che le immagini della ricerca `liceo_casardi_aule_interne` non raffigurano la scuola corretta e ha fornito due foto della facciata di Via d'Aragona, salvate in `00_MASTER_INDEX/REFERENZE_UTENTE/`. Tutte le immagini con luoghi estranei sono state espulse; le immagini di contesto non verificate sono in `07_NON_CLASSIFICATO/Contesto_Casardi_Verifica_Incorso/` e non sono conteggiate tra le foto della sede centrale.

## Fonti non accessibili / limitazioni

- Planimetria 2021: HTTP 404 e nessuna copia in archive.org CDX.
- Social network: accessibili solo tramite indicizzazione; nessun bypass.
- `git-lfs`: non installato; nessun file LFS.
- Video: nessun download verificato; 0 fotogrammi.
- Soglia 500 fotografie qualificate: **non raggiunta** (9 ALTA, 10 attribuite alla sede centrale allo stato attuale della verifica stretta).

## 2026-11-26 — Seconda fase: schizzi e verifica stretta

- Raccolte 4 viste indipendenti della facciata corretta in `00_MASTER_INDEX/EVIDENZE_FACCIATA/`; registrazione SIFT+RANSAC:
  - foto utente 1 ↔ `n00047.jpg`: 110 inlier;
  - `n00041.jpg` ↔ `n00047.jpg`: 19 inlier;
  - `CAS-0058` (POF) ↔ `n00047.jpg`: 8 inlier;
  - `n00348.jpg`: falso positivo da trama tipografica, scartato.
- Verifica visiva rigorosa: 65 immagini precedentemente in sede centrale (locandine, cantieri di altri edifici, grafiche) spostate in `07_NON_CLASSIFICATO`. Sede centrale: 10 immagini, 9 ALTA.
- Prodotti tre schizzi SVG in `01_SEDE_CENTRALE/SKETCH_3D/` e il controllo di coerenza `08_REPORT/model_consistency_check.md`.
- Probe round 2: 7 query mirate (`facciata liceo casardi`, `via d'aragona`, `ristrutturazione atrio soffitto`, `planimetria piani`, `aula magna`, `laboratori`) su BarlettaViva: 0 articoli nuovi, 10 URL ma solo logo/favicon. Sito ufficiale: `posts?search=atrio` 1 risultato noto, `laboratorio` 2 noti, `media?search=facciata|planimetria` 0. Nessun contributo nuovo.

## 2026-11-26 — Terza fase: mesh 3D reali e indice sincronizzato

- Su richiesta dell'utente (“Veri 3d, non SVG”) sono state generate **mesh GLB/OBJ reali** con geometria. `99_WORK/verify_meshes.py` le riapre e verifica triangoli, OBJ, MTL e texture.
- La profondità della facciata e tutti i moduli interni restano dichiarati **non verificati/ipotetici**; non sono stati inventati collegamenti o ambienti aggiuntivi. Manifesto: `08_REPORT/mesh_3d_manifest.md`.
- `images.md` è stato rigenerato da `images.csv` (315 record) con `99_WORK/rebuild_index_md.py`: il file era rimasto stale dopo lo spostamento dei 65 immagini non verificabili.

## 2026-11-26 — Quarta fase: revisione dei modelli giudicati inadeguati

- L'utente ha giudicato i modelli schematici “orribili”: sono stati **rimossi** e sostituiti da una facciata fototexturizzata (`build_photo_facade.py`, GLB con texture incorporata + OBJ/MTL/PNG) con anteprime dal fronte e da tre quarti.
- Confronto diretto con CAS-0062/0063 ha mostrato che l'ipotesi precedente del laboratorio (banchi in file) era **errata**: il modello è stato ricostruito con tavolo rotondo blu, laptop, sedie e schermo. Anche CAS-0074 è stato ricontrollato: aula per prove orchestrali con finestre alte, lavagna, sedie e leggii, non un tavolo rettangolare.
- Profondità e dimensioni restano ipotetiche; manifesto aggiornato in `08_REPORT/mesh_3d_manifest.md`.

## 2026-11-27 — Task accodata (in attesa di approvazione GLB)

- L'utente ha chiesto di aggiungere alla to-do list una nuova attività: **Google Maps / Street View / siti di mappe su Via d'Aragona, Barletta**, con quanti più screenshot possibili della scuola (vista satellitare + Street View) per migliorare il modello 3D.
- Registrata in `TODO.md` come **in attesa**: non avviata finché l'utente non approva il GLB `01_SEDE_CENTRALE/SKETCH_3D/facade_photo_textured.glb` (commit `f1290b4`).

## 2026-11-27 — Quinta fase: rilievo completo 4 vie + satellite (646 viste) e ricostruzione Blender senza foto incollate

- Installati **Blender 4.3.2** e **Chromium 156**.
- Verificate le piattaforme Street View e Mappe senza registrazione (`08_REPORT/streetview_sources_plan.md`): Google Maps Street View + Satellite, Apple Maps Look Around tramite Lookmap, Mapillary, Esri World Imagery e OpenStreetMap API 0.6.
- Acquisite e catalogate **646 nuove immagini georeferenziate** percorrendo l'anello completo: Via Ferdinando I d'Aragona (~civ. 100 -> Est) -> Via Ruggiero Vitrani -> Via Libertà -> Via Alfredo Casardi -> ritorno a Via Ferdinando I d'Aragona + viste satellitari delle coperture (`01_SEDE_CENTRALE/RILIEVO_STREETVIEW_SATELLITE/`). Totale `images.csv`: **961 record** (**656 Sede Centrale**).
- Rimossi tutti i modelli con foto incollate (`facade_photo_textured.*`) e ricostruito da zero in **Blender 4.3.2** (`build_blender_casardi.py`) l'intero complesso scolastico in scala metrica 1:1 (`casardi_sede_centrale.blend`, `.glb`, `.obj`/`.mtl`, zero texture fotografiche).
- **2026-11-27 (Upgrade v2 ad alto dettaglio + Interni camminabili)**: riesaminate 1:1 ad alta risoluzione le foto del rilievo Maps/Look Around/Satellite e aggiornato il modello Blender (`casardi_sede_centrale.glb` 13,45 MB, 44 mesh PBR, 155.952 vertici Blender / 252.494 triangoli, vetro trasparente `BLEND`) integrando pianta a croce continua con Esedra, pinne verticali sui pilastri in pietra di Trani, loggia 3×3 e targhe PON, finestre a doppio telaio con tapparelle e inferriate, canestri da basket regolamentari FIP con retina e campo da pallavolo, contesto urbano completo lungo le 4 strade e interni camminabili su tutti i livelli (Atrio d'Onore, scalone monumentale + scale secondarie, Auditorium/Aula Magna, corridoi attrezzati, Palestra e ~28 aule/laboratori arredati), validati con `verify_meshes.py` e 8 render Cycles (`render_01..render_08`).
- **2026-11-27 (Upgrade v3: interni senza fluttuanti + esterni da Street View)**: corretti tutti gli elementi fluttuanti (sedie/banchi su basi, poltroncine Auditorium su basi, podio su piedistallo, lavagne a filo parete, radiatori su piedini, estintori su staffa, luci a soffitto reale, scale con massa piena + longheroni, pianerottoli Primo Piano Sud, porte che si aprono nelle aule e non nei corridoi, gradini esterni a tutte le porte laterali, tronchi palme senza vuoti, z-fighting pavimentazioni) e migliorati gli esterni da Street View (tapparelle anche al piano terra, niente grate su Via Vitrani, bandiere più grandi, più pini/palme su Vitrani-Liberta-Angoli, parcheggi+auto su Via d'Aragona e Via Vitrani, segnaletica stradale, panchine in cortile, armadietti nei corridoi, aule Corpo Sud arredate, antenna sul tetto). Modello rigenerato: 155.952 vertici Blender / 252.494 triangoli, 8 render riverificati.
- **2026-11-27 (Upgrade v4 fotorealistico, interni ed esterni)**: riscritto il motore visivo del modello. Materiali: 58 materiali PBR procedurali con bump e variazione (intonaco, travertino a bande, zoccolo bugnato, asfalto con aggregato, lastricato a giunti, legno, corteccia, foglie, metalli, vernici auto) e zero texture fotografiche. Luce: cielo fisico Nishita con emisfero di suolo dedicato, sole a 0,53°, rimbalzo cielo, AgX Medium High Contrast, denoise OIDN e foschia atmosferica su profondità Z nel compositing. Geometria: sagrato a gradoni larghi con parapetti e camminamenti rialzati (ALA_01/ALA_02), cordoli, caditoie, chiusini, rappezzi, dissuasori, rastrelliere, 5 isolati vicini con facciate vere, nuovo fronte urbano su Via d'Aragona, pini d'Aleppo e palme ricostruiti, auto con ruote/vetri/fari. Output: 282.042 vertici Blender / 477.602 triangoli, 10 render 1440x900, `render_view.py` + `views.json` per il rendering per-vista, validato con `verify_meshes.py` (exit 0).
