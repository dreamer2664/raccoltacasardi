# Elenco verificato dei siti Street View e Mappe senza registrazione — Via Ferdinando I d'Aragona 100, Barletta

Verifica eseguita il 2026-11-27 tramite Chromium 156 + API pubbliche senza login/sign-up sul perimetro del **Liceo Classico Statale "Alfredo Casardi"**:
- **Nord**: Via Ferdinando I d'Aragona (civico 100)
- **Est**: Via Ruggiero Vitrani
- **Sud**: Via Libertà
- **Ovest**: Via Alfredo Casardi

## 1. Siti Street View / Immagini stradali testati

| Piattaforma | Sign-up richiesto? | Copertura sul perimetro Casardi | Esito utilizzo |
|---|---|---|---|
| **Google Maps Street View** (`google.com/maps` + `photometa/v1` + `streetviewpixels-pa`) | **No** | **Completa su tutte e 4 le vie** (667 panorami georeferenziati nel box perimetrale, incluse serie storiche multi-anno fino ad aprile 2024) | **ATTIVO (Fonte primaria)** — viste multi-angolo e multi-pitch per ogni stazione lungo l'anello completo |
| **Apple Maps Look Around** tramite **Lookmap** (`lookmap.skzk.dev`) | **No** | **Completa su tutte e 4 le vie** (riprese maggio 2024 ad altissima definizione, altezza camera 13,96 m s.l.m.) | **ATTIVO (Fonte primaria incrociata)** — screenshot full-HD via Chromium lungo tutto il giro delle 4 facciate |
| **Mapillary** (`mapillary.com/app` + Graph API web pubblica) | **No** | **61 fotografie** (2048×1536 px) lungo Via Ferdinando I d'Aragona e Via Ruggiero Vitrani | **ATTIVO (Fonte complementare)** — scaricate le viste dirette verso il plesso scolastico |
| **KartaView** (`api.kartaview.org`) | No | 0 tracce presenti a Via d'Aragona (Barletta) | Testato, nessuna copertura locale |
| **Panoramax** (`api.panoramax.xyz`) | No | 0 tracce presenti a Barletta | Testato, nessuna copertura locale |
| **Waze Live Map** (`waze.com/live-map`) | No per la mappa base | Solo mappa stradale/traffico, non offre Street View fotografico delle facciate | Non utile per rilievo architettonico |

## 2. Siti per Viste Satellitari, Aeree e Planimetria metrica (senza sign-up)

| Piattaforma | Sign-up richiesto? | Dati estratti |
|---|---|---|
| **Google Maps Satellite** (`google.com/maps/@...,20z/data=!3m1!1e3`) | **No** | Coperture piane, lucernari/volumi tecnici, esedra semicircolare centrale verso il cortile, corpo Sud (palestra con impianto fotovoltaico), campi sportivi nel cortile, pini e aiuole perimetrali |
| **Esri World Imagery** (`services.arcgisonline.com/.../World_Imagery`) | **No** | Tile ortofoto satellitari indipendenti per verifica coperture |
| **OpenStreetMap API 0.6** (`api.openstreetmap.org/api/0.6/map.json`) | **No** | Poligoni metrici esatti: `way 45379408` (corpo principale a C con esedra semicircolare, 82,9 × 71,9 m), `way 1432247006` (corpo Sud/palestra su Via Libertà, 45,7 × 21,4 m), `way 554627721` (recinto scolastico, 95,6 × 72,7 m) e aiuole perimetrali |
