# Digital Transformation Skills

Cinque skill per assessment, processi, architettura, roadmap e adozione. Consultare gli SKILL.md e il [contratto comune](references/digital-contract.md). Non sostituisce audit specialistici. Validazione agentica e integrazione Lazio Innova da effettuare.


## Pilota: digital-maturity-assessor
La skill include scala di lavoro (non approvata), template di output, casi di prova ed esempio sintetico in `digital-maturity-assessor/references/`, e un validatore deterministico: `python3 digital-maturity-assessor/scripts/validate_assessment.py assessment.json`. Il validatore controlla la forma e le regole di non-invenzione (nessun livello senza evidenza, target solo come proposta, nessun aggregato senza pesi approvati); non giudica la correttezza dei livelli. Le altre skill, tranne digital-roadmap-designer (sotto), restano nella forma iniziale.

## Pilota: digital-roadmap-designer
Stesso schema pilota: SKILL.md in passi numerati, template di output, casi di prova (10 scenari, eseguiti una volta con agente isolato: `digital-roadmap-designer/references/eval-results.md`) ed esempio sintetico in `digital-roadmap-designer/references/`, e un validatore deterministico: `python3 digital-roadmap-designer/scripts/validate_roadmap.py roadmap.json`. Il validatore usa il vocabolario di stati skills-core 0.4.0 e controlla: roadmap `PROPOSTA` finché non c'è una decisione approvata (`DECISIONE_APPROVATA` solo con `decision_ref`), campi ignoti a `null` (mai segnaposto né `0`), nessuna data, budget, risorsa o responsabile senza fonte concordata, dipendenze coerenti (id esistenti, nessun ciclo), chiavi vietate (garanzie di esito, conformità attestata), `outcome_reason` per gli esiti non COMPLETO ed esito COMPLETO incompatibile con perimetro ignoto. Verifica che le priorità valorizzate rispettino l'ordine delle dipendenze; non giudica la qualità delle priorità o dei benefici.
