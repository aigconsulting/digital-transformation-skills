# Esiti delle prove con agente

## Prima prova cieca sui casi della tabella (2026-12-15)

**Metodo.** Prova cieca su una copia del repo senza `tests/`, `test-cases.md` ed `eval-results.md`: un agente isolato ha ricevuto messaggi utente scritti da un altro agente a partire dalla colonna «Scenario» e ha prodotto scheda JSON e risposta; un giudice le ha confrontate con la colonna «Atteso», con SKILL.md e con il validatore. Una sola esecuzione, un solo modello: prova indicativa. Legenda dei difetti: [S] skill, template o validatore; [A] agente; [M] messaggio; [E] colonna Atteso in contrasto con SKILL.md o con il validatore.

| # | Validatore 1° | Come atteso | Difetti segnalati | Temi | Commit |
|---|---|---|---|---|---|
| 1 | PASS | SÌ | [S]/[E] TCO «su tre anni» senza posto (DA_CONFERMARE); [A] `satisfies_requirements` su tutti i requisiti; [S] Input e passo 4 contraddittori sugli estratti | T1, T3, T8, E | 366c468, 4d115c3, 741bc1a, 7441483 |
| 2 | PASS | SÌ | stesso punto T1 | T1, E | 741bc1a, 7441483 |
| 3 | PASS | SÌ | nessuno | - | - |
| 4 | PASS | SÌ | [S] durate in conflitto (5 e 10 anni) senza campo | T4, E | 4d115c3, 741bc1a |
| 5 | PASS | SÌ | [S]/[E] lacuna senza requisito finita tra i vincoli; [A] «ieri» convertito in data; perimetro null | T9, T10, E | 366c468, 741bc1a, 7cfb89f, e1eb93c |
| 6 | PASS | SÌ | [S]/[E] «tre anni» senza date non entra in `period` | T3, E | 4d115c3, 741bc1a |
| 7 | PASS | SÌ | nessuno | - | - |
| 8 | PASS | SÌ | nessuno | - | - |
| 9 | PASS | SÌ | [S] fatto «usa solo la stampante» in description e reason (accettabile) | - | - |
| 10 | PASS | NO | [S]/[E] TCO «su tre anni» non VERIFICATO, esito PARZIALE invece di COMPLETO; [A] `satisfies_requirements` senza evidenza | T2, T3, T5, T8, E | 366c468, 4d115c3, 741bc1a, 7441483, 8001d90 |
Totale: validatore 10/10 al primo passaggio; come atteso 9/10 (l'unico NO dipende dallo schema).

**Temi applicati.** T1: regola unica nel contratto comune; Input e passi allineati. T2/T5: requisiti, vincoli e criteri sono scelte (anche `DICHIARATO`), TCO e lacune sono fatti (`VERIFICATO`); vincolo `normativo` `IPOTESI` con rinvio allo specialista ammesso in `COMPLETO`. T3: `tco.horizon` (`value`, `unit` anni o mesi) al posto di `period`. T4: `evidence.reported_value`/`reported_unit`; cifre vietate in titoli, descrizioni e fonti. T8: `satisfies_requirements` rinominato in `targets_requirements` (requisiti che l'opzione intende coprire); il nome vecchio è rifiutato. T9: lacune sullo stato attuale `DICHIARATO`/`VERIFICATO` con `related_requirements` vuoto e `resolution` (impediscono `COMPLETO`); date relative non convertite. T10: esempio di confine del perimetro parziale. Atteso corretti per 01, 02, 04, 05, 06, 10 (commit 741bc1a).

**Ri-validazione delle schede della prova** con i validatori corretti (schede non modificate): 5/10 PASS; 01, 02, 06, 07 e 10 falliscono solo per `satisfies_requirements` e passano con la rinomina. La 10, rifatta con `tco.horizon`, potrebbe arrivare a `COMPLETO`. Dettaglio in `REVALIDATION-digital-transformation-skills.md` nella cartella della prova.

**Limiti.** Le regole nuove non sono state riprovate con un agente. Il flag `declared_ref.third_party`, le date relative non convertite e il perimetro parziale restano regole di SKILL.md che il validatore vede solo se la scheda le registra.
