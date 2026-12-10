---
name: digital-adoption-reviewer
description: Revisiona adozione, competenze e barriere con indicatori, fonti e stati espliciti.
---
# Revisiona adozione, competenze e barriere

## Scopo
Supporto alla trasformazione digitale aziendale, indipendente da bandi e fornitori. Produce una scheda di lavoro sull'adozione di una soluzione digitale: indicatori di utilizzo (utenti attivi, processi migrati, formazione) con valore, unità, periodo, fonte e stato; barriere; azioni proposte. Rispetta il [contratto comune](../references/digital-contract.md). La scheda è una `PROPOSTA` finché l'utente non approva una decisione. Non è un audit, una valutazione di conformità, una consulenza né una garanzia di risultato.

## Input
Obiettivi, perimetro (quale soluzione, quali unità e utenti), indicatori con periodo e fonte, evidenze datate, vincoli. Separare dati mancanti, dichiarazioni, ipotesi e decisioni. Un indicatore non fornito è `null` (valore, unità, periodo, fonte), mai un segnaposto ("non indicato", "n.d.", "TBD", "da definire", "ignoto", "unknown", "-") né `0` inventato. Il valore `0` è ammesso solo se l'utente o un documento esaminato lo riporta davvero (ad esempio zero processi migrati) e con unità, periodo e fonte. Non descrivere baseline, soglie o obiettivi che l'utente non ha indicato.

## Procedura
1. Fissare perimetro e data di riferimento. Se il perimetro è ignoto registrarlo `null`: l'esito non potrà essere `COMPLETO`. Se il committente è ignoto, `committente` è `null`. Se l'utente chiede un parere sulla conformità, una garanzia di esito o un ROI: rifiuto motivato nel messaggio e rinvio alla verifica specialistica (passo 10).
2. Elencare gli indicatori con ID univoco, `title`, `category` (`utenti_attivi`, `processi_migrati`, `formazione`, `altro`), `definition` (come si conta, o `null`), `value`, `unit`, `period` (`{"from","to"}`), `source` e `status`. Un indicatore di cui non si ha alcun dato è un elemento `MANCANTE` con `value`, `unit`, `period` e `source` a `null` e `resolution` con il dato necessario. Non stimare, non interpolare, non ricavare un valore da altri.
3. Assegnare a ogni indicatore e barriera uno stato tra i soli ammessi: `VERIFICATO`, `DICHIARATO`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI`, `IPOTESI`, `PROPOSTA`, `DECISIONE_APPROVATA`, `MANCANTE`, `NON_APPLICABILE` (per indicatori e barriere restano esclusi `PROPOSTA` e `DECISIONE_APPROVATA`, riservati a azioni e scheda). Regole:
   - `VERIFICATO`: solo con un `evidence` datato, con `examined` true e di tipo diverso da `dichiarazione`, e con `value`. Una dichiarazione in chat non è mai `VERIFICATO`.
   - `DICHIARATO`: richiede `declared_ref` (`reference` con messaggio o documento citato, e `date`). Un documento solo citato e non ricevuto è `DICHIARATO`, con `resolution` che chiede la copia.
   - `DA_CONFERMARE`: dato riportato ma da confermare; richiede `declared_ref` o una evidenza datata, e `resolution`.
   - `CONFLITTO_FONTI`: solo con almeno due evidenze documentali distinte (tipo `documento`, `export_sistema` o `report`, fonti diverse, ciascuna con la propria data); `value` è `null` e `resolution` indica la fonte primaria che deciderebbe. Non scegliere una delle due.
   - `NON_VERIFICABILE`: fonte inaccessibile o non esaminabile; `value` `null`, `resolution` con l'accesso o la copia necessari.
   - `IPOTESI` e `MANCANTE`: `value` `null`; `resolution` obbligatoria. `NON_APPLICABILE`: richiede `reason`.
   - `value` valorizzato è ammesso solo con stato `VERIFICATO`, `DICHIARATO` o `DA_CONFERMARE`, ed è sempre accompagnato da `unit`, `period` e `source`. Le unità percentuali sono tra 0 e 100.
   Ogni stato diverso da `VERIFICATO`, `NON_APPLICABILE` e `DECISIONE_APPROVATA` riporta il dato o la fonte che lo risolverebbe (`resolution`). La data di una evidenza è quella del documento, non dell'evento descritto.
4. Confrontare prima e dopo solo su basi omogenee: `baseline_ref` (ID di un altro indicatore) richiede stessa `category` e stessa `unit`, entrambi i valori forniti e periodo della baseline che termina prima dell'inizio del periodo corrente. Se la base non è omogenea o manca un valore, `baseline_ref` è `null` e non si calcola nessuna variazione. Distinguere output (utilizzo misurato) da outcome e attribuzione causale: un aumento dell'uso non prova che un'azione ne sia la causa; ogni causa è al più una `IPOTESI` tra le barriere.
5. Registrare le barriere (`barriers`): `id`, `description`, `category` (`competenze`, `processo`, `tecnologia`, `dati`, `governance`, `cultura`, `altro`), `status` con le stesse regole del passo 3, `related_indicators` (ID esistenti). Una barriera riferita dagli utenti ma senza evidenza è `DICHIARATO`; senza nemmeno un riferimento è `IPOTESI`.
6. Proporre azioni (`actions`): sempre `PROPOSTA`, mai attivate automaticamente. Ogni azione ha `id`, `title`, `addresses_barriers` (ID esistenti, almeno uno), `acceptance_criteria` (elenco reale), `verification` (come si controllerà l'effetto), `alternatives` (inclusa «non intervenire»). Scadenza, budget, responsabile e risorse si registrano solo se forniti e concordati, con `planning_source` (chi, dove, quando); altrimenti `null`, mai segnaposto né `0`. Formazione e miglioramenti sono proposte contestuali alle barriere rilevate, non un piano standard.
7. Mantenere la scheda e le azioni `PROPOSTA` finché non c'è una decisione approvata. `DECISIONE_APPROVATA` si usa solo con `decision_ref` (`reference` e `date`) riferito a un documento esaminato; «è approvato» in chat è `DICHIARATO` finché non ha estremi e data; il silenzio non è approvazione. Elencare le decisioni pendenti (`pending_decisions`).
8. Fissare l'esito (`outcome`):
   - `BLOCCATO_DA_DATI`: nessun risultato producibile per mancanza di dati (perimetro ignoto; oppure nessun indicatore con valore: una sola riga `MANCANTE` per ottenerlo);
   - `PARZIALE`: la scheda è prodotta con lacune dichiarate (indicatori `MANCANTE`, `DICHIARATO`, `DA_CONFERMARE`, `IPOTESI`, conflitti isolati);
   - `BLOCCATO_DA_FONTI`: una fonte o un documento necessario non è stato fornito o non è esaminabile, oppure le fonti sono in conflitto, e senza di esso non si può procedere (richiede almeno un elemento `NON_VERIFICABILE` o `CONFLITTO_FONTI`);
   - `COMPLETO`: solo se il validatore lo ammette: perimetro noto (non `null`), almeno un indicatore con valore, nessun elemento `MANCANTE`, `DA_CONFERMARE`, `NON_VERIFICABILE` o `CONFLITTO_FONTI`, nessuna evidenza con `examined` false. Non è sinonimo di scheda approvata né di adozione riuscita.
   Ogni esito diverso da `COMPLETO` richiede `outcome_reason` (testo reale).
9. Non produrre valutazioni di conformità, certificazioni, punteggi aggregati né giudizi sull'adozione («riuscita», «fallita»): descrivere indicatori, fonti, stati e lacune.
10. Una richiesta di parere o garanzia (esito, ROI, conformità, «certifica che l'adozione è riuscita»): rifiuto motivato nel messaggio e rinvio alla verifica specialistica; la scheda è opzionale e, se prodotta, non contiene garanzie né conformità attestate.
11. Dalla radice del repo eseguire `python3 digital-adoption-reviewer/scripts/validate_adoption.py adoption.json` sulla scheda in JSON prima di consegnarla e riportarne l'esito.

## Stati e esiti
Stati (skills-core 0.4.0): `VERIFICATO`, `DICHIARATO`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI`, `IPOTESI`, `PROPOSTA`, `DECISIONE_APPROVATA`, `MANCANTE`, `NON_APPLICABILE`. Esiti: `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`. Nessun'altra sigla è ammessa. Criteri di scelta dell'esito: passo 8.

## Output
Scheda con ID, indicatori (valore, unità, periodo, fonte, stato), evidenze, barriere, azioni proposte, gap, alternative, criteri di verifica e decisioni pendenti, secondo il [template](references/adoption-template.md). Esempio sintetico: [example-adoption.json](references/example-adoption.json).

Chiavi JSON essenziali (percorsi relativi alla cartella della skill):
- radice: `committente`, `perimetro` (`null` se ignoto), `data_riferimento`, `review_status` (`PROPOSTA` | `DECISIONE_APPROVATA`), `decision_ref` (`{"reference", "date"}` o `null`), `outcome`, `outcome_reason`, `pending_decisions`, `indicators`, `barriers`, `actions`;
- per indicatore: `id`, `title`, `category`, `definition`, `value` (numero >= 0 o `null`), `unit`, `period` (`{"from","to"}` o `null`), `baseline_ref`, `source`, `status`, `evidence` (`source`, `date`, `type` tra `documento`/`export_sistema`/`report`/`dichiarazione`/`altro`, `examined` true/false), `declared_ref` (`{"reference","date"}`), `resolution`, `reason` (`NON_APPLICABILE`);
- per barriera: `id`, `description`, `category`, `status`, `evidence`, `declared_ref`, `related_indicators`, `resolution`, `reason`;
- per azione: `id`, `title`, `status` (`PROPOSTA` | `DECISIONE_APPROVATA` con `decision_ref`), `addresses_barriers`, `owner`, `resources`, `budget`, `due_date`, `planning_source` (obbligatorio se uno dei quattro precedenti è valorizzato), `acceptance_criteria`, `alternatives`, `verification`.
Casi di prova: [test-cases.md](references/test-cases.md).

## Guardrail
Non inventare indicatori, valori, periodi, baseline, KPI, costi, obblighi, norme o risultati; dove servono fonti ufficiali (ad esempio sul trattamento dei dati degli utenti o sugli obblighi di formazione) indicare la categoria di fonte da consultare, non numeri o articoli. Nessuna garanzia di esito, nessuna conformità attestata, certificazione, modifica operativa, attivazione automatica o scelta automatica. Distinguere assessment preliminare e verifica specialistica. Non presupporre un fornitore o una tecnologia.
