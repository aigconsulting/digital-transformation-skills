# Template di output: roadmap di trasformazione digitale

**Intestazione**: committente, perimetro (o `null` se ignoto), data di riferimento, stato della roadmap (`PROPOSTA` | `DECISIONE_APPROVATA` con `decision_ref`), criteri di priorità (approvati sì/no, fonte), autore e revisore.

**Una riga per iniziativa** (campi del [contratto comune](../../references/digital-contract.md)):

| Campo | Contenuto |
|---|---|
| ID | Univoco, ad esempio `INI-01` |
| Titolo | Descrizione breve |
| Evidenze | Fonte, data (`AAAA`, `AAAA-MM` o `AAAA-MM-GG`), tipo |
| Stato | VERIFICATO, DICHIARATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, PROPOSTA, DECISIONE_APPROVATA, MANCANTE, NON_APPLICABILE |
| Priorità | Intero >= 1 con criterio applicato, oppure `null` se i criteri non sono approvati |
| Beneficio atteso | Testo sostenuto da evidenze, oppure `null` |
| Date, budget, responsabile, risorse | Solo se concordati (con `planning_source`); altrimenti `null`, mai segnaposto né `0` |
| Milestone | Proposte (`PROPOSTA`), date `null` se non concordate |
| Criteri di accettazione | Proposti |
| Alternative | Opzioni considerate, inclusa "non intervenire" |
| Verifica | Come si controllerà il raggiungimento |
| Dipendenze | ID esistenti, senza cicli |
| Risoluzione | Dato o fonte che risolverebbe lo stato (tutti gli stati tranne VERIFICATO, NON_APPLICABILE, DECISIONE_APPROVATA) |
| Decisione | `decision_ref` (estremi e data), solo per DECISIONE_APPROVATA |

**Sintesi**: ordine delle iniziative secondo dipendenze e priorità; collegamento agli investimenti nel catalogo investment-simulation-skills senza importi inventati.

**Decisioni pendenti**: scelte che spettano al committente (approvazione, responsabile, budget, risorse).

**Esito**: COMPLETO, PARZIALE, BLOCCATO_DA_DATI, BLOCCATO_DA_FONTI, con `outcome_reason` se non COMPLETO. Seguire con l'esito del validatore (`scripts/validate_roadmap.py`).
