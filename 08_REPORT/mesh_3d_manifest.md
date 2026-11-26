# Manifesto dei modelli 3D reali — Liceo Casardi, Via d'Aragona

Aggiornato il 2026-11-26 dopo la revisione richiesta dall'utente (“orribili”: modelli schematici sostituiti). I file seguenti sono **mesh 3D reali** con geometria indicizzata, non disegni vettoriali. Gli SVG restano solo diagrammi di supporto.

## Modello primario: facciata fototexturizzata

| File | Contenuto | Evidenza e limiti |
|---|---|---|
| `01_SEDE_CENTRALE/SKETCH_3D/facade_photo_textured.glb` | 15 geometrie, mesh GLB 2.0 con texture **incorporata** (4,3 MB). Fronte della facciata ricostruito come sette quadri fototexturizzati più volumi laterali, pilastri in rilievo, campata incassata, architrave, tetto e gradini. | La texture è la foto registrata `00_MASTER_INDEX/EVIDENZE_FACCIATA/n00047.jpg` (= CAS-0021, 110 inlier contro la foto utente). La **profondità nominale D = 120 unità non è verificata**; il retro è una superficie cieca, non una ricostruzione. |
| `.obj` + `.mtl` + `material_0.png` | Stesso modello in formato OBJ con materiale e texture esterna. | Da usare come coppia `.obj`/`.mtl`/`.png`: il solo OBJ non contiene la texture. |
| `facade_photo_textured_front.png` / `_3q.png` | Anteprime dal fronte verificato (−Y) e da tre quarti. | Render di controllo, non fotografie. La vista da +Y mostra il retro cieco e non è la facciata di riferimento. |

La facciata è stata ricostruita **sulla base dell'immagine**, non con forme inventate: pilastri in pietra convergenti, ali con finestre e fascia rossa, balcone con bandiere, portale con targa e gradini sono tutti visibili nella foto usata come texture. Alberi e cielo presenti nella texture appartengono alla foto sorgente e **non** sono geometria 3D; sono dichiarati come tale.

## Modelli interni (ipotesi esplicite)

| File | Contenuto | Evidenza e limiti |
|---|---|---|
| `interior_lab_hypothesis.glb/.obj` + `interior_lab_preview.png` | 75 geometrie, 1.388 triangoli. Tavolo rotondo blu con laptop, sedie blu, pareti divisorie scure con montanti chiari, schermo di proiezione, secondo tavolo parziale. | Ispirato a CAS-0062/0063 (due crop della **stessa** foto). La foto precede il modello: file, dimensioni e numero di postazioni sono **ipotesi**; un solo riferimento non dimostra la pianta. |
| `interior_hall_hypothesis.glb/.obj` + `interior_hall_preview.png` | 109 geometrie, 1.308 triangoli. Aula per prove orchestrali: finestre alte a più riquadri, lavagna, armadi, file di sedie e leggii, altoparlanti. | Ispirato a CAS-0074. **Ipotesi**: la foto mostra una prova d'orchestra, non una planimetria. Nessun collegamento con la facciata o con il laboratorio è assertito. |

I precedenti modelli schematici (facciata a scatole e moduli interni a file di banchi rettangolari) sono stati **rimossi**: furono giudicati inadeguati e il laboratorio, in particolare, non corrispondeva alla foto accettata (tavolo rotondo, non file di banchi).

## Coordinate e unità

- `X` = orizzontale, `Z` = verticale, `Y` = profondità; il fronte verificato guarda verso `−Y`.
- `U` = larghezza della campata centrale = 100 unità del modello. Nessuna misura in metri: la foto non fornisce scala assoluta.
- `D = 120` è un valore **nominale dichiarato**, usato solo per dare spessore al modello. Non è una misura dell'edificio.

## Rigenerazione e verifica

```bash
python3 01_SEDE_CENTRALE/SKETCH_3D/build_photo_facade.py
python3 01_SEDE_CENTRALE/SKETCH_3D/build_models.py
python3 99_WORK/verify_meshes.py
```

`verify_meshes.py` riapre tutti i GLB, verifica triangoli, compagni OBJ e, per la facciata, presenza di MTL e texture PNG.

## Limiti dichiarati

Non sono ricostruiti: retro reale, copertura verificata, scale, pianerottoli, uffici, servizi, impianti, Aula Magna verificata, true planimetrie. Nessuna profondità, quota assoluta o collegamento interno è presentato come dato acquisito. La soglia delle 500 fotografie qualificate resta non raggiunta (315 record, 10 attribuiti alla sede centrale).
