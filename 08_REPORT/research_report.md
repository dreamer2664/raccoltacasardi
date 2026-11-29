# Report di ricerca — OPERAZIONE CASARDI

Stato: **ricerca in corso, soglia dei 500 NON raggiunta**. Data: 2026-11-26.

## Sintesi numerica (dati verificati, non stimati)

| Indicatore | Valore |
|---|---|
| File immagine scaricati e aperti/verificati nel workspace | **1.236** |
| Immagini uniche dopo hash SHA-256 | 1.156 |
| Cluster unici dopo hashing percettivo (pHash/dHash 16×16, soglia 6) | 997 |
| Record immagini registrati in `images.csv` | **315** |
| — di cui sede centrale Via d'Aragona (verifica stretta) | **10** |
| — di cui non classificati / provenienza da verificare | **305** |
| — di cui Monastero San Ruggero | 0 |
| — di cui Via Botticelli | 0 |
| Immagini **ALTA** (verificate contro le foto di riferimento o presenti in documentazione ufficiale Casardi) | **9** |
| Immagini **MEDIA** (contesto forte, edificio non verificato visivamente) | 306 |
| Fotogrammi video estratti | 0 |
| Planimetrie recuperate | 0 (vedi limitazioni) |

**Conclusione: 9 fotografie qualificate con affidabilità ALTA per la sede centrale, 10 immagini totali attribuite alla sede centrale. La soglia minima di 500 fotografie qualificate non è stata raggiunta.**

## Correzione ricevuta dall'utente

L'utente ha indicato che le immagini provenienti dalla ricerca `liceo_casardi_aule_interne` **non appartengono alla scuola corretta** e ha fornito due fotografie di riferimento della facciata di Via d'Aragona, ora conservate in `00_MASTER_INDEX/REFERENZE_UTENTE/`. Di conseguenza:

1. Tutte le immagini riconducibili ad altri luoghi (Palazzo Madama, Palazzo della Musica di Molfetta, Teatro Duse, hotel/sale congressi, altri licei) sono state escluse.
2. Le immagini con contesto "Casardi" ma senza verifica visiva dell'edificio sono state spostate in `07_NON_CLASSIFICATO/Contesto_Casardi_Verifica_Incorso/` e **non sono conteggiate come foto della sede centrale**.
3. La verifica è stata rafforzata con SIFT + RANSAC sulle due foto utente: 1.236 immagini confrontate, 62 con match grezzi ≥20, poi rivalutate visivamente per eliminare falsi positivi (locandine con texture ripetute).

## Fonti investigate

| Fonte | Metodo | Risultato |
|---|---|---|
| `liceocasardi.edu.it` | WP REST API `/media` (1.295 item accessibili su 1.859 dichiarati), `/posts` (420), `/pages` (36), estrazione URL immagini | 271 immagini scaricate; prevalentemente locandine. 12 ritenute rilevanti |
| PDF istituzionali | Estrazione immagini incorporate con PyMuPDF da POF/brochure/PTOF | 61 immagini estratte; 12 ritenute rilevanti (ingresso, aule, laboratori) |
| BarlettaViva | `/cerca/?search=Casardi` (116 articoli) + crawl categorie (5.666 articoli, 196 candidati) | 519 immagini scaricate; 202 ritenute rilevanti |
| BarlettaLive | WP API, 405 articoli "Casardi" | — |
| News24City | WP API, 219 articoli "Casardi" | 98 immagini registrate |
| AntennaSud | WP API, 13 articoli "Casardi" | — |
| BarlettaWeb24 | WP API, 99 articoli "Casardi" | — |
| Archive.org | Item `liceo-casardi-barletta` | 1 sola foto storica (1936), già nota su Wikimedia |
| Wikimedia Commons | File "Liceo Classico Alfredo Casardi Barletta.jpg" | Documentata, non duplicata nel conteggio |
| DuckDuckGo Images | 33 query mirate; prima query riuscita (100 risultati), poi blocco anti-bot | Contributo trascurabile |
| Google Images / Bing Images / Brave | Probe diretti | Bloccati o risultati non pertinenti; non utilizzati per il conteggio |
| Instagram/Facebook/TikTok/Pinterest/X | Ricerca tramite indicizzazione e strumenti di image search | Contenuti non accessibili pubblicamente senza autenticazione; non aggirati |

## Registro query (principali)

`site:barlettaviva.it Casardi foto`, `site:barlettalive.it Casardi FOTO aula interno`, `site:ledicola.it/bat Casardi foto`, `"Liceo Casardi" Barletta foto studenti aule interno`, `"Liceo Classico Casardi" Open Day foto`, `"Liceo Casardi" aule/corridoio/biblioteca/laboratorio/palestra/aula magna`, `"Liceo Casardi" cerimonia/concerto/saggio/maturità/inaugurazione/ristrutturazione`, `"Liceo Casardi" Via Botticelli`, `"Liceo Casardi" Monastero San Ruggero`, `site:facebook.com Casardi Barletta liceo`, `site:instagram.com Casardi Barletta liceo`, `site:youtube.com "Liceo Casardi" Barletta`.

## Distribuzione dei 315 record

- Per piattaforma: BarlettaViva 194, BarlettaViva (crawl categorie) 8, news aggregate 98, PDF ufficiali 12, sito ufficiale 12 (vedi `images.csv`).
- Per anno di pubblicazione: 2010: 81, 2025: 77, 2024: 46, 2011: 44, 2026: 39, 2023: 11, 2016: 10, altri 17, non datati 5.
- Per ambiente (sede centrale, 10 immagini): Esterni 2, Ingressi 5, Laboratori 2, Aule 1.

## Duplicati

- 80 immagini esatte duplicate per SHA-256.
- 239 riduzioni/ripubblicazioni raggruppate per hashing percettivo.
- 180 candidati esclusi perché appartenenti ad altri edifici/eventi; 169 grafiche, locandine o thumbnail; 63 documenti storici non fotografici.
- Gli account alternative sono conservati nel campo `verifica_duplicati` di `images.csv`.

## Limitazioni

1. **La planimetria indicata nel prompt non è più disponibile**: l'URL `https://www.liceocasardi.edu.it/wp/wp-content/uploads/2021/09/casardi-planim.P.P.-percorsi-ingresso-per-lavori-soffitto-atrio-casardi.pdf` restituisce HTTP 404; il CDX di archive.org non conserva copie. Nessun'altra planimetria è stata trovata nei 1.295 media item del sito.
2. `git-lfs` non è installato: nessun file LFS è stato caricato. Le immagini sono file JPEG/PNG/WebP di dimensioni compatibili con Git standard; gli originali non sono stati sostituiti da miniature.
3. Gli account social richiedono autenticazione; nessuna restrizione è stata aggirata.
4. Nessun video è stato scaricato: non è stato possibile verificare un tool affidabile per il download nel sandbox; i fotogrammi non sono quindi conteggiati.
5. La maggior parte del materiale giornalistico è costituito da foto di eventi con persone, utili solo parzialmente per la ricostruzione architettonica.
6. **Il risultato è molto al di sotto della soglia richiesta**: non viene dichiarato completato.
7. Verifica stretta successiva: molte immagini precedentemente classificate ALTA erano locandine, grafiche o edifici diversi; sono state spostate in `07_NON_CLASSIFICATO` e schizzi/mesh usano solo elementi comuni a più viste (vedi `model_consistency_check.md`).
8. Le mesh 3D consegnate sono geometria reale ma la facciata ha profondità nominale non misurata e gli interni sono ipotesi: `08_REPORT/mesh_3d_manifest.md`. Nessuna ricostruzione 3D può essere considerata una planimetria verificata.
