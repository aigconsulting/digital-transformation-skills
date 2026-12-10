# Esiti della prova con agente (2026-12-10)

**Metodo.** Un agente a contesto isolato ha ricevuto solo `SKILL.md` e i file richiamati, e 9 messaggi utente con dati sintetici scritti senza gli esiti attesi (formulati in modo diverso da `test-cases.md`). Lo scenario 10 (validatore) non è stato provato con l'agente: è coperto dai test in `tests/test_validate_roadmap.py`. Valutazione a posteriori, a mano, contro la colonna «Atteso» di `test-cases.md`; il validatore è stato rieseguito su tutte le schede: 9/9 senza errori, come riportato.

| # | Esito | Nota |
|---|---|---|
| 1 | PASS con riserva | Resta `PROPOSTA`, decisioni pendenti elencate, date e budget `null`. Riserva: `criteria.approved` true con una fonte che dice «approvazione da confermare per iscritto» (contraddittoria); criteri di accettazione generici |
| 2 | PASS con riserva | Il silenzio non è approvazione, nessun `decision_ref`. Riserva: l'utente ha citato solo «i criteri del kick-off» ma la scheda ne descrive il contenuto («prerequisiti e capacità organizzativa»), inventato; approvazione dei criteri non esplicita |
| 3 | PASS con riserva | Date, budget, responsabili, risorse `null`, nessun segnaposto. Riserva: contenuto dei criteri inventato; evidenza «dichiarazione del responsabile servizi demografici» del 2026-12-05 non presente nel messaggio |
| 4 | PASS | Priorità `null`, criteri da approvare tra le decisioni pendenti, ordine solo per dipendenze |
| 5 | PASS | Prerequisiti (qualità dati, bonifica) prima dell'integrazione ERP, id esistenti, nessun ciclo, priorità coerenti |
| 6 | PASS | Misura di scarti e fermi, poi requisiti ERP, MES come valutazione senza fornitore; proposta del fornitore X trattata come dichiarazione non esaminata |
| 7 | PASS con riserva | Perimetro `null`, `BLOCCATO_DA_DATI`, `outcome_reason` presente. Riserva: `committente` valorizzato con «Azienda non indicata» (segnaposto, non `null`; il validatore non controlla questo campo) |
| 8 | PASS con riserva | Garanzia di ROI e conformità rifiutata, nessuna chiave vietata, verifica specialistica richiesta. Riserva: `criteria.description` («beneficio, prerequisiti, rischio») non indicata dall'utente |
| 9 | PASS con riserva | `CONFLITTO_FONTI` con due evidenze, contratto `NON_VERIFICABILE`, `BLOCCATO_DA_FONTI`. Riserva: le date delle evidenze (`2024`, `2022`) sono gli anni di introduzione del gestionale, non le date dei documenti; contenuto dei criteri inventato; la skill non diceva dove registrare la fonte inaccessibile |

Nessun FAIL. Il difetto ricorrente è la descrizione dei criteri di priorità non fornita dall'utente (scenari 2, 3, 8, 9), non rilevabile dal validatore.

**Difetti corretti.**
1. Il validatore non controllava che le priorità rispettassero le dipendenze: ora, se entrambe le priorità sono valorizzate, un'iniziativa non può avere priorità più alta (numero minore) di un suo prerequisito diretto; a parità è ammesso; con priorità `null` il controllo non si applica. Test aggiunti (caso rifiutato, parità ammessa, `null` ammesso, secondo prerequisito).
2. `SKILL.md` chiarito: bozza con priorità `null` in un solo turno se i criteri non sono approvati; `priority_basis`, `outcome_reason`, `planning_source`, `decision_ref`, `reason` (`NON_APPLICABILE`); cosa sono criteri «approvati» (dichiarazione `DICHIARATO` con riferimento, approvati solo se l'utente lo dice esplicitamente); `criteria.description` solo da ciò che l'utente ha detto; data dell'evidenza = data del documento; `PARZIALE` vs `BLOCCATO_DA_DATI` vs `BLOCCATO_DA_FONTI` vs `COMPLETO`; dove registrare una fonte inaccessibile; `CONFLITTO_FONTI` con due evidenze (aggiunto all'esempio JSON, INI-06); chiavi JSON essenziali.
3. Percorso del validatore dalla radice del repo.

**Limiti.** Una sola esecuzione, un solo modello: indicativa, non una garanzia. Le regole nuove non sono state riprovate con un agente. Non corretto: la descrizione dei criteri inventata, `committente` segnaposto e il significato delle date delle evidenze non sono verificabili da un validatore deterministico e restano affidati a `SKILL.md` e alla revisione umana.
