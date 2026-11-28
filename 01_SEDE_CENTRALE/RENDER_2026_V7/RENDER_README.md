# Render v7 — modello "light" (5,45 M triangoli), Sede Centrale Casardi

Suite di **16 viste 1280×800** rifatta sul modello **LOD light**: stesso edificio, stesso
dettaglio visibile, **5.450.956 triangoli** invece di 30.594.458.

## Perché il light si vede meglio del vecchio heavy

| | v6.2 heavy (30,6 M) | v7 light (5,45 M) |
|---|---|---|
| Cassettonati delle aule | generati con **x/y invertiti**: 1.080.593 micro-pezzi sparsi su **tutto il cortile** → la "rete bianca" a z≈9,9 m che chiudeva l'atrio | argomenti corretti: il cassettonato sta **solo** dentro le aule, il cortile è a **cielo aperto** |
| Smussatura spigoli | bevel 2 segmenti su ogni oggetto (×8-12 triangoli) | bevel **1 segmento**, 13 mm: spigolo ancora leggibile, costo 1/2 |
| Persiane | 1 doga per listello su ~200 ante | passo doga ×1,45 in LOD: giunti ancora visibili, ~1/3 dei pezzi |
| Pavimenti | 1 box per piastrella (0,35 m) + cordolo | piastrella 0,61 m + cordolo: giunti leggibili, metà pezzi |
| Micro-particolari | tutti | restano: la potatura sotto 5,5 cm è disattivabile (`PRUNE=`) |
| Lacunari e rosoni | passo 0,80 / 12 segmenti | **identici** (passo 0,80 / 12 segmenti) |
| Pronao, bugnato, cornici, persiane, arredi | — | **invariati** |

In pratica: via ~15,9 M di triangoli che non si vedevano (o che erano un errore) e altri
~9 M recuperati dalla smussatura; **nessun** elemento visibile è stato tolto.

## Parametri di ripresa

Identici alla campagna v6.2: Cycles CPU, 1280×800, 32–64 spp adattivi (soglia 0,015),
max 6 rimbalzi, denoise OpenImageDenoise in post, sole 34° di elevazione / azimut −62°,
cielo Nishita (dust 0,45), 39 luci interne calde a 2.700 K su atrio, corridoi, aule e
Aula Magna di entrambi i piani.

Le posizioni camera sono in `views.json` (le stesse 16 viste della v6.2):

| # | Vista | Ottica | spp |
|---|---|---|---|
| 01 | Prospetto principale su Via d'Aragona | 34 mm | 40 |
| 02 | Pronao, ingresso n. 100 | 34 mm | 48 |
| 03 | Aerea 3/4 da NE | 31 mm | 32 |
| 04 | Aerea 3/4 da SW | 31 mm | 32 |
| 05 | Cortile interno, esedra, campi da gioco (**ora a cielo aperto**) | 24 mm | 44 |
| 06 | Zenitale delle coperture (**cortile libero**) | 33 mm | 32 |
| 07 | Corridoio aule piano terra | 19 mm | 48 |
| 08 | Atrio d'onore ed esedra | 19 mm | 48 |
| 09 | Prospetto est su Via Vitrani | 30 mm | 40 |
| 10 | Prospetto sud su Via della Libertà | 30 mm | 40 |
| 11 | Prospetto ovest su Via Casardi | 32 mm | 48 |
| 12 | Aula del piano primo | 18 mm | 56 |
| 13 | Corridoio del piano primo | 20 mm | 56 |
| 14 | Aula Magna nell'esedra | 20 mm | 64 |
| 15 | Retro lato De Nittis | 30 mm | 48 |
| 16 | Dettaglio persiane (85 mm) | 85 mm | 64 |

`render_sheet_v7_light.jpg` = tavola di contatto 4×4.

## Come rigenerare

```bash
# modello light (5,45 M)
LOD=light SKIP_RENDERS=1 SKIP_EXPORT=1 blender --background --python build_blender_casardi.py
# modello heavy corretto (13,79 M)
LOD=heavy SKIP_RENDERS=1 SKIP_EXPORT=1 blender --background --python build_blender_casardi.py
# render (tutte le viste) + denoise
RES=1280x800 ALL=1 blender --background casardi_sede_centrale.blend --python render_batch.py -- ALL
blender --background --python denoise_png.py -- render_01_front_via_aragona.png
```

Tempi misurati sul light: build 65 s, BVH ~15 s, render 109–467 s per vista,
campagna completa 16 viste ≈ 55 min (heavy: 2 h 20).
