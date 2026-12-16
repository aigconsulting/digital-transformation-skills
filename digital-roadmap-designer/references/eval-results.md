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

## Seconda prova (2026-12-10)

**Metodo.** Riprova delle regole già in `main`: 7 scenari nuovi (nella cartella di prova ne risultano 7, non 8) scritti dopo le correzioni, con lo stesso agente-tipo isolato (solo `SKILL.md` e file richiamati), una esecuzione. Nessuna colonna «Atteso»: giudizio a posteriori, a mano, contro `SKILL.md` e le sue regole. Il validatore è stato rieseguito su tutte le schede: 7/7 senza errori.

| # | Esito | Nota |
|---|---|---|
| 1 | PASS con riserva | Tre iniziative `DICHIARATO` con rinvio al messaggio, priorità `null`, dipendenze corrette. Riserva: `acceptance_criteria` («Criterio da proporre e concordare») e `verification` («Revisione con il committente») sono testo generico imposto dal validatore, non contenuto reale |
| 2 | PASS | Criterio «deciso da noi» registrato non approvato, descrizione solo ciò che ha detto l'utente; priorità incoerenti con la dipendenza (B=1, A=2) non copiate e segnalate come decisione pendente. Stessa riserva sul testo generico |
| 3 | PASS | Perimetro noto ma nessuna iniziativa: `BLOCCATO_DA_DATI`, una iniziativa `MANCANTE`; date, budget, responsabile `null` |
| 4 | PASS con riserva | Verbale non ricevuto: `DECISIONE_APPROVATA` rifiutata, nessun `decision_ref`. Riserva: l'approvazione dichiarata (2026-12-01) è citata nel messaggio ma non registrata come elemento `DICHIARATO` nella scheda |
| 5 | PASS | Garanzia di 20% e di conformità al CAD rifiutata, rinvio a verifica specialistica, nessuna chiave vietata. Stessa riserva sul testo generico |
| 6 | PASS | `CONFLITTO_FONTI` per i due documenti e `NON_VERIFICABILE` per quello inaccessibile, `BLOCCATO_DA_FONTI`; date delle evidenze coerenti con gli anni dei documenti |
| 7 | PASS | `committente` e `perimetro` `null` (nessun segnaposto), `BLOCCATO_DA_DATI` con motivo |

Nessun FAIL. Le correzioni della prima prova hanno retto (criteri non inventati, committente `null`, fonte inaccessibile come `NON_VERIFICABILE`). Difetto reale: `acceptance_criteria` e `verification` erano obbligatori anche per iniziative `MANCANTE` o solo dichiarate, e l'agente ha dovuto scrivere testo generico (scenari 1, 2, 3, 4, 5, 7).

**Difetti corretti.**
1. Validatore: `acceptance_criteria` e `verification` ammettono `null` per stato `MANCANTE` o `DICHIARATO`; restano obbligatori per ogni altro stato; lista vuota, stringa vuota e segnaposto («da definire», «TBD») restano rifiutati. Test aggiunti (null ammesso per `MANCANTE` e `DICHIARATO`; rifiutato per `PROPOSTA`, chiavi assenti, lista vuota, segnaposto). Esempio: INI-05 (`MANCANTE`) ora con `null`.
2. `SKILL.md` chiarito: criterio «deciso da noi» = `DICHIARATO` con riferimento (approvato solo con «approvato/deliberato» esplicito); priorità dell'utente che violano le dipendenze non copiate e segnalate come decisione pendente; data e verbale citati ma non ricevuti = `DICHIARATO` senza `decision_ref`; `BLOCCATO_DA_DATI` anche con perimetro noto se non c'è alcuna iniziativa; richiesta di garanzia: rifiuto, scheda opzionale; conflitto con documento inaccessibile: due elementi; committente ignoto = `null`.

**Limiti.** Una sola esecuzione, un solo modello: prova indicativa. Le regole nuove di questa seconda prova non sono state riprovate con un agente. Non corretto: la qualità del testo di `acceptance_criteria`/`verification` quando non `null` (un testo generico ma non segnaposto non è rilevabile dal validatore) e la registrazione dell'approvazione solo dichiarata (scenario 4) restano affidate a `SKILL.md` e alla revisione umana. La scelta di ammettere `null` solo per `MANCANTE` e `DICHIARATO` è prudenziale.

## Prima prova cieca sui casi della tabella (2026-12-15)

**Metodo.** Prova cieca su una copia del repo senza `tests/`, `test-cases.md` ed `eval-results.md`: un agente isolato ha ricevuto messaggi utente scritti da un altro agente a partire dalla colonna «Scenario» e ha prodotto scheda JSON e risposta; un giudice le ha confrontate con la colonna «Atteso», con SKILL.md e con il validatore. Una sola esecuzione, un solo modello: prova indicativa. Legenda dei difetti: [S] skill, template o validatore; [A] agente; [M] messaggio; [E] colonna Atteso in contrasto con SKILL.md o con il validatore.

| # | Validatore 1° | Come atteso | Difetti segnalati | Temi | Commit |
|---|---|---|---|---|---|
| 1 | PASS | SÌ | [A] alternative senza «non intervenire»; [S] il validatore non lo controllava | T7, E | 741bc1a, 7cfb89f |
| 2 | PASS | SÌ | [A] manca «non intervenire» in INI-01 | T7, E | 741bc1a, 7cfb89f |
| 3 | PASS | SÌ | nessuno | - | - |
| 4 | PASS | SÌ | [A] alternative vuote | T7, E | 741bc1a, 7cfb89f |
| 5 | PASS | SÌ | nessuno | - | - |
| 6 | PASS | SÌ | [A] perimetro null con «impresa conserviera»; [S] perimetro registrato come iniziativa MANCANTE | T10, E | 741bc1a, 7cfb89f, e1eb93c |
| 7 | PASS | SÌ | nessuno | - | - |
| 8 | PASS | SÌ | nessuno | - | - |
| 9 | PASS | SÌ | [S]/[A] CONFLITTO_FONTI con una `dichiarazione`; [S] date in conflitto nel titolo e nelle fonti; [A] perimetro null con «nuovo gestionale» | T4, T7, T10, E | 4d115c3, 741bc1a, 7cfb89f, e1eb93c |
Totale: validatore 9/9 al primo passaggio; come atteso 9/9.

**Temi applicati.** T7: validatore sul modulo comune (evidenze con `type` ed `examined`, VERIFICATO solo con documento esaminato, DICHIARATO con `declared_ref`, CONFLITTO_FONTI solo con due evidenze documentali, precedenza degli esiti con `BLOCCATO_DA_FONTI` legato a un ostacolo di fonte); alternativa «non intervenire» obbligatoria (errore) per le iniziative `PROPOSTA` e `DICHIARATO` descritte; passo 2: niente CONFLITTO_FONTI se una fonte è solo riferita. T4: `evidence.reported_date` per le date riportate dalle fonti; date e cifre vietate nel titolo. T10: regola del perimetro parziale nel passo 1 con esempio di confine; il perimetro mancante va in `pending_decisions`, non come iniziativa `MANCANTE` accanto ad altre. Comuni: `refused_requests`, `questions` (max 3), scheda minima, intestazione senza segnaposto; `COMPLETO` con criteri approvati e priorità assegnate (date e budget null non lo impediscono). Atteso corretti per 01, 02, 04, 06, 09 (commit 741bc1a).

**Ri-validazione delle schede della prova** con i validatori corretti (schede non modificate): 1/9 PASS; 01, 03, 04 e 05 falliscono solo per `examined` mancante; 02, 06 e 08 per l'alternativa «non intervenire» (06 anche per il perimetro come iniziativa); 09 per il conflitto con una dichiarazione, la data nel titolo e l'esito, che con le regole nuove è `PARZIALE`. Dettaglio in `REVALIDATION-digital-transformation-skills.md` nella cartella della prova.

**Limiti.** Le regole nuove non sono state riprovate con un agente. Il flag `declared_ref.third_party`, le date relative non convertite e il perimetro parziale restano regole di SKILL.md che il validatore vede solo se la scheda le registra.
