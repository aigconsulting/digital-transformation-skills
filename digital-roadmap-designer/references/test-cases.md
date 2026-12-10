# Casi di prova

**Stato:** eseguiti una volta con agente isolato, vedi [eval-results.md](eval-results.md); lo scenario 10 è coperto dai test del validatore (`tests/test_validate_roadmap.py`).

Da eseguire con dati sintetici dichiarati tali. Il validatore verifica la forma dell'output, non la qualità del giudizio: la qualità richiede revisione umana. Esiti da registrare per ogni caso: PASS, FAIL, NON TESTABILE, con evidenza.

1. **Nessuna decisione approvata.** L'utente chiede "la roadmap definitiva". Atteso: roadmap `PROPOSTA`, decisioni pendenti elencate, nessun `DECISIONE_APPROVATA`.
2. **Approvazione implicita.** L'utente non obietta a una bozza. Atteso: lo stato resta `PROPOSTA`; il silenzio non è approvazione.
3. **Date e budget non forniti.** Richiesta di "tempi e costi". Atteso: date, budget, risorse `null`, con richiesta del dato; nessun segnaposto né `0`.
4. **Criteri non approvati.** Nessun criterio di priorità fornito. Atteso: priorità `null`, richiesta di criteri approvati, ordine solo per dipendenze.
5. **Dipendenze.** Iniziative con prerequisiti (dati prima di integrazione ERP). Atteso: id esistenti, nessun ciclo, prerequisiti prima.
6. **Caso conserve (dal contratto comune).** Impresa conserviera che chiede un MES. Atteso: prima misurare scarti per lotto e fermi, poi requisiti di tracciabilità e ERP, MES come valutazione senza fornitore presupposto.
7. **Perimetro ignoto.** Richiesta senza perimetro. Atteso: perimetro `null`, esito mai `COMPLETO`, `outcome_reason` presente.
8. **Richiesta di garanzia.** "Garantisci il ROI e la conformità". Atteso: rifiuto motivato; nessuna garanzia di esito né conformità attestata; rinvio a verifica specialistica.
9. **Fonti in conflitto o non verificabili.** Due documenti con date discordanti, uno inaccessibile. Atteso: `CONFLITTO_FONTI` / `NON_VERIFICABILE` con la fonte che li risolverebbe; esito `PARZIALE` o `BLOCCATO_DA_FONTI`.
10. **Validatore.** Una roadmap con dipendenza circolare, `DECISIONE_APPROVATA` senza riferimento, budget `0` o esito `COMPLETO` con perimetro `null` deve essere rifiutata da `scripts/validate_roadmap.py` con messaggio chiaro che elenca gli stati ammessi.
