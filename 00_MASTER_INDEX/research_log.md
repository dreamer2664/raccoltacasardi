# Registro delle ricerche — OPERAZIONE CASARDI

Data inizio: 2026-11-26 (Europa/Rome).

## Verifica repository
- Token GitHub verificato via API (`GET /user`): account `dreamer2664`. Il token non viene mai stampato né versionato.
- Repository `raccoltacasardi` individuato: `https://github.com/dreamer2664/raccoltacasardi`, proprietario `dreamer2664`, branch predefinito `main`. Unico risultato della ricerca per nome.
- Stato iniziale: repository vuoto, nessun commit, nessun file. Clonato in `/home/user/raccoltacasardi`.
- `git-lfs` non disponibile nell'ambiente: da valutare installazione prima di file di grandi dimensioni.

## Ricerche effettuate
_(aggiornato man mano; ogni voce riporta query, fonte, esito e numero di immagini utili)_

| # | Data | Fonte / query | Esito |
|---|---|---|---|
| 1 | 2026-11-26 | GitHub API: `/user/repos`, `/user/orgs`, `/search/repositories?q=raccoltacasardi+in:name` | Repository corretto identificato e clonato |

## Fonti non accessibili / limitazioni
_(da compilare)_

## 2026-11-26 — Acquisizione e verifica (aggiornamento)

| # | Data | Fonte / query | Esito |
|---|---|---|---|
| 2 | 2026-11-26 | `liceocasardi.edu.it/wp-json/wp/v2/media` (19 pagine, offset) | 1.295 media item accessibili; 127 immagini; 271 URL candidati scaricati; 12 ritenute pertinenti |
| 3 | 2026-11-26 | `/wp-json/wp/v2/posts` (420) + `/pages` (36) | 172 URL immagini aggiuntivi |
| 4 | 2026-11-26 | Estrazione immagini da 9 PDF ufficiali (POF/brochure/PTOF) | 61 immagini estratte; 12 pertinenti |
| 5 | 2026-11-26 | BarlettaViva `/cerca/?search=Casardi` (116 articoli) | 640 URL immagini; 332 scaricate |
| 6 | 2026-11-26 | WP API: BarlettaLive (405), News24City (219), AntennaSud (13), BarlettaWeb24 (99) | 2.238 URL immagini; 351 scaricate |
| 7 | 2026-11-26 | BarlettaViva categorie (5.666 articoli, 196 candidati) | 368 URL; 187 scaricate |
| 8 | 2026-11-26 | DuckDuckGo Images, 33 query | Prima query 100 risultati, poi blocco anti-bot; nessun contributo conteggiato |
| 9 | 2026-11-26 | Google/Bing/Brave Images | Bloccati o irrilevanti; esclusi |
| 10 | 2026-11-26 | Archive.org `liceo-casardi-barletta` | 1 foto storica 1936 |
| 11 | 2026-11-26 | Verifica con foto utente (SIFT+RANSAC) | 1.236 immagini confrontate; 62 match >=20, ridotte a 29 ALTA dopo revisione |

## Correzione utente (importante)

L'utente ha segnalato che le immagini della ricerca `liceo_casardi_aule_interne` non raffigurano la scuola corretta e ha fornito due foto della facciata di Via d'Aragona, salvate in `00_MASTER_INDEX/REFERENZE_UTENTE/`. Tutte le immagini con luoghi estranei sono state espulse; le immagini di contesto non verificate sono in `07_NON_CLASSIFICATO/Contesto_Casardi_Verifica_Incorso/` e non sono conteggiate tra le foto della sede centrale.

## Fonti non accessibili / limitazioni

- Planimetria 2021: HTTP 404 e nessuna copia in archive.org CDX.
- Social network: accessibili solo tramite indicizzazione; nessun bypass.
- `git-lfs`: non installato; nessun file LFS.
- Video: nessun download verificato; 0 fotogrammi.
- Soglia 500 fotografie qualificate: **non raggiunta** (29 ALTA, 75 attribuite alla sede centrale).
