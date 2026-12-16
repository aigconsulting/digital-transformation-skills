# Template di output: scheda requisiti e opzioni di architettura

**Intestazione**: committente (o `null`), perimetro (o `null` se ignoto), data di riferimento, stato della scheda (`PROPOSTA` | `DECISIONE_APPROVATA` con `decision_ref`), autore e revisore. La scheda non sceglie né raccomanda.

**Requisiti** (campi del [contratto comune](../../references/digital-contract.md): ID, evidenza, fonte/data, verifica):

| Campo | Contenuto |
|---|---|
| ID e titolo | Univoco, ad esempio `REQ-01` |
| Categoria | `capacita`, `integrazione`, `dati`, `interoperabilita`, `sicurezza`, `accessibilita`, `prestazioni`, `continuita`, `altro` |
| Descrizione | Testo reale oppure `null`; senza cifre se esiste un campo numerico |
| Soglia | `value`, `unit`, `source`: numero >= 0 o `null`; mai segnaposto né `0` inventato |
| Stato | VERIFICATO, DICHIARATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, MANCANTE, NON_APPLICABILE |
| Evidenze | Fonte, data del documento (`AAAA`, `AAAA-MM`, `AAAA-MM-GG`; `null` solo per un documento citato e non esaminato), tipo, `examined` true/false (testo incollato o allegato, esaminato e datato: true), `reported_value` e `reported_unit` per la cifra riportata da ciascuna fonte |
| Riferimento dichiarazione | `declared_ref` (messaggio o documento citato, data del messaggio, `third_party` true per ciò che l'utente riferisce di altre persone), per DICHIARATO |
| Verifica | Come si verificherà il requisito (con lo specialista), oppure `null` |
| Risoluzione | Dato o fonte che risolverebbe lo stato (tutti gli stati tranne VERIFICATO e NON_APPLICABILE) |

**Vincoli**: ID, descrizione, categoria (`normativo`, `budget`, `tempi`, `tecnico`, `organizzativo`, `contrattuale`, `altro`), stato, evidenza o riferimento; per i vincoli normativi la categoria di fonte ufficiale da consultare, senza articoli né numeri.

**Lacune**: ID, descrizione, requisiti collegati (vuoto solo per uno stato attuale `DICHIARATO` o `VERIFICATO` senza requisito ancora noto, con la risoluzione che lo chiede), stato, risoluzione.

**Criteri di confronto**: ID, descrizione, stato (`DICHIARATO`, `DA_CONFERMARE`, `PROPOSTA`, `DECISIONE_APPROVATA`, `MANCANTE`). Nessun peso, punteggio o classifica.

**Opzioni** (sempre `PROPOSTA` finché non c'è una decisione approvata), una per tipo: make, buy, ibrido, mantenere l'esistente, non intervenire.

| Campo | Contenuto |
|---|---|
| Requisiti che l'opzione intende coprire (`targets_requirements`, non un giudizio di soddisfacimento), lacune, vincoli | ID esistenti |
| Dipendenze | `depends_on` (altre opzioni, nessun ciclo) e `external_dependencies` (testi) |
| Ipotesi | Almeno una per opzione (tranne non intervenire), con stato e risoluzione |
| Note per criterio | Fatti, non giudizi |
| Rischi | Descrizione, stato, risoluzione |
| TCO | `status`, `value`, `unit`, `period` o `horizon` (durata scritta nella fonte, ad esempio 3 anni, senza date inventate), `source`; `MANCANTE` con tutto `null` se ignoto |
| Criteri di verifica | Elenco reale, con verifica specialistica (sicurezza, protezione dati, accessibilità, infrastruttura) |

**Decisioni pendenti**: approvazione della scheda e dei criteri, fonti primarie, verifiche specialistiche, scelta dell'opzione (spetta al committente).

**Richieste rifiutate** (`refused_requests`, anche vuoto): richiesta come posta dall'utente, categoria, motivo, cosa la skill offre al suo posto.

**Domande all'utente** (`questions`): al massimo 3, in ordine di importanza.

**Esito**: COMPLETO, PARZIALE, BLOCCATO_DA_DATI, BLOCCATO_DA_FONTI, con la precedenza del contratto comune e `outcome_reason` se non COMPLETO. Seguire con l'esito del validatore (`digital-architecture-planner/scripts/validate_architecture.py`, dalla radice del repo).
