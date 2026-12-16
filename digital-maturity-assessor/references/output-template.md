# Template di output: assessment di maturità digitale

**Intestazione**: committente e perimetro (ciò che l'utente ha detto, oppure `null`; mai segnaposto o valori supposti), data di riferimento, tipo di valutazione (autovalutazione | audit), scala usata (nome, versione, fonte, approvata sì/no con `approval_ref`), autore e revisore (oppure `null`), livello complessivo dichiarato dal committente (`declared_level`, se detto).

**Una riga per elemento valutato** (campi del [contratto comune](../../references/digital-contract.md)):

| Campo | Contenuto |
|---|---|
| ID | Univoco, ad esempio `DATI-01` |
| Dimensione | processi, tecnologia, dati, persone, governance |
| Evidenze | Fonte, data, tipo (`documento`, `export_sistema`, `report`, `dichiarazione`, `altro`), `examined` (testo incollato o allegato, esaminato e datato: true) |
| Livello | Intero della scala oppure `null` |
| Descrittore | Il descrittore della scala che sostiene il livello (obbligatorio con un livello) |
| Stato | VERIFICATO, DICHIARATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, MANCANTE, NON_APPLICABILE |
| Livello dichiarato | `declared_level` con riferimento, solo se l'utente lo dice per quella dimensione |
| Gap | Differenza dal target, o dato che manca per valutarlo |
| Target | `PROPOSTA` finché non approvato (`target_declared_ref` se chiesto dal committente) |
| Verifica | Come si controllerà il raggiungimento |
| Dipendenze | ID di altri elementi o decisioni pendenti |

**Valutazioni separate** (`specialist_checks`): accessibilità, sicurezza, protezione dati; osservazione delle fonti, stato e verifica specialistica richiesta, senza attestazione di conformità.

**Sintesi**: le cinque dimensioni affiancate. Indice aggregato solo se pesi e regole sono approvati (indicarne la fonte).

**Lacune e decisioni pendenti**: elenco dei `null` con il dato richiesto, e delle scelte che spettano al committente (`pending_decisions`).

**Richieste rifiutate** (`refused_requests`, anche vuoto) e **domande all'utente** (`questions`, al massimo 3).

**Esito**: COMPLETO, PARZIALE, BLOCCATO_DA_DATI, BLOCCATO_DA_FONTI, con la precedenza del contratto comune e `outcome_reason` se non COMPLETO. Seguire con l'esito del validatore (`digital-maturity-assessor/scripts/validate_assessment.py`, dalla radice del repo).
