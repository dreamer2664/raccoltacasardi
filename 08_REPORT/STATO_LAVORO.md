# Stato del lavoro — v6.2 (renders completati)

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

- Il workspace deve restare **sotto ~128 MB**: `.blend` (1.009 MB) e `.glb` (111 MB) non
  stanno qui, si rigenerano con
  `SKIP_RENDERS=1 SKIP_EXPORT=1 /opt/bl/blender-4.3.2-linux-x64/blender --background --python build_blender_casardi.py`
  (~4 min, 29.643.164 triangoli).
- Per pushare: `git clone https://github.com/dreamer2664/raccoltacasardi.git`, copiare `.git`,
  `GIT_ASKPASS=/home/user/.secrets/git-askpass.sh git push origin HEAD:main`.
- Serve swap ≥ 10 GB e `memory.max` ≥ 8 G prima di aprire il `.blend` con Cycles.
