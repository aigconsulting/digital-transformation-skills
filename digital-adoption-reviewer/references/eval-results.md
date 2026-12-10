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
3. Scritte in SKILL: perimetro parziale, `examined` false ammesso nel conflitto, data di `declared_ref`, estratto incollato, base zero e unità diverse, rifiuto di causalità e garanzie, nessuna azione senza barriere.

**Scelte da confermare:** perimetro parziale = testo con solo ciò che è stato detto, mai `COMPLETO`; con perimetro null e conflitto vale `BLOCCATO_DA_DATI`; anno non detto non presunto (`period` null); `declared_ref.date` = data del messaggio in chat.

**Limiti.** Le regole nuove non sono state riprovate con un agente. Non applicate dal validatore (affidate alla SKILL): perimetro parziale mai `COMPLETO`, priorità `BLOCCATO_DA_DATI` con perimetro null, anno non presunto, data di `declared_ref`. I 10 casi di `test-cases.md` non sono stati eseguiti.
