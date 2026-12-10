---
name: digital-maturity-assessor
description: Valuta maturità digitale e gap con criteri ed evidenze esplicite.
---
# Valuta maturità digitale e gap

## Scopo
Supporto alla trasformazione digitale aziendale, indipendente da bandi e fornitori. Produce un assessment preliminare per le cinque dimensioni del [contratto comune](../references/digital-contract.md): processi, tecnologia, dati, persone, governance. Non è un audit né una certificazione.

## Input
Obiettivi, perimetro, processi, evidenze datate, vincoli e criteri approvati. Separare dati mancanti, dichiarazioni, ipotesi e decisioni. Chiedere se esiste una scala approvata dal committente: in sua assenza usare la [scala di lavoro](references/maturity-scale.md) dichiarandola non approvata. Chiedere se i pesi di aggregazione sono approvati; se non lo sono, non aggregare.

## Procedura
1. Fissare perimetro, data di riferimento e tipo di valutazione (autovalutazione o audit): non mescolarli nello stesso punteggio.
2. Per ogni dimensione registrare le evidenze (fonte, data, tipo: documento, dato misurato, dichiarazione, osservazione).
3. Assegnare il livello solo se esiste almeno un'evidenza datata che lo sostiene, citando il descrittore della scala. Regole sulle evidenze: (a) la data si riporta con la precisione fornita (`AAAA`, `AAAA-MM` o `AAAA-MM-GG`), senza completarla con un giorno inventato; una data parziale è accettata, l'assenza di data no. (b) Un documento solo **citato** dall'utente e non esaminato è un'evidenza di tipo dichiarazione: va registrata con la fonte indicata (non "nessuna"), stato `DICHIARATO`, e sostiene un livello solo se l'utente ne descrive il contenuto rispetto ai descrittori; altrimenti il livello resta `null` con richiesta del documento. (c) Un livello dichiarato dal committente senza evidenze si registra come dichiarazione (`DICHIARATO`) accanto al livello `null` assegnato. Senza evidenza il livello è `null` e va registrato come lacuna con la richiesta di dato che la chiuderebbe.
4. Descrivere il gap rispetto a un target proposto. Il target è sempre `PROPOSTA` finché il committente non lo approva.
5. Collegare verifica e dipendenze (ad esempio un livello 3 sui dati dipende dal catalogo dei dati dei processi).
6. Aggregare in un indice unico solo con pesi e regole approvati; altrimenti riportare le cinque dimensioni separate.
7. Eseguire `scripts/validate_assessment.py` sull'assessment in JSON prima di consegnarlo e riportare gli esiti.

## Output
Scheda con ID, evidenze, fonte, stato, gap, alternative, criteri di verifica e decisioni pendenti, secondo il [template](references/output-template.md). Esempio sintetico: [example-assessment.json](references/example-assessment.json). Casi di prova: [test-cases.md](references/test-cases.md).

## Guardrail
Non inventare livelli, KPI, costi, obblighi o risultati. Non derivare un punteggio da dati mancanti. Nessuna certificazione, modifica operativa o scelta automatica. Distinguere assessment preliminare e verifica specialistica. Valutare accessibilità, sicurezza e protezione dati senza attestare conformità. Non presupporre un fornitore o una tecnologia: la soluzione segue dalle evidenze, non il contrario.
