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
