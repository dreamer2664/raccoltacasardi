> **ATTENZIONE — campagna superata.** Queste 16 viste sono state prodotte sul modello
> v6.2 (30,6 M triangoli) che conteneva un errore di coordinate nei cassettonati: una
> griglia di 1.080.593 micro-pezzi copriva tutto il cortile a z≈9,9 m (leggibile come
> "rete bianca"), chiudendo l'atrio. La campagna valida è in
> `../RENDER_2026_V7/` (modello light corretto, 5.450.956 triangoli).

# Render fotorealistici — Sede Centrale "A. Casardi", Barletta (v6.2)

Suite di **16 viste** prodotta con **Cycles (CPU)** dal modello `casardi_sede_centrale.blend`
(SCUOLA **29.643.164** triangoli + CONTESTO 951.294, inviluppo **76,60 × 63,90 m**).

## Parametri di ripresa (identici per tutte le viste)

| Parametro | Valore |
|---|---|
| Risoluzione | 1280 × 800 px, PNG RGB 8 bit |
| Campioni | 32–64 spp adattivi per vista (soglia 0,015) |
| Rimbalzi | max 6 (diffuse/glossy 3, transmission 4, volume 0) |
| Denoise | OpenImageDenoise in post-processo (`denoise_png.py`) |
| Sole | elevazione **34°**, azimut **−62°** (luce da NE, rade i prospetti su Via d'Aragona), 4,60 W/m², 0,53° di diametro |
| Cielo | modello **Nishita** (Mediterraneo), dust 0,45, ozone 1,6 |
| Camera | obiettivo fisico 18–85 mm su sensore 36 mm, altezza occhio 1,65 m nelle viste interne |
| Luce interna | 35 punti caldi (2.700 K) nei corridoi, aule, atrio, esedra, Aula Magna di entrambi i piani |

## Elenco viste

| # | File | Soggetto | Ottica | spp |
|---|---|---|---|---|
| 01 | `render_01_front_via_aragona.png` | Prospetto principale su Via F. d'Aragona: pronao, piloni, loggia con bandiere, pini | 34 mm | 40 |
| 02 | `render_02_pronao_ingresso_100.png` | Ingresso n. 100: gradinata, pronao, portone a pannelli | 34 mm | 48 |
| 03 | `render_03_birdseye_3q_NE.png` | Vista aerea 3/4 da NE: coperture, cortile, contesto urbano | 31 mm | 32 |
| 04 | `render_04_birdseye_3q_SW.png` | Vista aerea 3/4 da SW: volume complessivo e De Nittis | 31 mm | 32 |
| 05 | `render_05_cortile_canestri_esedra.png` | Atrio interno coperto: campi da gioco, canestri, prospetti interni | 24 mm | 44 |
| 06 | `render_06_zenith_coperture.png` | Zenitale: impianto a C, tetti piani, lucernari | 33 mm | 32 |
| 07 | `render_07_interno_corridoio_aule.png` | Corridoio piano terra: soffitto a cassettoni, plafoniere, boiserie, armadietti | 19 mm | 48 |
| 08 | `render_08_interno_atrio_esedra.png` | Atrio d'onore e scalone verso l'esedra | 19 mm | 48 |
| 09 | `render_09_via_vitrani_est.png` | Prospetto est su Via R. Vitrani: palme, giardino | 30 mm | 40 |
| 10 | `render_10_via_liberta_sud.png` | Prospetto sud su Via della Libertà | 30 mm | 40 |
| 11 | `render_11_via_casardi_ovest.png` | Prospetto ovest su Via A. Casardi, vista rialzata da NO | 32 mm | 48 |
| 12 | `render_12_interno_aula_piano_primo.png` | **Aula del piano primo** (pianta di esodo): banchi, cattedra, persiane, boiserie | 18 mm | 56 |
| 13 | `render_13_interno_corridoio_piano_primo.png` | **Corridoio del piano primo** (manica ovest), cassettoni e plafoniere | 20 mm | 56 |
| 14 | `render_14_interno_aula_magna.png` | **Aula Magna** al piano primo nell'esedra: palco, sedute, soffitto a lacunari | 20 mm | 64 |
| 15 | `render_15_cortile_retro_de_nittis.png` | **Retro lato De Nittis**: facciata nord della S.M.S. sul cortile, ingresso con bussola | 30 mm | 48 |
| 16 | `render_16_dettaglio_persiane.png` | Dettaglio materico: persiane a listelli, cornice rossa, ombre dei pini | 85 mm | 64 |

`render_sheet.jpg` = tavola di contatto 4×4 con tutte le viste.

## Come rigenerare

```bash
# una vista
RES=1280x800 /opt/bl/blender-4.3.2-linux-x64/blender --background casardi_sede_centrale.blend \
  --python render_batch.py -- render_05_cortile_canestri_esedra.png
# tutte
RES=1280x800 ALL=1 ... --python render_batch.py -- ALL
# pulizia del rumore residuo (un processo per immagine)
/opt/bl/blender-4.3.2-linux-x64/blender --background --python denoise_png.py -- render_01_front_via_aragona.png
```

Le posizioni camera sono in `views.json` (rigenerate anche da `build_blender_casardi.py`).
