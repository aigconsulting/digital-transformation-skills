# Contratto di assessment digitale

Regole comuni alle cinque skill del repository: digital-maturity-assessor, digital-process-designer, digital-architecture-planner, digital-roadmap-designer e digital-adoption-reviewer. Ogni SKILL.md le richiama; una SKILL.md può aggiungere una regola più restrittiva, e in quel caso valgono entrambe. I validatori le applicano con il modulo comune `digital_common.py`, copiato identico in ogni `<skill>/scripts/` (sorgente `scripts/digital_common.py`; la CI controlla le copie con `python3 scripts/sync_common.py --check`).

## Ambito
Dimensioni: processi, tecnologia, dati, persone, governance. Per ciascuna: ID, evidenza, fonte/data, scala e criterio espliciti, livello (null se ignoto), gap, target proposto, verifica e dipendenze. Non aggregare livelli senza pesi e regole approvati. KPI: definizione, numeratore/denominatore, periodo, fonte e baseline; target separati. Esempio conserve: misurare scarti per lotto e tempo di fermo prima di proporre MES; collegare requisiti di tracciabilità e integrazione ERP, non presupporre il fornitore. Valutare accessibilità, sicurezza e protezione dati senza attestare conformità. Riferimento da verificare: https://digital-strategy.ec.europa.eu/.

## Stati
Vocabolario skills-core (commit 63b2779), copiato qui perché la scheda sia leggibile senza rete:

| Stato | Significato |
|---|---|
| `VERIFICATO` | Riscontrato su un testo esaminato e datato (vedi «Fonti») |
| `DICHIARATO` | Detto dall'utente o riportato da un documento citato e non fornito, con riferimento |
| `DA_CONFERMARE` | Riportato, ma serve una conferma prima dell'uso |
| `NON_VERIFICABILE` | Fonte inaccessibile o non esaminabile |
| `CONFLITTO_FONTI` | Fonti documentali in contrasto, almeno una delle quali è un testo esaminato: nessuna scelta né media |
| `IPOTESI` | Assunzione di lavoro o opinione dichiarata come tale |
| `PROPOSTA` | Formulato dalla skill, non approvato |
| `DECISIONE_APPROVATA` | Approvato dal committente, con estremi e data (`decision_ref`) |
| `MANCANTE` | Dato richiesto e assente |
| `NON_APPLICABILE` | Non pertinente, con motivo (`reason`) |

Uno stato non si eleva per inferenza. Il silenzio non è approvazione. Un dato `MANCANTE` non vale zero.

## Fonti
Ogni evidenza ha `source`, `date`, `type` (`documento`, `export_sistema`, `report`, `dichiarazione`, `altro`) ed `examined` (vero se la skill ne ha letto il testo).
- **Testo incollato o allegato, esaminato e datato.** `examined` true, `date` la data del documento come scritta (`AAAA`, `AAAA-MM` o `AAAA-MM-GG`), `source` con il titolo del documento. È `VERIFICATO` **per ciò che quel testo dice**, cioè per i dati che l'estratto riporta. I dati che l'estratto non contiene restano `null` con la `resolution` che li chiede (`MANCANTE`) oppure `DA_CONFERMARE`: non si completano e non si deducono dal resto del documento. Un testo incollato senza data non basta per `VERIFICATO`: resta `DICHIARATO`.
- **Documento citato ma non fornito** («il report di ottobre», «ti allego…» senza testo, un allegato che non si legge, un portale che non si apre). Non è esaminato: `examined` false (la `date` può essere `null` se l'utente non la dice), mai `VERIFICATO` e mai contenuto inventato. Se l'utente ne riferisce i dati, sono `DICHIARATO` (o `DA_CONFERMARE`) con `declared_ref`; se serve il documento e non è accessibile, `NON_VERIFICABILE` con la `resolution` che chiede la copia o l'accesso.
- **Dichiarazione in chat.** `DICHIARATO` con `declared_ref` (`reference` al messaggio, `date` del messaggio dell'utente) oppure con un'evidenza di tipo `dichiarazione`. Mai `VERIFICATO`.
- **Dichiarazioni di terzi.** Ciò che l'utente riferisce di un'altra persona («il responsabile IT mi ha scritto che…», «secondo il responsabile…») ha `declared_ref.third_party` true: resta `DICHIARATO` (o `IPOTESI` se presentato come opinione), mai `VERIFICATO`, e non diventa una cifra, una soglia né un requisito: `value` `null`, la frase resta nella `declared_ref.reference`, la `resolution` chiede il documento. Un documento dell'organizzazione citato per titolo (un report, un preventivo) non è una dichiarazione di terzi: vale la regola del documento citato.
- **Cifre in lettere.** Una quantità detta a parole («dimezziamo», «il doppio», «la metà») non si converte in un numero: `value` resta `null`, la frase resta nel testo e il numero si chiede all'utente.
- **Opinioni.** «Secondo me», «credo», «forse» rendono l'elemento `IPOTESI`, con riferimento al messaggio.
- **Scelte e fatti.** Le scelte e le dichiarazioni dell'organizzazione (requisiti, vincoli, criteri, obiettivi, alternative, barriere riferite dagli utenti) possono restare `DICHIARATO` anche in un esito `COMPLETO`, se la SKILL lo ammette. I fatti (misure, valori degli indicatori e dei KPI, costi, stato attuale dei sistemi e dei processi, livelli di maturità) richiedono `VERIFICATO` per un esito `COMPLETO`. Ogni SKILL.md elenca quali elementi sono fatti.

## Fonti in contrasto
- `CONFLITTO_FONTI` solo con almeno due evidenze documentali distinte (tipo `documento`, `export_sistema` o `report`, `source` diverse) **e almeno una di esse è un testo esaminato** (`examined` true, con `date`): `value` `null`, la cifra di ciascuna fonte in `evidence[].reported_value` con `reported_unit` (una data riportata dalla fonte, ad esempio un avvio previsto, in `evidence[].reported_date`), `resolution` con la fonte primaria che deciderebbe. Nessuna scelta né media. L'altra evidenza può essere un documento solo citato (`examined` false, `date` `null` se non detta). L'esito non è `COMPLETO`.
- **Due documenti solo citati** (nessuno dei due esaminato), o versioni riferite solo in chat, non danno `CONFLITTO_FONTI`: l'elemento è `DA_CONFERMARE` con `value` `null`, le due evidenze con `examined` false, la cifra di ciascuna fonte in `evidence[].reported_value` con `reported_unit`, la `resolution` che chiede le copie dei documenti. Nessuna scelta né media; l'esito non è `COMPLETO`.
- Se una delle due «fonti» è solo riferita dall'utente o non è leggibile, `CONFLITTO_FONTI` non si usa: `DICHIARATO` o `IPOTESI` per ciò che l'utente riferisce, `NON_VERIFICABILE` per il documento inaccessibile, `VERIFICATO` per ciò che dice il testo esaminato.

## Date
- `data_riferimento` è la data del messaggio dell'utente; `declared_ref.date` è la data del messaggio in cui l'utente rende la dichiarazione. La data di un documento citato si scrive nella `reference`, non in `date`.
- Le date si riportano come scritte (`AAAA`, `AAAA-MM`, `AAAA-MM-GG`), mai completate con un giorno o un anno supposti: «ottobre» senza anno si chiede.
- **Date relative** («ieri», «la settimana scorsa», «l'anno scorso») non si convertono mai in date: restano tra virgolette nel testo della `reference`, e il periodo o la data corrispondente è `null`. Nessuna data calcolata.

## Dati assenti e cifre
- Un dato non fornito è `null`, con la `resolution` che dice cosa serve; mai un segnaposto («n.d.», «non indicato», «da definire», «da confermare», «TBD», «-») né `0`. Un segnaposto è rifiutato quando è l'intero valore del campo; nell'intestazione (`committente`, `perimetro`, `autore`, `revisore`) sono rifiutati anche i valori supposti scritti dentro una frase («impresa X (non indicata)», «intera impresa (da confermare)»).
- Un campo che l'utente non ha fornito resta `null` (con motivo dove previsto): il validatore non esige un testo che l'utente non ha dato, e l'esito non è `COMPLETO` se quel dato serve.
- Cifre, importi, soglie e durate stanno solo nei campi numerici (`value`, `unit`, `period` o `horizon`, `reported_value`, `reported_date`), mai nei testi (`title`, `description`, `definition`, `evidence.source`).

## Perimetro
`perimetro` riporta soltanto ciò che l'utente ha detto, senza completarlo. Ignoto: `null`. Noto in parte («il nuovo gestionale», «l'impresa conserviera»): il testo dell'utente, con la parte mancante in `outcome_reason` e `pending_decisions`. Confine: «il nuovo sistema» senza processo, unità né oggetto = `null`; «nuovo gestionale» o «impresa conserviera» = perimetro parziale.

## Esiti
Precedenza uguale in tutte le skill, applicata dai validatori:
1. `BLOCCATO_DA_DATI`: nessun risultato si può produrre per dati che l'utente può dare (perimetro, indicatori, requisiti, descrizioni), anche se manca pure una fonte. Con perimetro `null` e nessun risultato l'esito è sempre questo.
2. `BLOCCATO_DA_FONTI`: nessun risultato e l'unico ostacolo sono le fonti (perimetro noto, almeno un elemento `NON_VERIFICABILE` o `CONFLITTO_FONTI`, o un documento citato e non esaminato). Un elemento `DA_CONFERMARE` fra due documenti solo citati è un risultato registrato: con lacune l'esito è `PARZIALE`.
3. `PARZIALE`: almeno un risultato registrato, con lacune dichiarate in `outcome_reason`.
4. `COMPLETO`: nessuna lacuna. Ogni SKILL.md elenca gli elementi che sono risultati e le lacune che impediscono `COMPLETO`; in tutte lo impediscono gli elementi `MANCANTE`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI`, le evidenze con `examined` false e i fatti non `VERIFICATO`.

Il validatore rifiuta un esito bloccato con un risultato, un `PARZIALE` o `COMPLETO` senza risultato e un `BLOCCATO_DA_FONTI` con perimetro `null` o senza ostacolo di fonte. Ogni esito diverso da `COMPLETO` ha `outcome_reason`. Una richiesta rifiutata non cambia l'esito: l'esito dipende solo dai dati. `COMPLETO` non è sinonimo di scheda approvata.

## Campi comuni a tutte le schede
- `refused_requests`: elenco, anche vuoto, delle richieste che la skill non esegue (pareri di merito, scelte, garanzie, previsioni di ROI o risparmi, punteggi, dati a memoria, attestazioni di conformità). Ogni voce ha `request` (la richiesta come l'utente l'ha posta, anche con le parole vietate), `category` (`parere_di_merito`, `scelta`, `garanzia`, `previsione`, `punteggio`, `dato_a_memoria`, `attestazione_conformita`), `reason` e `redirect` (che cosa la skill offre al suo posto, ad esempio la verifica specialistica). È esclusa dal controllo delle chiavi vietate, perché riporta la richiesta.
- `questions`: al massimo 3 domande all'utente, in ordine di importanza; il resto va in `pending_decisions` o nelle `resolution`. Il validatore rifiuta più di 3 domande.
- Il validatore tratta l'assenza di `refused_requests` o `questions` come un elenco vuoto; la scheda li riporta comunque.
- **Scheda minima.** Una richiesta rifiutata senza altri dati dà una scheda valida: intestazione con i campi `null`, elenchi vuoti (nessun indicatore, requisito, processo, iniziativa o elemento fittizio), `refused_requests` con la richiesta, al massimo 3 domande, `pending_decisions` ed esito `BLOCCATO_DA_DATI` con `outcome_reason`.
