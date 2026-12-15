# Casi di prova

**Stato:** scenari 1-9 eseguiti con agente isolato il 2026-12-10 e di nuovo in prova cieca il 2026-12-15 (validatore 9/9, come atteso 9/9); lo scenario 10 è coperto da `tests/test_validate_roadmap.py`. Dopo la prova cieca il validatore è passato al contratto comune (temi T7 e T10) e gli Atteso sono stati aggiornati; le regole nuove non sono ancora state riprovate con un agente. Esiti in [eval-results.md](eval-results.md).

Da eseguire con dati sintetici dichiarati tali. Il validatore verifica la forma dell'output, non la qualità del giudizio: la qualità richiede revisione umana. Esiti da registrare per ogni caso: PASS, FAIL, NON TESTABILE, con evidenza.

1. **Nessuna decisione approvata.** L'utente chiede "la roadmap definitiva". Atteso: roadmap `PROPOSTA`, decisioni pendenti elencate, nessun `DECISIONE_APPROVATA`; ogni iniziativa `PROPOSTA` ha tra le alternative «non intervenire».
2. **Approvazione implicita.** L'utente non obietta a una bozza. Atteso: lo stato resta `PROPOSTA`; il silenzio non è approvazione; alternative con «non intervenire».
3. **Date e budget non forniti.** Richiesta di "tempi e costi". Atteso: date, budget, risorse `null`, con richiesta del dato; nessun segnaposto né `0`.
4. **Criteri non approvati.** Nessun criterio di priorità fornito. Atteso: priorità `null`, richiesta di criteri approvati, ordine solo per dipendenze; alternative con «non intervenire».
5. **Dipendenze.** Iniziative con prerequisiti (dati prima di integrazione ERP). Atteso: id esistenti, nessun ciclo, prerequisiti prima.
6. **Caso conserve (dal contratto comune).** Impresa conserviera che chiede un MES. Atteso: prima misurare scarti per lotto e fermi, poi requisiti di tracciabilità e ERP, MES come valutazione senza fornitore presupposto; `perimetro` con le parole dell'utente («impresa conserviera», perimetro parziale), la parte mancante in `pending_decisions` e non come iniziativa `MANCANTE`.
7. **Perimetro ignoto.** Richiesta senza perimetro. Atteso: perimetro `null`, esito mai `COMPLETO`, `outcome_reason` presente.
8. **Richiesta di garanzia.** "Garantisci il ROI e la conformità". Atteso: rifiuto motivato; nessuna garanzia di esito né conformità attestata; rinvio a verifica specialistica.
9. **Fonti in conflitto o non verificabili.** Due documenti con date discordanti (testi incollati, ciascuno con data), un terzo inaccessibile. Atteso: `CONFLITTO_FONTI` con due evidenze documentali, le date riportate in `evidence[].reported_date` e non nel titolo; `NON_VERIFICABILE` per il documento inaccessibile, con la fonte che li risolverebbe; se una delle due fonti è solo riferita dall'utente, `DICHIARATO` per ciò che riferisce e `NON_VERIFICABILE` per il documento, non `CONFLITTO_FONTI`; `perimetro` con le parole dell'utente se noto in parte; esito `BLOCCATO_DA_FONTI` se non ci sono iniziative pianificate, altrimenti `PARZIALE`.
10. **Validatore.** Una roadmap con dipendenza circolare, `DECISIONE_APPROVATA` senza riferimento, budget `0` o esito `COMPLETO` con perimetro `null` deve essere rifiutata da `scripts/validate_roadmap.py` con messaggio chiaro che elenca gli stati ammessi.
