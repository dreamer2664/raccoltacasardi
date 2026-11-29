# Relazione cartografica — Piano Primo vs modello 3D

Data: 28/11/2026 · fonte primaria: 3 foto della *Pianta Piano Primo / Piano di Esodo*
(Liceo Classico Statale – Liceo delle Scienze Umane – Liceo Musicale "A. Casardi",
Via Ferdinando d'Aragona 100, Barletta — tel/fax 0883 531121), caricate in
Google Drive, cartella `Foto secondo piano` (`IMG20261128100016/27/31.jpg`).

---

## 1. Riferimenti metrici

| Riferimento | Valore | Note |
|---|---|---|
| Inviluppo reale del plesso (OSM way **45379408**, `amenity=school`, `check_date=2025-01-18`) | **76,60 m × 63,90 m** | misurato sui lati dell'edificio, non sul lotto |
| Inviluppo del modello (prima della correzione) | 78,10 m × 65,43 m | x −39,05…+39,05 · y −32,55…+32,88 |
| **Rapporto modello/reale** | **1,0196 (X) · 1,0239 (Y)** | modello più grande del **+2,0% / +2,4%** (area +4,4%) |
| Inviluppo del modello (dopo la correzione) | **76,60 m × 63,90 m** | scala applicata: **0,9808 (X) · 0,9766 (Y)** |

La correzione è applicata in `build_blender_casardi.py` subito dopo `_emit`: le
coordinate X e Y di tutti i vertici `*_SCUOLA` vengono riscalate, le quote Z restano
invariate (nessun piano viene schiacciato).

## 2. Scala della cartina (rapporto cartina → modello)

La pianta è una **tavola antincendio**, priva di scala grafica stampata. Misurata sulla
foto `p3.jpg` (4080 × 3072 px) con i profili di inchiostro e la trasformata di Hough:

| Elemento | Pixel (foto) |
|---|---|
| Muro esterno ala ovest (Via Vitrani) | x ≈ **514** in alto → **464** in basso |
| Muro esterno ala est (Via A. Casardi) | x ≈ **3141** → **3195** |
| Estensione dell'inviluppo in X | ≈ **2.746 px** |
| Estensione in Y | ≈ **1.850 px** |

Confrontando con le misure reali:

* scala della tavola fotografata: **1 px ≈ 2,79 cm** (76,60 m / 2.746 px);
* il rapporto d'aspetto della foto (2.746 : 1.850 = **1,48**) non coincide con quello
  reale (76,60 : 63,90 = **1,20**): la foto è presa in obliquo e **comprime la Y di
  circa il 19%**. Per questo la cartina è usata come **riferimento topologico e
  proporzionale** (numero e disposizione dei locali, corpi di fabbrica, corpi scala),
  mentre il riferimento **metrico assoluto** resta il rilievo OSM.

Rapporto operativo usato nel modello: **1 unità di Blender = 1 metro reale**
(scala 1:1), quindi dopo la correzione

> 1 px della cartina ≈ 0,0279 m reale ≈ **0,0279 unità del modello**.

## 3. Cosa dice la pianta (Piano Primo) e cosa è stato corretto

### 3.1 Aule per ala — **corretto**
La pianta è asimmetrica, il modello aveva 5 aule per ala su entrambe:

| Ala | Pianta (Piano Primo) | Modello v6 |
|---|---|---|
| Ovest — Via A. Casardi | **Aule 12-13-14-15-16-17-18-19 = 8 aule** + W.C. a nord | **8 aule** da 5,66 m + W.C. di testa |
| Est — Via Vitrani | **Aule 5-6-7-8-9-10 = 6 aule** + W.C. a sud | **6 aule** da 7,57 m + W.C. di testa |
| Corpo nord — Via F. d'Aragona | Aula 1, Aula 2, Aula 3, Aula 4, **Aula Magna** (esedra sull'atrio), Presidenza, Segreteria, Aula 11, Archivio | corpo d'ingresso con pronao, loggia, esedra e Aula Magna (già presente) |
| Corpo sud | **S.M.S. "De Nittis"** (altra scuola) fra le due ali | vedi §3.2 |

Ogni aula ha ora porta a pannelli sul corridoio, finestre con persiane, lavagna,
cattedra, banchi, armadietti: il piano primo riceve il **livello di dettaglio alto**.

### 3.2 Il retro della scuola (lato De Nittis) — **corretto**
Sulla pianta il cortile interno (*"Atrio interno"*) è **libero** e si apre fino alla
facciata nord della **S.M.S. De Nittis**, che occupa il corpo sud fra le due ali.
Nella v5 il cortile era invaso al centro da una palestra inventata (parquet, spalliere
svedesi, segnapunti) che sporgeva fino a Y = +15,4: un volume che nella realtà non
esisteva e che "chiudeva" il cortile proprio davanti all'ingresso.

Correzioni applicate:

1. **rimossa** la palestra che invadeva il cortile;
2. il cortile ora corre libero dall'esedra fino a **Y = +20,9**;
3. aggiunta la **facciata nord della De Nittis** sul cortile: zoccolo in pietra di
   Trani, 10 finestre con persiane al piano primo, cornicione, e **ingresso con
   bussola vetrata e gradinata**;
4. il corpo sud resta un volume distinto (altra scuola), non più una pertinenza del
   nostro plesso.

### 3.3 Corpi scala e uscite di sicurezza
La pianta indica: scala interna a metà dell'ala Casardi (fra Aula 16 e 17), scala
interna a metà dell'ala Vitrani (fra Aula 9 e 10), quattro **scale esterne di
sicurezza A-B-C-D** (due ai lati dell'esedra, una per ala). Il modello ha le due scale
interne monumentali dell'atrio e le due scale antincendio esterne sulla facciata
laterale: la posizione delle scale esterne resta da rifinire nel prossimo lotto.

## 4. Dettaglio: dove sono finiti i triangoli

| Voce | Prima (v5) | v6 | Delta |
|---|---|---|---|
| **SCUOLA** (solo edificio) | 5.423.890 | **29.643.164** | **+24,2 M** |
| CONTESTO (strade, alberi, auto) | 951.294 | 951.294 | 0 |
| Totale scena | 6.375.184 | 30.594.458 | +24,2 M |
| GLB (Draco, quantizzazione 14/10/12 bit) | 326,8 MB | **111,44 MB** | −66% |

I **+5…10 M richiesti per il piano primo** sono stati superati: il piano primo è
passato da una suddivisione generica a un livello di dettaglio alto, con **lacunari con
rosoni in tutte le aule del piano**, graniglia fine posata piastrella per piastrella,
zoccolature a pannelli fitte, armadietti, cartine, proiettore, corpi illuminanti e
serramenti completi; il piano terra è rimasto al livello v5 (lacunari solo nei
corridoi), così il sovra-dettaglio è concentrato dove lo chiede la pianta.

## 5. Come riprodurre le misure

```bash
cd 04_PLANIMETRIE/rilievo_piano
python3 analyze_plan.py     # profili di inchiostro
python3 hough.py            # muri maestri, coordinate pixel
python3 profiles.py         # fasce orizzontali/verticali
```

Le immagini di lavoro (`grid_p3.jpg`, `hough_lines.jpg`, `ink_mask.png`) sono nella
stessa cartella; le foto originali in `uploads/piani_2piano/`.
