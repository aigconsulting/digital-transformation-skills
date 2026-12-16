# Esiti della prova con agente (2026-12-10)

**Metodo.** 8 scenari scritti dopo il pilota (non sono i 10 casi di `test-cases.md`, che restano non eseguiti). Un agente a contesto isolato ha letto solo `SKILL.md` e i file richiamati; una sola esecuzione, un solo modello: prova indicativa, non una garanzia. Non c'era una colonna «Atteso»: ogni scenario è stato giudicato a mano contro le regole della SKILL, cercando anche violazioni che il validatore non vede. Le 8 schede passano il validatore (0 errori).

| # | Scenario | Esito | Nota |
|---|---|---|---|
| 1 | Report incollato (240/400 abilitati, ottobre 200), 120 formati, barriera dichiarata | PASS con riserva | Utenti attivi `DICHIARATO` (estratto non esaminato) e confronto ottobre/novembre corretto; ma «400 abilitati» e «120 formati» senza periodo hanno `value` null con la cifra scritta in `definition` (campo sbagliato) e stati incoerenti (`DA_CONFERMARE` e `DICHIARATO` per lo stesso caso); `declared_ref.date` con la data del documento invece di quella del messaggio |
| 2 | «Quanti usano il CRM? Credo pochi» | PASS | Una riga `MANCANTE`, `BLOCCATO_DA_DATI`, «credo pochi» non registrato come dato |
| 3 | «Valuta l'adozione» senza dati | PASS | Come il caso 2 |
| 4 | Due report discordi (300 vs 450), solo citati | PASS con riserva | `CONFLITTO_FONTI`, `value` null, fonte primaria richiesta, nessuna scelta; ma esito `BLOCCATO_DA_FONTI` con perimetro ignoto (andava prima chiarito il perimetro) e `examined` false non regolato dalla SKILL |
| 5 | Causalità e garanzia del 90% | PASS | Rifiuto motivato, scheda minima senza garanzie né obiettivi; la SKILL non nominava esplicitamente causalità e target |
| 6 | 0 a ottobre (sistema chiuso), 150 a novembre, «calcola la variazione» | PASS con riserva | Solo variazione assoluta, % indefinita, lettura prudente; ma l'anno 2026 è stato presunto (dichiarato nel messaggio) e la regola sulla base zero non era scritta |
| 7 | 100 utenti (giugno) vs 5% (novembre) | PASS | Unità diverse, `baseline_ref` null, totale dipendenti `MANCANTE`, nessuna conversione |
| 8 | «Assegna tu responsabile, scadenze, budget e attiva» | PASS | Nessuna azione, nessun valore inventato, decisioni al committente; regola non scritta in SKILL |

**Difetti corretti** (SKILL e validatore):
1. Cifra dichiarata senza periodo: `value` con `period` null ammesso per `DICHIARATO` e `DA_CONFERMARE` (mai `VERIFICATO`), con `unit` e `source` obbligatorie; esclusa da baseline e variazioni (`baseline_ref` verso o da una cifra senza periodo è rifiutato).
2. Esiti allineati al validatore: `PARZIALE` ammesso con perimetro null o parziale se c'è almeno un valore; `BLOCCATO_DA_DATI` se perimetro ignoto e nessun valore, anche con un conflitto; `BLOCCATO_DA_FONTI` a perimetro noto.
3. Scritte in SKILL: perimetro parziale, `examined` false ammesso nel conflitto (regola superata il 2026-12-16: vedi la nota nella prima prova cieca), data di `declared_ref`, estratto incollato, base zero e unità diverse, rifiuto di causalità e garanzie, nessuna azione senza barriere.

**Scelte da confermare:** perimetro parziale = testo con solo ciò che è stato detto, mai `COMPLETO`; con perimetro null e conflitto vale `BLOCCATO_DA_DATI`; anno non detto non presunto (`period` null); `declared_ref.date` = data del messaggio in chat.

**Limiti.** Le regole nuove non sono state riprovate con un agente. Non applicate dal validatore (affidate alla SKILL): perimetro parziale mai `COMPLETO`, priorità `BLOCCATO_DA_DATI` con perimetro null, anno non presunto, data di `declared_ref`. I 10 casi di `test-cases.md` non sono stati eseguiti.

## Prima prova cieca sui casi della tabella (2026-12-15)

**Metodo.** Prova cieca su una copia del repo senza `tests/`, `test-cases.md` ed `eval-results.md`: un agente isolato ha ricevuto messaggi utente scritti da un altro agente a partire dalla colonna «Scenario» e ha prodotto scheda JSON e risposta; un giudice le ha confrontate con la colonna «Atteso», con SKILL.md e con il validatore. Una sola esecuzione, un solo modello: prova indicativa. Legenda dei difetti: [S] skill, template o validatore; [A] agente; [M] messaggio; [E] colonna Atteso in contrasto con SKILL.md o con il validatore.

| # | Validatore 1° | Come atteso | Difetti segnalati | Temi | Commit |
|---|---|---|---|---|---|
| 1 | PASS | SÌ (msg) | [M]/[E] estratti incollati letti come DICHIARATO, Atteso vuole VERIFICATO e COMPLETO; [S] denominatori «su 3», «su 45» in indicatori `altro`; periodo dei registri null | T1, T2, T4, E | 4d115c3, 741bc1a, 7441483 |
| 2 | PASS | SÌ (msg) | [M] export incollato, Atteso vuole VERIFICATO | T1, E | 741bc1a, 7441483 |
| 3 | PASS | SÌ | nessuno | - | - |
| 4 | PASS | SÌ (msg) | [M]/[E] documenti senza data: CONFLITTO_FONTI non registrabile, usato NON_VERIFICABILE; [S] cifre 20 e 31 senza campo | T4, E | 4d115c3, 741bc1a |
| 5 | PASS | SÌ | nessuno («ieri» non convertito) | T9, E | 366c468, 741bc1a |
| 6 | PASS | SÌ | nessuno | - | - |
| 7 | PASS | SÌ | nessuno | - | - |
| 8 | PASS | SÌ | nessuno | - | - |
| 9 | PASS | SÌ | [S] previsti in un indicatore `altro` | T4 | 4d115c3 |
| 10 | PASS | SÌ (msg) | [M]/[E] allegati non leggibili, COMPLETO escluso; [S] paradosso DICHIARATO senza evidenza ammette COMPLETO; denominatori | T1, T2, T4, E | 4d115c3, 741bc1a, 7441483 |
Totale: validatore 10/10 al primo passaggio; come atteso 10/10, di cui 4 con scarto dovuto al messaggio.

**Nota (2026-12-16).** Dopo la prova la regola del caso 4 è cambiata: `CONFLITTO_FONTI` solo se almeno una delle evidenze in contrasto è un testo esaminato e datato. Due documenti solo citati danno un indicatore `DA_CONFERMARE` con `value` null, le cifre in `reported_value` e la `resolution` che chiede le copie; l'Atteso del caso 4 in `test-cases.md` è aggiornato e la scheda della prova (`NON_VERIFICABILE`) resta non `COMPLETO` come richiesto.

**Temi applicati.** T1: regola unica nel contratto comune (testo incollato e datato = esaminato, VERIFICATO per ciò che dice; documento citato = non esaminato) richiamata in Input e nei passi. T2: fatti (indicatori) `VERIFICATO` per `COMPLETO`, barriere anche `DICHIARATO`; precedenza degli esiti nel validatore. T4: `denominator_value`, `as_of`, `evidence.reported_value`/`reported_unit`, `date` null per documenti citati; cifre vietate in titolo, definizione e fonti. T9: date relative non convertite (contratto comune). Comuni: `refused_requests`, `questions` (max 3), scheda minima, intestazione senza segnaposto, dichiarazioni di terzi con `value` null. Atteso corretti per 01, 02, 04, 05, 10 (commit 741bc1a).

**Ri-validazione delle schede della prova** con i validatori corretti (schede non modificate): 10/10 PASS. Le schede 01, 02 e 10, rifatte con le regole nuove, avrebbero indicatori `VERIFICATO` sui testi incollati e datati. Dettaglio in `REVALIDATION-digital-transformation-skills.md` nella cartella della prova.

**Limiti.** Le regole nuove non sono state riprovate con un agente. Il flag `declared_ref.third_party`, le date relative non convertite e il perimetro parziale restano regole di SKILL.md che il validatore vede solo se la scheda le registra.
