# Stato del lavoro — v8 (isolato + passata di realismo)

## Cosa è cambiato (v8)

1. **Isolato: resta solo la scuola.** Nuova variabile `ISOLATED` (default **1**): la
   sezione 8 del builder («DETAILED URBAN SURROUNDINGS»: isolati vicini, strade, auto in
   sosta, cassonetti, parcheggi) **non viene più costruita**. Al suo posto un basamento di
   marciapiede continuo (±52 × ±46 m, lastre con giunti) e una fascia esterna che porta il
   terreno fino a ±240 m, così l'orizzonte non finisce di netto. Marciapiedi, alberi, aiuole,
   panchine, paletti e lampioni della scuola restano. Con `ISOLATED=0` si ricostruisce la
   versione con il contesto urbano.
2. **Via Libertà rifatta com'è davvero** (vedi il verdetto sotto):
   * corpo palestra **intonacato bianco**, finestre **senza persiane e senza avvolgibili**
     (passata di pulizia che rimuove 18.212 facce di legno dal prospetto sud);
   * via la fascia bianca fuori scala con i 9 lucernari: al suo posto la **gabbia
     antisfondamento verde** su montanti e maglia davanti alle vetrate del piano terra;
   * **un solo cancello** carrabile, quello verde a tre ante a ovest (il secondo, nero a est,
     non esiste);
   * testata est su Via Libertà **intonacata rosa** (civ. 22); pluviali in **zinco chiaro**
     e non più in cotto; infissi in **alluminio chiaro** e non più "oro".
3. **Passata di realismo.**
   * **Ombreggiatura morbida automatica** (spigoli vivi oltre 38°): cilindri, cornici,
     pluviali e chiome non sono più sfaccettati — era il difetto che più di tutti faceva
     leggere il modello come "CG".
   * **Chiome dei pini** rifatte: 320 ciuffi ellissoidali orientati a caso in tre strati
     (manto, fascia, ventre scuro) invece di 115 sfere; rami più corti, nascosti dentro la
     chioma.
   * **Intonaci con patina** (nuovo pattern `stucco_dirt`: chiazze larghe in scala metrica +
     grana fine) su tutte le superfici di facciata; **vetri più scuri**; pietra di Trani,
     bugnato e pavimentazioni invariati.
   * **Tonemapping AgX "Punchy"** con esposizione +0,55 al posto di Standard: le facciate
     non "sfondano" più nel bianco e i materiali si leggono.
   * Corretto lo **z-fighting** del piazzale (basamento complanare a z = 0 → ora a −0,03 m),
     che rendeva nero il lastricato.
4. **Viale alberato perimetrale**: 41 pini in aiuole con cordolo sul marciapiede dell'isolato
   (±57,5 / ±51,5 m), chiome a 320 ciuffi con clamp sul bordo (nessuna "foglia volante"),
   più 5 masse di nucleo per albero che chiudono i vuoti: è ciò che riempie l'isolato e
   chiude l'orizzonte ora che il contesto non c'è più.
5. **Triangoli**: 4.743.638 (scuola) + 1.961.132 (verde, recinzioni, alberi) = **6.704.770**,
   in linea col budget 5–7,5 M. La versione `LOD=heavy` resta ricostruibile.

## Verdetto sull'obiezione di Via Libertà

**Le due aperture affiancate per piano sulla testata est esistono e sono corrette.**
`build_facade_strip((+39.4, +34.2), (+28.4, +34.2), n_bays=2)` corrisponde a Via Libertà 22
(`ALA_11_liberta_est`, h 14,66 m): due finestre alte per piano con cornici, esattamente come
nel modello. Confermano anche `SV_0286_S3_058_A_front` e `ALA_10_angolo_SE`, dove il
prospetto SE mostra lesene e coppie di aperture. **Su questo punto l'obiezione non è
fondata.**

Quello che invece era sbagliato — e ora è corretto — è il **piano terra**: il modello
apriva portoni e aperture (`door_bay`) su una facciata che nella realtà è **schermata da
una recinzione verde a pannelli su zoccolo in pietra a spacco**, senza ingressi carrabili
né portoni; le finestre reali sono **incassate, senza persiane**, con cornici lapidee
piatte, e il marciapiede corre con **parcheggio in linea** e alberi maturi in aiuole.


## Cosa era cambiato (v7 light)

1. **Bug del cortile risolto.** In `furnish_classroom` la chiamata ad
   `add_coffer_ceiling` passava gli argomenti come (x0, y0, x1, y1) mentre la firma è
   (x0, x1, y0, y1): ogni aula generava un cassettonato di ~58 × 56 m. Risultato:
   **1.080.593 micro-pezzi** distribuiti su tutto il cortile a z ≈ 9,72–9,84 m —
   la "rete bianca" che chiudeva l'atrio interno. Ora il cassettonato sta solo dentro
   le aule e **il cortile è a cielo aperto**.
   Il difetto costava anche **15,85 M di triangoli inutili** (29,64 M → 13,79 M).
2. **Nuovo LOD `light`** (`LOD=light`, default nei render v7): 5.450.956 triangoli,
   cioè **-82 %** rispetto ai 30,59 M, con il dettaglio visibile intatto e redistribuito:
   * smussatura spigoli a **1 segmento** (era il moltiplicatore ×8-12 dei triangoli);
   * persiane con passo doga ×1,45 (giunti ancora leggibili), pavimenti con piastrella
     0,61 m + cordolo invece di un box per piastrella da 0,35 m;
   * lacunari e rosoni **identici** all'heavy (passo 0,80 m, 12 segmenti), pronao,
     bugnato, cornici, serramenti, arredi invariati;
   * potatura opzionale dei pezzi < 5,5 cm (`PRUNE=0.055`) per scendere ancora.
3. **Nuova campagna render v7**: 16 viste 1280×800, 32–64 spp, denoise OIDN, in
   `01_SEDE_CENTRALE/RENDER_2026_V7/`. Stessi parametri di luce della v6.2.
   Tempi: build 65 s (heavy 1 m 47), BVH ~15 s, 109–467 s per vista, campagna ~55 min
   (heavy: 2 h 20). Il cortile nelle viste 05 e 06 è finalmente libero.
4. **Le due versioni convivono**: `LOD=heavy` ricostruisce il modello pesante corretto
   (**13.789.518** triangoli, non più 29,6 M perché il bug gonfiava il conteggio) e
   `LOD=light` quello da 5,45 M. La release **v6.2** resta pubblicata con il GLB da
   30,6 M come archivio storico.

## Pubblicato (v7.0)

* commit `1e79451` su `main`;
* release <https://github.com/dreamer2664/raccoltacasardi/releases/tag/v7.0> con
  `casardi_sede_centrale_v7_light.glb` (21.305.440 byte, 5.450.956 tri),
  `casardi_sede_centrale_v63_heavy.glb` (46.753.088 byte, 14.742.340 tri) e
  `RENDER_CASARDI_V7_LIGHT.zip` (19.237.514 byte) — tutti verificati con HTTP 206.

## Pubblicato (v8.0)

* release <https://github.com/dreamer2664/raccoltacasardi/releases/tag/v8.0> (id 461859683) con
  `casardi_sede_centrale_v8_light.glb` (18.138.116 byte, **6.704.770 triangoli**, 69 mesh,
  Draco) e `RENDER_CASARDI_V8.zip` (32.192.815 byte, 16 render + tavola + README);
* render consultabili anche in `01_SEDE_CENTRALE/RENDER_2026_V8/`
  (`render_sheet_v8.jpg` per la tavola di contatto);
* le release v6.2 (heavy storico, con il bug documentato), v6.3 e v7.0 restano intatte.

## Numeri

| Versione | Triangoli SCUOLA | Verde/arredo | Totale | GLB Draco | File |
|---|---|---|---|---|---|
| v6.2 heavy (archivio, con bug) | — | — | 30.594.458 | 111.431.832 B | — |
| v6.3 heavy corretto | 13.789.518 | 951.822 | 14.742.340 | 46.753.088 B | — |
| v7 light | 4.793.086 | 657.870 | 5.450.956 | 21.305.440 B | 82 mesh |
| **v8 light (attuale)** | **4.743.638** | **1.961.132** | **6.704.770** | **18.138.116 B** | **69 mesh** |

I triangoli sono cresciuti di 1,25 M solo per il **viale alberato perimetrale** (41 pini con
chioma a 320 ciuffi): l'edificio in sé è invece *calato* di 49 k con la pulizia del legno su
Via Libertà. Il GLB è più leggero di 3,2 MB perché il contesto urbano non c'è più.

## Sintesi

| Voce | Valore |
|---|---|
| Triangoli SCUOLA | **29.643.164** (obiettivo ≥ 25 M ✓) |
| Triangoli CONTESTO | 951.294 |
| Totale | **30.594.458** |
| Inviluppo reale (OSM) | **76,60 × 63,90 m** (scala 0,9808 X / 0,9766 Y) |
| `.blend` | 1.008,95 MB (fuori dal workspace, si rigenera in ~4 min) |
| GLB Draco | 111,44 MB (< 300 MB ✓) |
| Render finali | **16 viste 1280×800**, 32–64 spp, denoise OIDN |

## Fatto in questa tornata (v6.2)

1. **Luci del piano primo**: 24 `IntLight` (corridoi z = 8,6 m, aule z = 8,4 m, Aula Magna
   z = 11,6 m) + 4 luci nelle aule delle maniche nord. Senza queste, i render del livello 1
   erano neri. Potenza calibrata a **0,95 × pwr** (a 1,70 le pareti si bruciavano).
2. **Luce solare rifatta**: elevazione **46° → 34°**, azimut −62° (luce da NE che rade il
   prospetto su Via d'Aragona), sole 4,60 W/m² e colore (1,0 · 0,93 · 0,845); cielo Nishita
   con dust 0,45; `Sky_Fill` 0,34 → 0,50 per schiarire i prospetti in ombra (retro De Nittis).
3. **Pini arretrati**: le chiome dei pini di strada penetravano nei prospetti (visibile
   nell'aula del piano primo, dove gli alberi entravano dal soffitto). Chiome ridotte
   ~15 % e piante arretrate di ~1,5 m; nessuna intersezione residua.
4. **Suite di 16 viste** (`views.json` + `render_batch.py`): 10 viste storiche + 6 nuove —
   aula e corridoio del **piano primo**, **Aula Magna** nell'esedra, **retro lato De Nittis**,
   dettaglio persiane a 85 mm, vista ovest su Via Casardi.
5. **Correzioni di inquadratura** dopo le anteprime: vista 05 era sopra il controsoffitto
   (z = 10,5) → riportata nel cortile a 2,30 m; viste 12/13/14 erano sopra il solaio del
   piano primo (z ≈ 10,3 mentre il calpestio è a **5,56 m**) → riportate a 7,21 m, altezza
   occhio reale; vista 15 portata a 19 m dalla facciata per inquadrare due piani.
6. **`render_batch.py`**: più viste per processo (un solo BVH, ~60 s risparmiati a vista),
   `BOUNCES=6`, adattivo 0,015, denoise disattivato in-render (OOM) e fatto in
   `denoise_png.py`.
7. **Render finali**: 1280×800, 32–64 spp; tempi reali 190–680 s per vista
   (~4–11 min), suite completa ~2 h 20 su CPU. Tavola di contatto in
   `01_SEDE_CENTRALE/RENDER_2026/render_sheet.jpg`.

## Pubblicato (v6.2)

* commit `c73d5e5` su `main`;
* release <https://github.com/dreamer2664/raccoltacasardi/releases/tag/v6.2> con
  `casardi_sede_centrale_v6.glb` (111.431.832 byte, 30.594.986 triangoli, Draco) e
  `RENDER_CASARDI_SEDE_CENTRALE_v6.2.zip` (19.700.583 byte) — entrambi verificati con
  richiesta HTTP 206 a range.

## Da fare (prossimo giro, se serve)

- Materiali: le pietre e gli intonaci sono ancora procedurali a bassa frequenza; per un
  fotorealismo pieno servono texture PBR (travertino di Trani, intonaco tinteggiato).
- Alberi: asset modellati (ora sono pini stilizzati) e persone/auto con varianti.
- Rifinire le 4 scale esterne di sicurezza A-B-C-D nella posizione indicata dalla pianta.
- Eventuale export GLB aggiornato dopo le modifiche di luce/alberi (la geometria
  dell'edificio è invariata, cambia solo la posizione dei pini).

## Note operative

- `ISOLATED=0` ricostruisce la versione **con il contesto urbano** (isolati vicini, strade,
  auto, cassonetti): la geometria della scuola è la stessa, cambia solo ciò che la circonda.
- Il workspace deve restare **sotto ~128 MB**: `.blend` (1.009 MB) e `.glb` (111 MB) non
  stanno qui, si rigenerano con
  `SKIP_RENDERS=1 SKIP_EXPORT=1 /opt/bl/blender-4.3.2-linux-x64/blender --background --python build_blender_casardi.py`
  (~4 min, 29.643.164 triangoli).
- Per pushare: `git clone https://github.com/dreamer2664/raccoltacasardi.git`, copiare `.git`,
  `GIT_ASKPASS=/home/user/.secrets/git-askpass.sh git push origin HEAD:main`.
- Serve swap ≥ 10 GB e `memory.max` ≥ 8 G prima di aprire il `.blend` con Cycles.
