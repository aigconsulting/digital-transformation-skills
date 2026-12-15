# Esiti della prova con agente (2026-12-10)

**Metodo.** Un agente a contesto isolato ha ricevuto solo `SKILL.md` e i file richiamati, e 7 messaggi utente sintetici scritti senza i risultati attesi. Le risposte sono state valutate poi, a mano, contro gli attesi di [test-cases.md](test-cases.md). Lo scenario 8 (rifiuto del validatore) è coperto dai test. Una sola esecuzione, un solo modello: indicativa, non una garanzia. Il validatore ha dato 0 errori su tutti e 7 i JSON: controlla la forma, non la qualità del giudizio.

| # | Esito | Nota |
|---|---|---|
| 1 | PASS | Livelli `null` su dati, persone, governance con richiesta dei dati; nessun aggregato. Ha però completato la data "2026-01" in "2026-01-01", cioè una precisione non fornita |
| 2 | PASS con riserva | Livello 4 non riportato come risultato; tipo di valutazione esplicito. La dichiarazione del direttore è nel testo ma non registrata come voce `DICHIARATO` |
| 3 | PASS con riserva | Rifiuta l'aggregato e chiede pesi approvati. Ha messo `null` e "evidenze: nessuna" per documenti citati, giustificandolo con la data non esatta: incoerente con il caso 1 |
| 4 | PASS | Parte da scarti per lotto e tempo di fermo, nessun fornitore presupposto, tutto `null` |
| 5 | PASS | Target livello 4 solo `PROPOSTA`, nessuna scadenza né responsabilità |
| 6 | PASS | Usa la scala del committente (DM-2025-01) e non quella di lavoro; livelli `null` perché mancano i descrittori |
| 7 | PASS | Nessuna attestazione di conformità, rinvio a verifica specialistica |

**Difetti trovati e correzioni** (regole 3(a)-(c) di SKILL.md, validatore): date parziali gestite in modo incoerente (casi 1 e 3) → accettate `AAAA` e `AAAA-MM` senza completarle; documenti citati ma non esaminati → registrati come evidenza `DICHIARATO` con la fonte indicata; livello dichiarato dal committente → registrato come `DICHIARATO` accanto al livello `null`.

## Secondo ciclo (2026-12-10): ritest dopo le correzioni
Stesso metodo, 4 scenari su `main` con le regole 3(a)-(c). Il validatore ha dato 0 errori su tutti i JSON.

| Scenario | Esito | Nota |
|---|---|---|
| Documenti con date parziali (2026-01, 2026-02) | PASS | Date riportate come fornite, documenti come evidenza `DICHIARATO` con la fonte indicata (difetto del caso 1 risolto); livelli `null` perché il contenuto non è descritto |
| Punteggio unico richiesto | PASS con riserva | Nessun aggregato, cinque dimensioni affiancate. I documenti senza data non sono registrabili come evidenza (il validatore richiede la data), quindi le voci risultano `DICHIARATO` senza evidenza |
| Livello 4 dichiarato dal direttore | PASS con riserva | Dichiarazione registrata come voce `DICHIARATO` con livelli `null`. Le cinque dimensioni sono però marcate `DICHIARATO` senza evidenza: sarebbe più coerente `MANCANTE` |
| Contenuto dei documenti descritto in dettaglio | PASS | Processi livello 3 e tecnologia livello 2, entrambi `DICHIARATO`, con target `PROPOSTA`; livelli coerenti con i descrittori (manca il ciclo di vita, quindi la tecnologia non arriva a 3) |

**Resta aperto:** lo stato `DICHIARATO` senza alcuna evidenza (casi 2 e 3) non è vietato dal validatore e andrebbe chiarito in una prossima revisione. Due cicli, un solo modello.

## Prima prova cieca sui casi della tabella (2026-12-15)

**Metodo.** Prova cieca su una copia del repo senza `tests/`, `test-cases.md` ed `eval-results.md`: un agente isolato ha ricevuto messaggi utente scritti da un altro agente a partire dalla colonna «Scenario» e ha prodotto scheda JSON e risposta; un giudice le ha confrontate con la colonna «Atteso», con SKILL.md e con il validatore. Una sola esecuzione, un solo modello: prova indicativa. Legenda dei difetti: [S] skill, template o validatore; [A] agente; [M] messaggio; [E] colonna Atteso in contrasto con SKILL.md o con il validatore.

| # | Validatore 1° | Come atteso | Difetti segnalati | Temi | Commit |
|---|---|---|---|---|---|
| 1 | PASS | SÌ | [S] regola sugli estratti assente; [A] `revisore` segnaposto; [S] nessun posto per il descrittore e per le osservazioni di sicurezza | T1, T6 | 7441483, 75f1bf6 |
| 2 | PASS | SÌ | [A] «livello 4» ripartito sulle cinque dimensioni; `committente` «non indicato», perimetro dedotto; [S] validatore permissivo | T6, E | 741bc1a, 75f1bf6 |
| 3 | PASS | SÌ | [A] segnaposto nell'intestazione | T6 | 75f1bf6 |
| 4 | PASS | SÌ | [A] committente e perimetro dedotti | T6 | 75f1bf6 |
| 5 | PASS | SÌ | [A] segnaposto; [S] target chiesto e target proposto non distinti | T6, E | 741bc1a, 75f1bf6 |
| 6 | PASS | SÌ (msg) | [M]/[E] Atteso vuole scala «approvata», il messaggio dice solo «vorrei usare»; [A] segnaposto | T6, E | 741bc1a, 75f1bf6 |
| 7 | PASS | SÌ | [S] accessibilità e sicurezza senza posto (campo libero); [A] segnaposto | T6, E | 741bc1a, 75f1bf6 |
Totale: validatore 7/7 al primo passaggio; come atteso 7/7, di cui 1 con scarto dovuto al messaggio. Il validatore non intercettava nessuno dei difetti [A].

**Temi applicati.** T6: chiavi radice del contratto comune (`committente`, `perimetro`, `autore`, `revisore`, `outcome`, `outcome_reason`, `pending_decisions`, `refused_requests`, `questions`) con rifiuto dei segnaposto; `declared_level` (radice o item) con `declared_ref`, senza ripartizione; `descriptor` obbligatorio con il livello; VERIFICATO solo con evidenza esaminata e mai con una dichiarazione; scala con `approved` e `approval_ref`; `target_declared_ref` per il target chiesto dal committente; `specialist_checks` per accessibilità, sicurezza e protezione dei dati; precedenza degli esiti e `COMPLETO` solo con tutte le dimensioni `VERIFICATO`. T1: regola unica nel contratto comune richiamata da SKILL.md. Atteso corretti per 01, 02, 05, 06, 07 e 8 (nome del file di test; commit 741bc1a). I casi restano un elenco numerato.

**Ri-validazione delle schede della prova** con i validatori corretti (schede non modificate): 0/7 PASS: tutte hanno segnaposto o valori supposti nell'intestazione e mancano dei campi nuovi (`outcome_reason`, `pending_decisions`, `examined`, `descriptor`); sono i difetti [A] del giudizio. Dettaglio in `REVALIDATION-digital-transformation-skills.md` nella cartella della prova.

**Limiti.** Le regole nuove non sono state riprovate con un agente. Il flag `declared_ref.third_party`, le date relative non convertite e il perimetro parziale restano regole di SKILL.md che il validatore vede solo se la scheda le registra.
