---
name: digital-roadmap-designer
description: Costruisce roadmap di trasformazione digitale con criteri ed evidenze esplicite.
---
# Costruisce roadmap di trasformazione digitale

## Scopo
Supporto alla trasformazione digitale aziendale, indipendente da bandi e fornitori. Produce una roadmap preliminare di iniziative ordinate per criteri approvati, prerequisiti e capacità organizzativa, nel rispetto del [contratto comune](../references/digital-contract.md). La roadmap è una `PROPOSTA` finché l'utente non approva una decisione. Non è un piano esecutivo, un audit né una garanzia di risultato.

## Input
Obiettivi, perimetro, processi, evidenze datate, vincoli e criteri di priorità approvati. Separare dati mancanti, dichiarazioni, ipotesi e decisioni. Chiedere se esistono criteri di priorità approvati dal committente. In un solo turno non si attende la risposta: si produce comunque la bozza con tutte le priorità `null`, si dichiara che i criteri non sono approvati e si elenca la loro approvazione tra le decisioni pendenti. Non descrivere criteri che l'utente non ha indicato: `criteria.description` riporta solo ciò che ha detto (altrimenti `null`). Date, budget, responsabili e risorse si registrano solo se forniti e concordati; se ignoti sono `null`, mai un segnaposto ("TBD", "da definire") né `0`. Un assessment di maturità, se disponibile, è una evidenza da citare, non da rifare.

## Procedura
1. Fissare perimetro, data di riferimento e criteri di priorità; verificare se sono approvati. Una dichiarazione dell'utente in chat (ad esempio «criteri concordati nel kick-off del 2026-11-25») è `DICHIARATO`, con riferimento al messaggio o alla data, mai `VERIFICATO`. I criteri contano come «approvati» (`criteria.approved` true, con `criteria.source` che indica chi e dove) solo se l'utente dice esplicitamente che sono approvati o concordati dal committente; «li abbiamo discussi», il silenzio o criteri solo elencati non bastano. Se il perimetro è ignoto registrarlo `null`: l'esito non potrà essere `COMPLETO`.
2. Elencare le iniziative con ID univoco, titolo ed evidenze (fonte, data con la precisione fornita `AAAA`, `AAAA-MM` o `AAAA-MM-GG`, tipo). La data dell'evidenza è quella del documento o della dichiarazione, non dell'evento che descrive (un gestionale «introdotto nel 2022» non rende `2022` la data del documento). Un documento solo citato e non esaminato è una dichiarazione. Una fonte inaccessibile (portale che non si apre, allegato non ricevuto) si registra come elemento `NON_VERIFICABILE` con `evidence` vuota (o, se la data è nota, evidenza di tipo `dichiarazione`), `resolution` con l'accesso o la copia necessari, e in `outcome_reason` e `pending_decisions`. Due fonti discordanti sullo stesso fatto: elemento `CONFLITTO_FONTI` con due evidenze (una per fonte, ciascuna con la propria data) e `resolution` con la fonte primaria che deciderebbe; non scegliere una delle due.
3. Assegnare a ogni elemento uno stato tra i soli ammessi: `VERIFICATO`, `DICHIARATO`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI`, `IPOTESI`, `PROPOSTA`, `DECISIONE_APPROVATA`, `MANCANTE`, `NON_APPLICABILE`. Ogni stato diverso da `VERIFICATO`, `NON_APPLICABILE` e `DECISIONE_APPROVATA` riporta il dato o la fonte che lo risolverebbe (`resolution`). `VERIFICATO` richiede evidenza datata.
4. Dichiarare le dipendenze fra iniziative con ID esistenti, senza cicli né autodipendenze; collocare i prerequisiti prima delle iniziative che li usano (ad esempio misurare scarti e fermi prima di valutare un MES).
5. Assegnare la priorità (`priority`, intero >= 1, 1 è la più alta) solo con criteri approvati, indicando il criterio applicato in `priority_basis`; altrimenti `priority` e `priority_basis` sono `null`. Se le priorità sono valorizzate, un'iniziativa non può avere priorità più alta (numero minore) di un suo prerequisito; a parità si ammette lavoro in parallelo. Descrivere benefici attesi solo se sostenuti da evidenze, altrimenti `null`; non inventare KPI né stime.
6. Proporre milestone e criteri di accettazione (stato `PROPOSTA`), alternative e criteri di verifica. Non assegnare date, budget, risorse o responsabilità non concordati: valorizzarli solo con una fonte concordata, indicata in `planning_source` (chi li ha concordati, dove e quando). Collegare gli investimenti al catalogo investment-simulation-skills senza anticipare importi.
7. Mantenere la roadmap e le iniziative `PROPOSTA` finché non c'è una decisione approvata dall'utente. `DECISIONE_APPROVATA` si usa solo con riferimento alla decisione (`decision_ref`: oggetto con `reference`, estremi, e `date`); la dichiarazione «è approvato» in chat è `DICHIARATO` finché non ha estremi e data; il silenzio o la mancata obiezione non sono approvazione. Elencare le decisioni pendenti.
8. Fissare l'esito (`outcome`):
   - `BLOCCATO_DA_DATI`: nessun risultato producibile per mancanza di dati (ad esempio perimetro ignoto: una sola iniziativa `MANCANTE` per ottenerlo);
   - `PARZIALE`: la roadmap è prodotta ma con lacune dichiarate (criteri non approvati, date e budget `null`, elementi `MANCANTE`, `IPOTESI` o `DICHIARATO`);
   - `BLOCCATO_DA_FONTI`: manca una fonte o un documento necessario, non fornito o non esaminabile, o le fonti sono in conflitto e senza di esse non si può procedere;
   - `COMPLETO`: solo se il perimetro è noto (non `null`), nessun elemento è `MANCANTE` e ogni altra regola del validatore è soddisfatta; non è sinonimo di roadmap approvata.
   Ogni esito diverso da `COMPLETO` richiede `outcome_reason` (testo reale, mai segnaposto).
9. Dalla radice del repo eseguire `python3 digital-roadmap-designer/scripts/validate_roadmap.py roadmap.json` sulla roadmap in JSON prima di consegnarla e riportarne l'esito.

## Output
Roadmap con ID, evidenze, fonte, stato, gap, alternative, criteri di verifica e decisioni pendenti, secondo il [template](references/roadmap-template.md). Esempio sintetico: [example-roadmap.json](references/example-roadmap.json).

Chiavi JSON essenziali (percorsi relativi alla cartella della skill):
- radice: `committente`, `perimetro` (`null` se ignoto), `data_riferimento`, `roadmap_status` (`PROPOSTA` | `DECISIONE_APPROVATA`), `decision_ref` (`{"reference", "date"}` o `null`), `criteria` (`approved` true/false, `source`, `description`), `outcome`, `outcome_reason`, `pending_decisions`, `initiatives`;
- per iniziativa: `id`, `title`, `status`, `evidence` (`source`, `date`, `type`), `priority`, `priority_basis`, `expected_benefit`, `start_date`, `end_date`, `budget`, `owner`, `resources`, `planning_source` (obbligatorio se uno dei precedenti quattro, o una data di milestone, è valorizzato), `milestones` (`name`, `date`, `status`), `acceptance_criteria`, `alternatives`, `verification`, `dependencies`, `resolution`, e, secondo lo stato, `decision_ref` (`DECISIONE_APPROVATA`) e `reason` (`NON_APPLICABILE`: motivo per cui l'elemento non si applica). Casi di prova: [test-cases.md](references/test-cases.md).

## Guardrail
Non inventare livelli, KPI, costi, date, risorse, obblighi o risultati. Nessuna garanzia di esito, nessuna conformità attestata, certificazione, modifica operativa o scelta automatica. Distinguere assessment preliminare e verifica specialistica. Non presupporre un fornitore o una tecnologia: la soluzione segue dalle evidenze, non il contrario.
