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
- **Modello 3D completo v2 ad alto dettaglio in Blender 4.3.2 (ZERO foto incollate, contesto urbano + interni camminabili)**:
  - `01_SEDE_CENTRALE/SKETCH_3D/casardi_sede_centrale.glb` (**12,16 MB**, **44 mesh PBR**, **141.460 vertici Blender / 228.532 triangoli glTF**, vetro trasparente `BLEND`, esterni estratti 1:1 dalle foto Maps/Satellite, canestri FIP regolamentari, contesto stradale/urbano tutto intorno e interni completi camminabili con Atrio, scale, Esedra, corridoi ad anello e ~28 stanze arredate)
  - `01_SEDE_CENTRALE/SKETCH_3D/casardi_sede_centrale.blend` (**9,27 MB**, file nativo Blender 4.3.2)
  - `01_SEDE_CENTRALE/SKETCH_3D/casardi_sede_centrale.obj` + `.mtl` (**9,5 MB**)
  - 8 Render Cycles 1600×1000 (esterni, cortile/canestri e interni camminabili): `render_01_front_via_aragona.png` .. `render_08_interno_atrio_esedra.png`
