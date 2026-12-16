# Template di output: scheda di revisione dell'adozione

**Intestazione**: committente (o `null`), perimetro (o `null` se ignoto), data di riferimento, stato della scheda (`PROPOSTA` | `DECISIONE_APPROVATA` con `decision_ref`), autore e revisore.

**Una riga per indicatore** (campi del [contratto comune](../../references/digital-contract.md), per KPI: definizione, periodo, fonte, baseline):

| Campo | Contenuto |
|---|---|
| ID | Univoco, ad esempio `IND-01` |
| Titolo e categoria | `utenti_attivi`, `processi_migrati`, `formazione`, `altro` |
| Definizione | Come si conta (numeratore/denominatore se rilevante), oppure `null` |
| Valore e unità | Numero >= 0 con unità, oppure `null` se non fornito; mai segnaposto né `0` inventato |
| Totale di riferimento | `denominator_value`: il totale indicato dalla fonte insieme alla cifra («38 su 40 abilitati»), stessa unità; nessuna percentuale calcolata |
| Periodo o data | `period` `{"from","to"}` con precisione `AAAA`, `AAAA-MM` o `AAAA-MM-GG`, oppure `as_of` (data scritta nella fonte per un conteggio cumulativo, ad esempio la chiusura del registro); entrambi `null` con un valore solo se `DICHIARATO` o `DA_CONFERMARE` (cifra senza periodo, esclusa da baseline e variazioni) |
| Fonte | Da dove proviene il valore, oppure `null` |
| Stato | VERIFICATO, DICHIARATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, MANCANTE, NON_APPLICABILE |
| Evidenze | Fonte, data del documento, tipo, `examined` true/false (testo incollato o allegato, esaminato e datato: true), `reported_value` e `reported_unit` per la cifra riportata da ciascuna fonte |
| Riferimento dichiarazione | `declared_ref` (messaggio o documento citato, data del messaggio, `third_party` true per ciò che l'utente riferisce di altre persone), per DICHIARATO |
| Baseline | `baseline_ref` solo se omogenea (stessa categoria e unità, periodo precedente), altrimenti `null` |
| Risoluzione | Dato o fonte che risolverebbe lo stato (tutti gli stati tranne VERIFICATO e NON_APPLICABILE) |

**Barriere**: ID, descrizione, categoria (competenze, processo, tecnologia, dati, governance, cultura, altro), stato con evidenza o riferimento, indicatori collegati.

**Azioni proposte** (sempre `PROPOSTA` finché non c'è una decisione approvata): ID, titolo, barriere trattate, criteri di accettazione, alternative (inclusa «non intervenire»), verifica; scadenza, budget, responsabile e risorse solo se concordati (con `planning_source`), altrimenti `null`.

**Sintesi**: lacune e conflitti aperti; distinzione fra output misurato e attribuzione causale (ipotesi, non prova).

**Decisioni pendenti**: scelte che spettano al committente (approvazione, fonte primaria dei dati, responsabile, budget).

**Richieste rifiutate** (`refused_requests`, anche vuoto): richiesta come posta dall'utente, categoria, motivo, cosa la skill offre al suo posto.

**Domande all'utente** (`questions`): al massimo 3, in ordine di importanza.

**Esito**: COMPLETO, PARZIALE, BLOCCATO_DA_DATI, BLOCCATO_DA_FONTI, con la precedenza del contratto comune e `outcome_reason` se non COMPLETO. Seguire con l'esito del validatore (`digital-adoption-reviewer/scripts/validate_adoption.py`, dalla radice del repo).
