# v6 — Specifica del dettaglio (da reimplementare)

Stato al 28/11/2026: **il workspace è stato riportato da uno snapshot vecchio** e tutte le
modifiche v6 (script + build 15.332.584 tris) sono andate perse. Il file di build in workspace
è di nuovo la versione **v5** (2.938 righe, 5.423.890 tris). Questo documento è la specifica
completa di ciò che era già stato fatto e va reimplementato, nell'ordine indicato.

Causa del rollback: il workspace aveva superato il limite di snapshot (~128 MB, c'erano
212 MB di `.blend` + 88 MB di render + 84 MB di archivio) → gli snapshot non sono stati più
salvati. Mitigazione già applicata: workspace ridotto a **50 MB**, archivio ricerca delegato a
GitHub. **Regola: mai superare ~100 MB nel workspace; i binari pesanti vivono solo sulla release.**

## 0. Regole operative (valide sempre)
- Ogni blocco nuovo va inserito **prima** di `school_v, school_f = _emit(BMS, "_SCUOLA")`.
- Se il blocco va dopo lo switch `CTX = True`, va protetto con
  `_CTX_SAVED = CTX; CTX = False` … `CTX = _CTX_SAVED`.
- Ogni nuovo materiale va aggiunto in `MATS` **prima** dell'uso (altrimenti `KeyError`).
- Il bevel automatico salta i nomi in `_BEVEL_SKIP` (piastrelle/pavimenti: costo inutile).

## 1. Lotto esterni-1 (fatto e perso — da rifare)
- `SLAT_PROFILE`, `BUGNA_PROFILE` (profili per `add_sweep`).
- `add_shutter_leaf(...)`: anta a persiana con telaio (2 montanti + 3 traversi) e listelli in
  profilo, passo **0,0525 m**, più catenaccio, maniglia e staffe.
- `add_bugnato_cladding(p0, p1, ...)`: bugnato a cuscino sui piedritti/zoccolo.
- `add_corinthian_capital(cx, cy, z, w, ...)`: capitello corinzio (2 corone di foglie, volute,
  abaco) applicato ai capitelli dei pier del portale.
- `build_detailed_window(..., persiana=1)` + ramo dedicato: 6 finestre su 10 con persiane
  aperte, 2 chiuse → portare a **10/10**.
- Modiglioni sotto la cornice + cassettoni dell'intradosso.

## 2. Lotto "core" (fatto e perso — da rifare)
- Louver delle persiane a passo **0,040–0,0525** (più fitto = più tris, più realistico).
- Architravi in blocchi da 0,215 m + modanatura di sguancio su tutto lo spessore del muro
  (`add_ashlar_run("stucco_trim", ...)`).
- Vetri con traversi e aste reali (`frame_gold`), non un pannello unico.
- Catenacci, maniglie e staffe sulle persiane.

## 3. Lotto esterni-2 (fatto e perso — da rifare)
Helper nuovi:
- `add_wall_lantern(x, y, z, ...)` — lanterna a muro: braccio a volute, corpo a tronco di
  piramide, vetri, coperchio, gocciolatoio.
- `add_chimney_stack(x, y, z, ...)` — camino: fusto in mattoni, cornice, 2–4 comignoli in cotto
  (`terracotta_pot`) con parafulmine.
- `add_roof_drain(x, y, z, ...)` — pluviale: tubo, bicchiere, collarini, staffe, scarico a terra.
- `_pave(x0, x1, y0, y1, z, ...)` — pavimentazione a lastre con fughe.

Contenuti del blocco (14 camini, 14 torrini di sfiato, 12 scarichi di copertura, conci bugnati
sui pier, soffitto cassettonato dell'ingresso, lastre di pavimentazione, nasi a gola sui 25
gradini, grigliati metallici sulle due scale antincendio) + lanterne a muro lungo tutte le
facciate, pluviali con rastrelliera, griglie con punte e rosoni.

## 4. Interni (fatto e perso — da rifare)
Helper:
- `add_coffer_ceiling(x0, x1, y0, y1, z, pitch, ...)` — soffitto cassettonato con travi, lacunari
  e rosoni.
- `add_pendant_lamp(x, y, z)` — plafoniera a sospensione: rosone, catena, corpo in vetro,
  paralume smaltato.
- `add_panelled_door(x, y, z, rot, open_angle, glass)` — porta a pannelli con telaio, 4 specchi,
  maniglia, cerniere; vetro per le aule.
- `add_boiserie(x0, x1, y0, y1, z, face, pitch)` — zoccolatura a pannelli con cornice.
- `add_wall_bars(x, y, z, rot, ...)` — spalliera svedese per la palestra.
- `add_tiled_floor(x0, x1, y0, y1, z, tile, ...)` — pavimento in graniglia posato piastrella
  per piastrella con fuga da 3 mm e cordolo perimetrale.

Applicazioni:
- Griglie banchi/cattedre più fitte (N/S ed E/W) in `furnish_classroom`.
- Corridoi: cassettoni su tutte le maniche (nord 2 bracci, est/ovest, sud), boiserie sul muro
  delle aule, plafoniere a sospensione ogni ~4 m, pavimento a lastre.
- Aule: pavimento in graniglia, boiserie sui due lati lunghi, porta a pannelli sul lato
  corridoio, tende/velette alle finestre, cattedra con sedia, globo su piedistallo, armadio AV
  con ante, cestino, appendiabiti.
- Laboratori: banconi perimetrali con lavello, rubinetto, presa gas, portarotolo, bottiglie.
- Auditorium/Aula Magna: poltrone complete (basamento, seduta, schienale curvo, braccioli,
  meccanismo, targhetta).

## 5. Obiettivo numerico
- Partenza v5: **5.423.890** tris.
- Ultimo build v6 valido prima del rollback: **15.332.584** tris (1.526.024 v / 1.137.348 f),
  contesto 948.894.
- Mancano **~4,7 M** tris → 65–70% esterni, 30–35% interni.
- Modello finale **< 300 MB**: GLB con Draco (quantizzazione posizioni 14 bit, normali 10,
  texcoord 12) — stesso numero di triangoli, peso ~8–10× inferiore.
- Build di conteggio: `SKIP_RENDERS=1 SKIP_EXPORT=1 /opt/bl/blender-4.3.2-linux-x64/blender --background --python build_blender_casardi.py` (~30 min con 250k facce).
- Bevel: ~60 s totali, non è il collo di bottiglia (lo è la creazione bmesh: ~7 ms per box).

## 6. Consegna
ZIP di render fotorealistici: 4 facciate + 2–3 viste aeree/zenitale + cortile + 3–4 interni,
denoise OIDN in processo separato (`denoise_png.py`), poi release GitHub con `.glb`/`.obj`/`.blend`.
