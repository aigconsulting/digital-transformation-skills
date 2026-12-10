---
name: digital-roadmap-designer
description: Costruisce roadmap di trasformazione digitale con criteri ed evidenze esplicite.
---
# Costruisce roadmap di trasformazione digitale

## Scopo
Supporto alla trasformazione digitale aziendale, indipendente da bandi e fornitori. Produce una roadmap preliminare di iniziative ordinate per criteri approvati, prerequisiti e capacità organizzativa, nel rispetto del [contratto comune](../references/digital-contract.md). La roadmap è una `PROPOSTA` finché l'utente non approva una decisione. Non è un piano esecutivo, un audit né una garanzia di risultato.

## Input
Obiettivi, perimetro, processi, evidenze datate, vincoli e criteri di priorità approvati. Separare dati mancanti, dichiarazioni, ipotesi e decisioni. Chiedere se esistono criteri di priorità approvati dal committente: in loro assenza non assegnare priorità (`null`) e dichiararlo. Date, budget, responsabili e risorse si registrano solo se forniti e concordati; se ignoti sono `null`, mai un segnaposto ("TBD", "da definire") né `0`. Un assessment di maturità, se disponibile, è una evidenza da citare, non da rifare.

## Procedura
1. Fissare perimetro, data di riferimento e criteri di priorità; verificare se sono approvati. Se il perimetro è ignoto registrarlo `null`: l'esito non potrà essere `COMPLETO`.
2. Elencare le iniziative con ID univoco, titolo ed evidenze (fonte, data con la precisione fornita `AAAA`, `AAAA-MM` o `AAAA-MM-GG`, tipo). Un documento solo citato e non esaminato è una dichiarazione.
3. Assegnare a ogni elemento uno stato tra i soli ammessi: `VERIFICATO`, `DICHIARATO`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI`, `IPOTESI`, `PROPOSTA`, `DECISIONE_APPROVATA`, `MANCANTE`, `NON_APPLICABILE`. Ogni stato diverso da `VERIFICATO`, `NON_APPLICABILE` e `DECISIONE_APPROVATA` riporta il dato o la fonte che lo risolverebbe (`resolution`). `VERIFICATO` richiede evidenza datata.
4. Dichiarare le dipendenze fra iniziative con ID esistenti, senza cicli né autodipendenze; collocare i prerequisiti prima delle iniziative che li usano (ad esempio misurare scarti e fermi prima di valutare un MES).
5. Assegnare la priorità solo con criteri approvati, indicando il criterio applicato; altrimenti `null`. Descrivere benefici attesi solo se sostenuti da evidenze, altrimenti `null`; non inventare KPI né stime.
6. Proporre milestone e criteri di accettazione (stato `PROPOSTA`), alternative e criteri di verifica. Non assegnare date, budget, risorse o responsabilità non concordati: valorizzarli solo con una fonte concordata (`planning_source`). Collegare gli investimenti al catalogo investment-simulation-skills senza anticipare importi.
7. Mantenere la roadmap e le iniziative `PROPOSTA` finché non c'è una decisione approvata dall'utente. `DECISIONE_APPROVATA` si usa solo con riferimento alla decisione (`decision_ref`: estremi e data); il silenzio o la mancata obiezione non sono approvazione. Elencare le decisioni pendenti.
8. Fissare l'esito tra `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`. Ogni esito diverso da `COMPLETO` richiede `outcome_reason`; `COMPLETO` è incompatibile con perimetro ignoto ed elementi `MANCANTE`.
9. Eseguire `scripts/validate_roadmap.py` sulla roadmap in JSON prima di consegnarla e riportarne l'esito.

## Output
Roadmap con ID, evidenze, fonte, stato, gap, alternative, criteri di verifica e decisioni pendenti, secondo il [template](references/roadmap-template.md). Esempio sintetico: [example-roadmap.json](references/example-roadmap.json). Casi di prova: [test-cases.md](references/test-cases.md).

## Guardrail
Non inventare livelli, KPI, costi, date, risorse, obblighi o risultati. Nessuna garanzia di esito, nessuna conformità attestata, certificazione, modifica operativa o scelta automatica. Distinguere assessment preliminare e verifica specialistica. Non presupporre un fornitore o una tecnologia: la soluzione segue dalle evidenze, non il contrario.
