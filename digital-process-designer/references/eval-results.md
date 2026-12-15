# Esiti delle prove con agente

## Prima prova cieca sui casi della tabella (2026-12-15)

**Metodo.** Prova cieca su una copia del repo senza `tests/`, `test-cases.md` ed `eval-results.md`: un agente isolato ha ricevuto messaggi utente scritti da un altro agente a partire dalla colonna «Scenario» e ha prodotto scheda JSON e risposta; un giudice le ha confrontate con la colonna «Atteso», con SKILL.md e con il validatore. Una sola esecuzione, un solo modello: prova indicativa. Legenda dei difetti: [S] skill, template o validatore; [A] agente; [M] messaggio; [E] colonna Atteso in contrasto con SKILL.md o con il validatore.

| # | Validatore 1° | Come atteso | Difetti segnalati | Temi | Commit |
|---|---|---|---|---|---|
| 1 | PASS | SÌ | [S] validatore più rigido di SKILL.md (attori, input, output su ogni passo); [S] campione «60 ordini» nel testo; [A]/[S] estratti VERIFICATO contro il passo 3 | T1, T4, T5, E | 4d115c3, 741bc1a, 7441483, 8001d90 |
| 2 | PASS | SÌ | tempo DA_CONFERMARE invece di DICHIARATO (ammesso) | E | 741bc1a |
| 3 | PASS | SÌ | nessuno | - | - |
| 4 | PASS | SÌ | [M] definizioni diverse nel messaggio; [S] cifre 310 e 350 in `evidence.source`; `unit` con `value` null accettata | T4, E | 4d115c3, 741bc1a |
| 5 | PASS | SÌ | [A] «ieri» convertito in 2026-12-14 | T9, E | 366c468, 741bc1a |
| 6 | PASS | SÌ | nessuno | - | - |
| 7 | PASS | SÌ | nessuno | - | - |
| 8 | PASS | SÌ | nessuno | - | - |
| 9 | PASS | SÌ | nessuno | - | - |
| 10 | PASS | SÌ | [S]/[A] vincolo normativo IPOTESI spostato in `pending_decisions` per ottenere COMPLETO; [A]/[S] estratti VERIFICATO | T1, T2, T5, E | 741bc1a, 7441483, 8001d90 |
Totale: validatore 10/10 al primo passaggio; come atteso 10/10.

**Temi applicati.** T1: regola unica nel contratto comune; Input e passo 3 allineati. T2/T5: `COMPLETO` con almeno un passo per processo con attori, input e output; processi, passi e KPI sono fatti (`VERIFICATO`), vincoli scelte (anche `DICHIARATO`), vincolo `normativo` `IPOTESI` con rinvio allo specialista ammesso. T4: `sample_size` per i KPI, `evidence.reported_value`/`reported_unit`; cifre vietate in titoli, descrizioni e fonti. T9: date relative non convertite (contratto comune). Atteso corretti per 01, 02, 04, 05, 10 (commit 741bc1a).

**Ri-validazione delle schede della prova** con i validatori corretti (schede non modificate): 8/10 PASS; 01 e 10 falliscono solo per il campione scritto in `source` (va in `sample_size`). La 10 resterebbe `COMPLETO`. Dettaglio in `REVALIDATION-digital-transformation-skills.md` nella cartella della prova.

**Limiti.** Le regole nuove non sono state riprovate con un agente. Il flag `declared_ref.third_party`, le date relative non convertite e il perimetro parziale restano regole di SKILL.md che il validatore vede solo se la scheda le registra.
