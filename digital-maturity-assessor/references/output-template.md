# Template di output: assessment di maturità digitale

**Intestazione**: committente, perimetro, data di riferimento, tipo di valutazione (autovalutazione | audit), scala usata (nome, versione, approvata sì/no), autore e revisore.

**Una riga per elemento valutato** (campi del [contratto comune](../../references/digital-contract.md)):

| Campo | Contenuto |
|---|---|
| ID | Univoco, ad esempio `DATI-01` |
| Dimensione | processi, tecnologia, dati, persone, governance |
| Evidenze | Fonte, data, tipo (documento, dato misurato, dichiarazione, osservazione) |
| Livello | Intero della scala oppure `null` |
| Stato | VERIFICATO, DICHIARATO, IPOTESI, MANCANTE |
| Gap | Differenza dal target, o dato che manca per valutarlo |
| Target | Sempre etichettato PROPOSTA finché non approvato |
| Verifica | Come si controllerà il raggiungimento |
| Dipendenze | ID di altri elementi o decisioni pendenti |

**Sintesi**: le cinque dimensioni affiancate. Indice aggregato solo se pesi e regole sono approvati (indicarne la fonte).

**Lacune e decisioni pendenti**: elenco dei `null` con il dato richiesto, e delle scelte che spettano al committente.

**Esito**: COMPLETO, PARZIALE, BLOCCATO_DA_DATI. Seguire con l'esito del validatore (`scripts/validate_assessment.py`).
