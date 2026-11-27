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
- [x] Validare mesh/indice (`verify_meshes.py`) e sincronizzare commit + push su `origin/main`
