# To-do list — OPERAZIONE CASARDI (Ricostruzione Blender + Rilievo Mappe/Street View)

## Regole vincolanti dell'utente
- **VIETATO incollare foto come texture sul modello 3D** (nessun photo-projection / photo-texturing).
- Analizzare attentamente le foto e **ricostruire a mano l'edificio in Blender** (`bpy` -> `.blend` + `.glb` + `.obj`) con geometria architettonica fedele e materiali puliti.
- Raccogliere un grande database di **almeno 500 immagini** da siti di mappe / Street View **senza obbligo di registrazione**, percorrendo l'intero anello attorno alla scuola:
  1. Partenza: **Via Ferdinando I d'Aragona** (~civico 100) verso Est
  2. **Via Ruggiero Vitrani** (lato Est, da Nord a Sud)
  3. **Via Libertà** (lato Sud, da Est a Ovest)
  4. **Via Alfredo Casardi** (lato Ovest, da Sud a Nord)
  5. Ritorno su **Via Ferdinando I d'Aragona** fino al civico 100
  6. **Viste satellitari / ortofoto** per studiare coperture, cortile interno, esedra e corpo Sud

## Stato attività
- [x] Installare **Blender 4.3.2** (`/usr/bin/blender`) e **Chromium 156** (`/usr/bin/chromium`)
- [x] Compilare e testare la lista di siti Mappe / Street View **senza sign-up** (`08_REPORT/streetview_sources_plan.md`)
- [x] Scaricare e catalogare **646 immagini** lungo il giro completo delle 4 vie + viste satellitari in `01_SEDE_CENTRALE/RILIEVO_STREETVIEW_SATELLITE/` (totale archivio portato a **961 immagini**, di cui **656 Sede Centrale**, superando la soglia >= 500)
- [x] Ispezionare visivamente tutte le 4 facciate + coperture + cortile interno
- [x] Modellare su **Blender 4.3.2** l'intero complesso scolastico del Liceo Casardi (`casardi_sede_centrale.blend` + `.glb` + `.obj`, zero foto incollate), renderizzare 6 viste Cycles 1600×1000 e correggere tutti i dettagli geometrici dopo controllo visivo
- [x] **Upgrade v2 ad alto dettaglio + Interni camminabili**: analisi 1:1 di tutti i crop ad alta risoluzione dalle foto di Maps/Satellite, correzione di canestri da basket regolamentari FIP, finestre trasparenti a doppio profilo con tapparelle e inferriate, sommità pilastri con pinne verticali in pietra di Trani, pianta a croce continua con Esedra, contesto stradale e urbano tutto intorno, e costruzione completa di **interni generici camminabili** (Grande Atrio d'Onore, scalone monumentale + scale secondarie, Auditorium/Aula Magna nell'Esedra, corridoi ad anello attrezzati su più livelli, Palestra e ~28 aule/laboratori arredati intorno) con 8 render Cycles 1600×1000
- [x] Validare mesh/trasparenza/zero-texture (`verify_meshes.py`) e sincronizzare commit + push su `origin/main`
- [x] **Upgrade v3 interni/esterni**: eliminati tutti gli elementi fluttuanti e gli errori ovvi (sedie, poltroncine, podio, lavagne, radiatori, estintori, luci, scale, pianerottoli, porte, gradini esterni, tronchi palme) e migliorati gli esterni da Street View (tapparelle, bandiere, alberi, parcheggi, segnaletica, panchine, armadietti, aule Sud, antenna) con 8 render riverificati
- [x] **Upgrade v4 fotorealistico**: materiali PBR procedurali con bump, cielo Nishita + sole fisico + foschia su Z, sagrato a gradoni con parapetti, cordoli/caditoie/chiusini/dissuasori/rastrelliere, isolati vicini con facciate e fronte urbano su Via d'Aragona, pini e palme ricostruiti, auto dettagliate, 10 render 1440x900 con denoise
