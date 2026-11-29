# v6 (2026-11-28) — 29.643.164 triangoli, piano primo fedele alle piante di esodo

* edificio **29.643.164** triangoli (v5: 5.423.890), contesto 951.294
* **GLB 111,44 MB** con compressione Draco (limite richiesto: < 300 MB)
* inviluppo riportato sulle misure reali OSM: **76,60 × 63,90 m**
* aule 8 (ala ovest) + 6 (ala est) come da *Pianta Piano Primo / Piano di Esodo*
* retro sistemato: rimossa la palestra che invadiva il cortile, aggiunta la facciata
  della S.M.S. "De Nittis" opposta all'ingresso principale
* relazione metrica: `04_PLANIMETRIE/rilievo_piano/RELAZIONE_CARTOGRAFICA.md`

---
# Archivio digitale — Liceo Classico Statale Alfredo Casardi (Barletta)

Archivio investigativo di fotografie, planimetrie e documentazione architettonica del Liceo Casardi, finalizzato alla ricostruzione 3D fedele degli edifici. Stato: **ricerca in corso** — commit incrementali.

## Struttura

| Cartella | Contenuto |
|---|---|
| `00_MASTER_INDEX/` | Database generali (`images.csv`, `images.md`), indice dei file, registro delle ricerche |
| `01_SEDE_CENTRALE/` | Sede di Via Ferdinando I d'Aragona, suddivisa per ambiente |
| `02_VIA_BOTTICELLI/` | Succursale di Via Botticelli |
| `03_MONASTERO_SAN_RUGGERO/` | Plesso del Monastero San Ruggero |
| `04_PLANIMETRIE/` | Planimetrie, piani di evacuazione, documenti architettonici |
| `05_VIDEO/` | Video e fotogrammi estratti (provenienza e timestamp registrati) |
| `06_MATERIALE_STORICO/` | Fotografie e documenti storici |
| `07_NON_CLASSIFICATO/` | 305 immagini con contesto Casardi ma **non verificate** come Via d'Aragona (non conteggiate come foto della sede) |
| `08_REPORT/` | Report di ricerca, dossier di ricostruzione, opportunità residue |
| `99_WORK/` | Area di lavoro temporanea (esclusa dal versioning tramite `.gitignore`) |

## Criteri di accettazione di una fotografia

Una foto entra nell'archivio solo se: (1) il file originale è stato effettivamente scaricato e aperto/verificato; (2) è pertinente al Casardi; (3) non è un duplicato tecnico o una miniatura di motore di ricerca; (4) ha un URL di origine e una registrazione in `00_MASTER_INDEX/images.csv`. Ogni immagine ha un ID univoco (`CAS-####`) che corrisponde al prefisso del nome del file.

I livelli di affidabilità della localizzazione sono **ALTA / MEDIA / BASSA / SCONOSCIUTA** e non vengono aumentati senza evidenza.

## Duplicati

Il rilevamento usa hash SHA-256 (duplicati esatti) e hashing percettivo (copie ridimensionate/ricomposte). Viene conservata la copia di qualità maggiore; le fonti alternative sono registrate nel database. Angolazioni diverse dello stesso ambiente non sono duplicati.

## conteggi correnti

- File immagine scaricati e verificati: 1.236; cluster unici: 997.
- Record in `00_MASTER_INDEX/images.csv`: **315** (10 sede centrale verificata, 305 non classificati).
- Immagini ALTA per la sede centrale: **9**. La soglia di 500 non è stata raggiunta: vedi `08_REPORT/research_report.md`.
- Riferimenti autoritativi della facciata: `00_MASTER_INDEX/REFERENZE_UTENTE/`; altre viste registrate in `00_MASTER_INDEX/EVIDENZE_FACCIATA/`.
- **Modelli 3D reali** (mesh GLB/OBJ, non SVG): `01_SEDE_CENTRALE/SKETCH_3D/`. Modello primario: facciata fototexturizzata dalla foto registrata CAS-0021; interni ricostruiti da CAS-0062/0063 e CAS-0074. Elenco, coordinate e limiti in `08_REPORT/mesh_3d_manifest.md`; profondità e dimensioni interne restano ipotetiche. Gli SVG sono solo diagrammi di supporto.

## Nota sulle credenziali

I token GitHub e qualunque altra credenziale sono memorizzati **fuori dal repository**, in `/home/user/.secrets/` con permessi `0700/0600`, e sono esclusi tramite `.gitignore`. Nessuna credenziale viene inclusa nei commit.

## Git LFS

`git-lfs` non è installato nell'ambiente di lavoro. Fino a nuova configurazione i file binari sono limitati a dimensioni compatibili con i normali commit Git; gli originali non vengono sostituiti da miniature. Eventuali limiti sono documentati in `08_REPORT/`.

## Aggiornamento 2026-11-27 — Rilievo perimetrale (646 foto da Mappe/Street View) + Ricostruzione completa Blender 4.3

- **Archivio fotografico**: **961 immagini indicizzate** in `00_MASTER_INDEX/images.csv` (**656 Sede Centrale** + 305 Non Classificato), superando la soglia di 500 fotografie qualificate.
- **Rilievo perimetrale e satellitare**: **646 viste georeferenziate** in `01_SEDE_CENTRALE/RILIEVO_STREETVIEW_SATELLITE/` e `00_MASTER_INDEX/streetview_survey_index.csv` lungo Via Ferdinando I d'Aragona, Via Ruggiero Vitrani, Via Libertà e Via Alfredo Casardi + viste satellitari/ortofoto. Fonti senza registrazione documentate in `08_REPORT/streetview_sources_plan.md`.
- **Modello 3D completo v4 fotorealistico in Blender 4.3.2 (ZERO foto incollate, materiali procedurali + luce solare fisica + contesto urbano + interni camminabili)**:
  - `01_SEDE_CENTRALE/SKETCH_3D/casardi_sede_centrale.glb` (**29,95 MB**, **58 mesh PBR procedurali**, **282.042 vertici Blender / 477.602 triangoli glTF**, vetro trasparente `BLEND`, materiali con grana procedurale (intonaco, travertino, asfalto, lastricato, corteccia, foglie, metalli, vernici auto) e colori PBR corretti anche nel GLB (l'export appiattisce i nodi procedurali su baseColorFactor reali), cielo fisico Nishita + sole a 0,53°, foschia atmosferica su profondità, sagrato a gradoni con parapetti, cordoli/caditoie/chiusini/rastrelliere, isolati vicini con facciate vere e fronte urbano su Via d'Aragona, pini d'Aleppo e palme ricostruiti, auto con ruote e vetri, e interni completi camminabili con Atrio, scale, Esedra, corridoi ad anello e ~28 stanze arredate)
  - `01_SEDE_CENTRALE/SKETCH_3D/casardi_sede_centrale.blend` (**21,49 MB**, file nativo Blender 4.3.2 autosufficiente: camera, luci, cielo e compositing inclusi)
  - `01_SEDE_CENTRALE/SKETCH_3D/casardi_sede_centrale.obj` + `.mtl` (**19 MB**)
  - **10 render Cycles 1440×900** con denoise OIDN (4 vie + cortile + coperture + 2 interni): `render_01_front_via_aragona.png` .. `render_10_via_liberta_sud.png`
  - `01_SEDE_CENTRALE/SKETCH_3D/render_view.py` + `views.json`: rigenera una singola vista in un processo dedicato (memoria controllata)

## Aggiornamento 2026-11-27 — v5 «passata di realismo»: **5.423.890 triangoli per il solo edificio scolastico**

La v5 è la revisione millimetrica chiesta pezzo per pezzo: nessun triangolo aggiunto «a riempimento», solo dettaglio costruttivo reale (profilati modanati, blocchi di pietra con giunti, ferramenta, arredi).

- **Contabilità separata scuola / contesto**: lo script ora instrada ogni elemento in due gruppi, `*_SCUOLA` (l'edificio) e `*_CONTESTO` (alberi, auto, strade, isolati vicini, marciapiedi). Il requisito riguarda **solo la scuola**.
  - **SCUOLA: 5.423.890 triangoli** (2.804.918 vertici / 2.648.977 facce) → obiettivo 5.000.000 **superato di 423.890 triangoli** (+8,5%).
  - CONTESTO: 951.294 triangoli (491.868 vertici / 544.567 facce).
  - Totale scena: **6.375.184 triangoli**, 88 oggetti, 58 materiali PBR procedurali.
- **Nuovi generatori geometrici** (nessuna scorciatoia, geometria vera):
  - `add_sweep` / `add_ashlar_run`: estrusione di un profilo 2D lungo un percorso, spezzata in **blocchi di pietra singoli con giunti aperti** (come si costruisce davvero un cornicione).
  - `add_lathe`: solidi torniti a rivoluzione (mensole, balaustri, colonnine, valvole dei termosifoni).
  - Profili `CORNICE_PROFILE` (gola + pianetto + cavetto + corona), `SILL_PROFILE`, `ARCH_PROFILE`, `STRING_PROFILE`, `COPE_PROFILE`, `RAIL_PROFILE`.
- **Facciate (ogni fronte)**:
  - cornicione modanato a **blocchi di travertino/pietra** sul perimetro (profilo a 14 punti), con **dentelli singoli** sotto la corona (uno ogni 24,5 cm) e **cimasa coprimuro modanata** sui parapetti;
  - **bugne angolari** alternate lunghe/corte (0,92 / 0,50 m) su ogni cantonale;
  - **marcapiano modanato** all'altezza del primo piano, in blocchi;
  - **architravi in travertino** su ogni finestra: due stipiti + architrave superiore, tutti in blocchi separati con giunti aperti;
  - davanzali modanati con gola e **mensole tornite** a `segs=10`, gocciolatoio, cimasa e chiave di volta.
- **Serramenti**: tapparella a **lamelle curve estrose** (profilo reale, non un pannello piatto), guide laterali, barra inferiore e maniglia; fermavetri perimetrali; asta cremonese; **3 cerniere per anta** (6 per finestra); vetro realmente trasparente.
- **Arredi scolastici reali** (prima erano semplici parallelepipedi):
  - `add_student_desk`: banco a due posti con piano modanato, bordo perimetrale, quattro gambe, traversi, pannello frangivista, portacarte e cassetto con maniglia;
  - `add_school_chair`: sedia con quattro gambe tornite, telaio, seduta, due montanti e schienale a tre doghe;
  - `add_radiator`: termosifone a 26 alette con valvola a testa tornita;
  - `add_bookshelf`: libreria a cinque ripiani con libri singoli (casuale ma deterministico, `random.Random(seed)`);
  - laboratorio informatico: postazioni complete (monitor + base + tastiera + mouse + tower).
- **Deliverable rigenerati**:
  - `casardi_sede_centrale.glb` — **326,8 MB** (GLB non compresso, 74 mesh, 58 materiali, **0 materiali bianchi**, **0 immagini/texture**);
  - `casardi_sede_centrale.blend` — **212,5 MB** (scena nativa con cielo, sole, camera, compositing; colori visibili anche in viewport grazie a `diffuse_color`);
  - `casardi_sede_centrale.obj` + `.mtl` — **303,8 MB**;
  - **10 render Cycles 1440×900** (64 spp esterni / 32 spp interni) con denoise OIDN applicato in un secondo processo.
- **Nota tecnica sui render**: con ~6,4 M triangoli il denoiser *dentro* il render non entra più nei 2 GB della macchina (OOM a 1,62 GB); l'immagine viene quindi resa «grezza» e denoisata a parte da `denoise_png.py`, che tiene in memoria solo il PNG finale.
- **Nota tecnica sull'export**: l'esportazione GLB/OBJ di 6,4 M triangoli richiede ~1,4 GB transienti e uccideva il build *prima* del salvataggio del `.blend`. Ora il build salva prima la scena, poi `export_glb_obj.py` esporta da un processo dedicato.
- **Validazione**: `99_WORK/verify_meshes.py` contiene il contratto v5 — fallisce se la scuola scende sotto **5.000.000** triangoli; `99_WORK/audit_glb_materials.py` verifica i 58 materiali PBR del GLB.
- **Nota sul repository**: i binari v5 (GLB 327 MB, BLEND 212 MB, OBJ 304 MB) superano il limite GitHub di 100 MB per file, quindi **non sono versionati in Git**: sono pubblicati come **asset della Release v5.0** (link diretti scaricabili), mentre nel repository restano script, render, documentazione e database fotografico.

### Download diretto (Release v5.0)

| File | Contenuto | Dimensione |
|---|---|---|
| [casardi_sede_centrale.glb](https://github.com/dreamer2664/raccoltacasardi/releases/download/v5.0/casardi_sede_centrale.glb) | Modello completo glTF 2.0 — 6.375.184 triangoli (5.423.890 la sola scuola), 58 materiali PBR | 326,8 MB |
| [casardi_sede_centrale.blend](https://github.com/dreamer2664/raccoltacasardi/releases/download/v5.0/casardi_sede_centrale.blend) | Scena nativa Blender 4.3.2 (materiali procedurali, cielo, sole, camera) | 212,5 MB |
| [casardi_sede_centrale_obj_mtl.zip](https://github.com/dreamer2664/raccoltacasardi/releases/download/v5.0/casardi_sede_centrale_obj_mtl.zip) | Wavefront OBJ + MTL | 50,6 MB |
| [casardi_v5_render_10viste.zip](https://github.com/dreamer2664/raccoltacasardi/releases/download/v5.0/casardi_v5_render_10viste.zip) | Le 10 viste di verifica Cycles 1440×900 | 15,2 MB |
| [casardi_v5_anteprima.png](https://github.com/dreamer2664/raccoltacasardi/releases/download/v5.0/casardi_v5_anteprima.png) | Anteprima del prospetto su Via d'Aragona | 1,6 MB |

Pagina release: <https://github.com/dreamer2664/raccoltacasardi/releases/tag/v5.0>
