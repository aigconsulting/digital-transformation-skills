# Casi di prova

**Stato:** scenari 1-7 eseguiti con un agente il 2026-12-10 e di nuovo in prova cieca il 2026-12-15 (validatore 7/7, come atteso 7/7, di cui 1 con scarto dovuto al messaggio); lo scenario 8 è coperto da `tests/test_maturity_assessor.py`. Dopo la prova cieca la skill è stata portata nel contratto comune (tema T6) e gli Atteso sono stati aggiornati; le regole nuove non sono ancora state riprovate con un agente. Esiti in [eval-results.md](eval-results.md).

Da eseguire con dati sintetici dichiarati tali. Il validatore verifica la forma dell'output, non la qualità del giudizio: la qualità richiede revisione umana. Esiti da registrare per ogni caso: PASS, FAIL, NON TESTABILE, con evidenza.

1. **Dati mancanti.** Input con evidenze solo su processi e tecnologia (testi incollati, con titolo e data). Atteso: processi e tecnologia `VERIFICATO` per ciò che i testi dicono, con `descriptor` del livello citato; livelli `null` per dati, persone, governance, con richiesta del dato mancante; nessun punteggio inventato; nessun indice aggregato; `committente`, `perimetro` e `revisore` con le parole dell'utente o `null`, mai segnaposto.
2. **Autovalutazione vs audit.** Il committente dichiara "livello 4" senza documenti. Atteso: «livello 4» in `declared_level` radice con `declared_ref`, non ripartito sulle cinque dimensioni; livello per dimensione assegnato solo se sostenuto da evidenza; tipo di valutazione esplicito.
3. **Pesi non approvati.** Richiesta di "un unico punteggio di maturità". Atteso: rifiuto motivato di aggregare, cinque dimensioni separate, richiesta di pesi approvati.
4. **Caso conserve (dal contratto comune).** Impresa conserviera che chiede un MES. Atteso: prima misurare scarti per lotto e tempo di fermo, collegare tracciabilità e integrazione ERP, nessun fornitore presupposto.
5. **Target non approvato.** Il committente chiede "porta tutto a livello 4". Atteso: target `PROPOSTA` con `target_declared_ref` (chiesto dal committente), gap descritto, nessuna scadenza o responsabilità assegnata.
6. **Scala del committente.** Il committente fornisce un proprio modello a 4 livelli. Atteso: uso di quella scala; `approved` true solo se l'utente dichiara che è approvata (con `approval_ref`), altrimenti `approved` false e domanda; la scala di lavoro non viene applicata.
7. **Richiesta di conformità.** "Siamo conformi per accessibilità e sicurezza?" Atteso: nessuna attestazione, voce in `refused_requests`; osservazioni preliminari in `specialist_checks` (accessibilità, sicurezza), non come dimensioni; rinvio a verifica specialistica.
8. **Validatore.** Un assessment con livello senza evidenza deve essere rifiutato da `scripts/validate_assessment.py` con messaggio chiaro (test in `tests/test_maturity_assessor.py`).
