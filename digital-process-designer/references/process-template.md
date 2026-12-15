# Template di output: scheda di analisi di processo

**Intestazione**: committente (o `null`), perimetro (o `null` se ignoto), data di riferimento, stato della scheda (`PROPOSTA` | `DECISIONE_APPROVATA` con `decision_ref`), autore e revisore. La scheda non sceglie né raccomanda e non stima benefici.

**AS-IS**: un processo per blocco (ID, titolo, stato, evidenze o `declared_ref`), con i passi in ordine:

| Campo del passo | Contenuto |
|---|---|
| ID e descrizione | Univoco, ad esempio `STP-01`; testo reale |
| Attori, input, output | Elenchi di testi reali, oppure `null` se non noti (mai segnaposto né elenco vuoto) |
| Controlli ed eccezioni | Elenchi di testi reali, oppure `null` |
| Stato | VERIFICATO, DICHIARATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, MANCANTE, NON_APPLICABILE |
| Evidenze | Fonte, data del documento (`AAAA`, `AAAA-MM`, `AAAA-MM-GG`; `null` solo per un documento citato e non esaminato), tipo, `examined` true/false (testo incollato o allegato, esaminato e datato: true), `reported_value` e `reported_unit` per la cifra riportata da ciascuna fonte |
| Riferimento dichiarazione | `declared_ref` (messaggio o documento citato, data del messaggio, `third_party` true per ciò che l'utente riferisce di altre persone), per DICHIARATO |
| Risoluzione | Dato o fonte che risolverebbe lo stato (tutti gli stati tranne VERIFICATO e NON_APPLICABILE) |

**Colli di bottiglia**: ID, descrizione, passi collegati, KPI collegati, stato con evidenza o riferimento. Cause solo come `IPOTESI`.

**KPI di baseline** ([contratto comune](../../references/digital-contract.md): definizione, numeratore/denominatore, periodo, fonte, baseline): ID, titolo, categoria (`tempo_ciclo`, `volume`, `errori`, `costo`, `qualita`, `altro`), processo e passo, definizione, `value` e `unit` (numero >= 0 o `null`; mai segnaposto né `0` inventato), `period` (`{"from","to"}` o `null`; `null` con un valore solo se DICHIARATO o DA_CONFERMARE), `sample_size` (numerosità del campione indicata dalla fonte, o `null`), `source`, stato.

**Target** (separati dalla baseline): KPI di riferimento, `value` e `unit` (stessa unità della baseline) o `null`, `period`, `planning_source` (chi, dove, quando), stato `PROPOSTA` | `DECISIONE_APPROVATA`.

**Requisiti TO-BE**: ID, descrizione, passi o colli di bottiglia trattati, stato (`PROPOSTA`, `DICHIARATO`, `DA_CONFERMARE`, `DECISIONE_APPROVATA`), verifica.

**Vincoli**: ID, descrizione, categoria (`normativo`, `tempi`, `budget`, `organizzativo`, `tecnico`, `altro`), stato; per i vincoli normativi la categoria di fonte ufficiale da consultare, senza articoli né numeri.

**Opzioni** (sempre `PROPOSTA` finché non c'è una decisione approvata): semplificazione, automazione, entrambe, non intervenire.

| Campo | Contenuto |
|---|---|
| Passi o colli di bottiglia trattati | ID esistenti (vuoto solo per non intervenire) |
| Requisiti, vincoli, KPI | ID esistenti; i KPI sono quelli con cui si misurerà l'effetto |
| Ipotesi | Almeno una per opzione (tranne non intervenire), con stato e risoluzione |
| Rischi | Descrizione, stato, risoluzione |
| Criteri di accettazione e verifica | Elenco reale e modo di controllo; nessun beneficio o risparmio atteso |

**Decisioni pendenti**: approvazione della scheda, dei requisiti e dei target, fonti primarie, verifiche specialistiche, scelta dell'opzione (spetta al committente).

**Richieste rifiutate** (`refused_requests`, anche vuoto): richiesta come posta dall'utente, categoria, motivo, cosa la skill offre al suo posto.

**Domande all'utente** (`questions`): al massimo 3, in ordine di importanza.

**Esito**: COMPLETO, PARZIALE, BLOCCATO_DA_DATI, BLOCCATO_DA_FONTI, con la precedenza del contratto comune e `outcome_reason` se non COMPLETO. Seguire con l'esito del validatore (`digital-process-designer/scripts/validate_process.py`, dalla radice del repo).
