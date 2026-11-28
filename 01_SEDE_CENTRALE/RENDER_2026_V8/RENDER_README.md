# Render v8 — l'isolato della Sede Centrale Casardi (6,72 M triangoli)

Suite di **16 viste 1280×800** rifatta sul modello della v8: **solo la scuola**, con il suo
marciapiede, le aiuole, le panchine e il viale alberato perimetrale. Nessun edificio
circostante, nessuna strada, nessuna auto parcheggiata: la scuola si legge come un oggetto
unico, senza rumore attorno.

| | v7 light | **v8** |
|---|---|---|
| Triangoli totali | 5.450.956 | **6.723.426** (4.762.294 scuola + 1.961.132 verde/arredo) |
| Contesto urbano | isolati vicini, strade, auto, cassonetti | **nessuno** (`ISOLATED=1`) |
| Base | asfalto + suolo urbano 1,2 km | marciapiede lastricato ±62 × ±56 m + 41 pini in aiuole |
| Via Libertà | persiane, avvolgibili, fascia con 9 lucernari, 2 cancelli | intonaco bianco, finestre nude, **gabbia verde**, **1 cancello** |
| Ombreggiatura | piatta (faccette visibili) | **morbida automatica** a 38° |
| Chiome | 115 sfere per albero | 320 ciuffi orientati + 5 masse di nucleo |
| Intonaci | tinta unita | **patina** con chiazze in scala metrica |
| Tonemapping | Standard −0,32 EV (facciate "sfondate") | **AgX Punchy +0,55 EV** |

## Cosa si è corretto su Via Libertà

* le **due finestre affiancate per piano** sulla testata est (civ. 22) **sono giuste**
  (`ALA_11`, `SV_0286`, `ALA_10`);
* erano sbagliati **persiane, avvolgibili e cassonetti** (rimosse 18.212 facce di legno dal
  prospetto sud), la **fascia bianca con i 9 lucernari** (sostituita dalla gabbia
  antisfondamento verde su montanti e maglia) e il **secondo cancello** a est (non esiste:
  resta solo quello verde a tre ante a ovest);
* testata est **intonacata rosa**, pluviali in **zinco chiaro**, infissi in alluminio chiaro.

## Parametri di ripresa

Cycles CPU, 1280×800, 32 spp adattivi (soglia 0,015), max 6 rimbalzi, sole 34° di elevazione
azimut −62°, cielo Nishita (dust 0,45), 39 luci interne calde su atrio, corridoi, aule e
Aula Magna dei due piani, view transform **AgX** con look **AgX - Punchy** ed esposizione
**+0,55**. Tempo: ~2,5 min a vista, campagna ~45 min su CPU.

Le posizioni camera sono le stesse 16 della v6.2/v7 (`views.json`), così i confronti sono
immediati: 01 fronte Via d'Aragona, 02 pronao, 03-04 aeree 3/4, 05 cortile ed esedra,
06 zenitale delle coperture, 07 corridoio piano terra, 08 atrio, 09 Via Vitrani,
10 Via Libertà sud, 11 Via Casardi ovest, 12-14 interni del piano primo, 15 retro De Nittis,
16 dettaglio finestra.

Tavola di contatto: `render_sheet_v8.jpg`.
