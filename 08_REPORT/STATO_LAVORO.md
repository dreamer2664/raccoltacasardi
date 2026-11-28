# Stato del lavoro — 28/11/2026 (v6)

## Fatto in questa tornata

1. **Recupero dopo il rollback**: il workspace era tornato a uno snapshot vecchio (persi
   ~10 M di triangoli di lavoro v6). Recuperati dallo script v5 su GitHub e reimplementati:
   persiane con listelli, bugnato, capitelli corinzi, lanterne a muro, camini, pluviali,
   cassettoni, plafoniere, porte a pannelli, boiserie, pavimenti a piastrelle.
2. **Prestazioni**: il collo di bottiglia era `bmesh` (O(n²)): 6.000 box in 48 s. Ora si
   accumulano a blocchi → **2,3 s** (21×). Build completa: da >3 h a **~4 min**.
3. **Piante del Piano Primo** (Google Drive) analizzate e applicate:
   * aule **8** nell'ala ovest (Aule 12-19) + **6** nell'ala est (Aule 5-10), come da pianta;
   * 2 blocchi **W.C.** per piano con sanitari reali;
   * **retro sistemato**: rimossa la palestra inventata che invadeva il cortile, aggiunta
     la facciata nord della **S.M.S. "De Nittis"** sul cortile (zoccolo, 10 finestre con
     persiane, cornicione, ingresso con bussola vetrata);
   * inviluppo riportato sulle misure reali: **76,60 × 63,90 m** (prima 78,10 × 65,43).
4. **Conteggi**: SCUOLA **29.643.164** triangoli (obiettivo ≥ 25 M, consigliato 27,5-30 M),
   CONTESTO 951.294. Dettaglio concentrato sul **piano primo**.
5. **GLB Draco 111,44 MB** (< 300 MB), verificato con `99_WORK/verify_meshes.py`.
6. **Pubblicato**: commit `4b4930f` su `main` + release
   <https://github.com/dreamer2664/raccoltacasardi/releases/tag/v6.0>
   con l'asset `casardi_sede_centrale_v6.glb` (111.439.504 byte).

## Da fare (prossimo giro)

- **Render fotorealistici** (tutte le facciate, viste dall'alto, interni) → ZIP.
  Nota tecnica: con 29,6 M di triangoli Cycles arriva a **5 GB di picco** e in questo
  sandbox (2 GB RAM + 6 GB swap) il processo viene ucciso durante la sincronizzazione
  della scena. Prima di renderizzare serve: swap portato a **10-12 GB**, `memory.max`
  a 8 G, e una vista per processo; eventualmente risoluzione 1280×800 e 24-32 spp.
- Controllo visivo dei nuovi elementi (cassettoni, W.C., facciata De Nittis) e ritocco
  delle densità se qualche ambiente risulta troppo fitto.
- Rifinire le 4 scale esterne di sicurezza A-B-C-D nella posizione indicata dalla pianta.

## Nota importante sul workspace

Il workspace deve restare **sotto ~128 MB**: oltre quella soglia gli snapshot non vengono
salvati (è la causa del rollback). Per questo:

* `.blend` (1.009 MB) e `.glb` (111 MB) **non** stanno nel workspace: il modello è sulla
  release GitHub; si rigenera con
  `SKIP_RENDERS=1 ./blender --background --python build_blender_casardi.py` (~4 min);
* la cartella `.git` (190 MB) viene rimossa a fine sessione: per pushare basta
  `git clone https://github.com/dreamer2664/raccoltacasardi.git`, copiare `.git` nel
  workspace e usare `GIT_ASKPASS=/home/user/.secrets/git-askpass.sh`.
