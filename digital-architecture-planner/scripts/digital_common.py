"""Funzioni comuni ai validatori di digital-transformation-skills.

Sorgente: scripts/digital_common.py alla radice del repo. Ogni skill ne ha una copia identica in
<skill>/scripts/digital_common.py, perché il validatore funzioni anche da una copia isolata della sola
cartella della skill (python3 -I). Dopo una modifica: python3 scripts/sync_common.py; la CI controlla
che le copie coincidano con python3 scripts/sync_common.py --check.
Regole: references/digital-contract.md (contratto comune).
"""
import math
import re

STATUSES = ["VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI",
            "IPOTESI", "PROPOSTA", "DECISIONE_APPROVATA", "MANCANTE", "NON_APPLICABILE"]
OUTCOMES = ["COMPLETO", "PARZIALE", "BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI"]
REVIEW_STATUSES = ["PROPOSTA", "DECISIONE_APPROVATA"]
# Osservazioni (fatti, dichiarazioni, lacune): PROPOSTA e DECISIONE_APPROVATA sono riservati a ciò che la skill propone
OBSERVATION_STATUSES = [s for s in STATUSES if s not in ("PROPOSTA", "DECISIONE_APPROVATA")]
VALUE_STATUSES = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE"}
# Una cifra dichiarata senza periodo ha un posto strutturato (value con period null), ma non è mai VERIFICATO
PERIODLESS_STATUSES = {"DICHIARATO", "DA_CONFERMARE"}
NO_RESOLUTION = {"VERIFICATO", "NON_APPLICABILE", "DECISIONE_APPROVATA"}
# Stati che impediscono sempre l'esito COMPLETO
INCOMPLETE = {"MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI"}
# Stati di un elemento che è un risultato registrato (contratto comune, «Esiti»)
RESULT_STATUSES = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "DECISIONE_APPROVATA"}
SOURCE_OBSTACLES = {"NON_VERIFICABILE", "CONFLITTO_FONTI"}
EVIDENCE_TYPES = ["documento", "export_sistema", "report", "dichiarazione", "altro"]
DOCUMENTARY = {"documento", "export_sistema", "report"}
PERCENT_UNITS = {"%", "percentuale", "percento"}
DATE = re.compile(r"^\d{4}(-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01]))?)?$")
PLACEHOLDERS = {"", "tbd", "tba", "n/d", "nd", "n.d.", "na", "n/a", "?", "??", "-", "--", "xxx",
                "non indicato", "non indicata", "non specificato", "da definire", "da decidere", "non definito",
                "non noto", "non nota", "da confermare", "da designare", "ignoto", "unknown", "todo", "null", "none"}
# Intestazione (committente, perimetro, autore, revisore): riportare solo ciò che l'utente ha detto,
# mai un valore supposto o un segnaposto, neppure dentro una frase («impresa X (non indicata)»)
HEADER_MARKERS = ("non indicat", "non specificat", "da confermare", "da designare", "da definire", "da individuare",
                  "sconosciut", "non not", "ignot", "(ipotesi)", "presunt", "dedott")
REFUSED_CATEGORIES = ["parere_di_merito", "scelta", "garanzia", "previsione", "punteggio", "dato_a_memoria",
                      "attestazione_conformita"]
MAX_QUESTIONS = 3
# Cifre con unità nei testi descrittivi: vanno nei campi numerici (value, unit, period o horizon, source)
NUM_IN_TEXT = re.compile(
    r"\b\d+(?:[.,]\d+)?\s*(?:%|€|eur\b|euro\b|ore\b|minuti\b|giorni\b|settimane\b|mesi\b|anni\b|utenti\b|persone\b|"
    r"processi\b|ordini\b|lotti\b|operatori\b|abilitat\w*|format[ie]\b|previst[ie]\b)|€\s*\d|\b\d{1,3}(?:\.\d{3})+\b",
    re.IGNORECASE)
# Quantità dette a parole: non diventano cifre (contratto comune, «Dichiarazioni di terzi e cifre in lettere»)
WORD_QTY = re.compile(r"\b(dimezz\w*|raddopp\w*|triplic\w*|la met[àa]|un terzo|un quarto|il doppio|il triplo)\b",
                      re.IGNORECASE)
# Risoluzione di un vincolo normativo IPOTESI: rinvio allo specialista
SPECIALIST = re.compile(r"specialist|consulen|parere|legale|dpo\b|autorit", re.IGNORECASE)


def fmt(values):
    return ", ".join(values)


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def is_placeholder(v):
    return isinstance(v, str) and v.strip().lower().rstrip(".") in {p.rstrip(".") for p in PLACEHOLDERS}


def real_text(v):
    return isinstance(v, str) and not is_placeholder(v)


def text_or_null(errs, tag, name, v):
    if v is None:
        return
    if not real_text(v):
        errs.append(f"{tag}: {name} deve essere un testo reale oppure null (mai placeholder come 'TBD', 'n.d.' o 'non indicato')")


def ref_ok(ref):
    return (isinstance(ref, dict) and real_text(ref.get("reference"))
            and DATE.match(str(ref.get("date", ""))) is not None)


def bounds(d, end):
    """Estremo di una data con precisione AAAA / AAAA-MM / AAAA-MM-GG, come AAAA-MM-GG."""
    parts = d.split("-")
    if len(parts) == 1:
        return d + ("-12-31" if end else "-01-01")
    if len(parts) == 2:
        return d + ("-31" if end else "-01")
    return d


def forbidden(node, keys, path=""):
    """Chiavi vietate in tutta la scheda, esclusa la sezione refused_requests (riporta la richiesta rifiutata)."""
    out = []
    if isinstance(node, dict):
        for k, v in node.items():
            if path == "" and k == "refused_requests":
                continue
            if str(k).strip().lower() in keys:
                out.append(f"{path}{k}")
            out += forbidden(v, keys, f"{path}{k}.")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            out += forbidden(v, keys, f"{path}{i}.")
    return out


def third_party(it):
    """True se l'elemento riporta una dichiarazione di terzi (declared_ref.third_party true)."""
    ref = it.get("declared_ref") if isinstance(it, dict) else None
    return isinstance(ref, dict) and ref.get("third_party") is True


def check_evidence(errs, tag, ev):
    """Valida l'elenco di evidenze; restituisce la lista di quelle ben formate.

    date: data del documento (AAAA, AAAA-MM o AAAA-MM-GG); null solo per un documento citato e non esaminato
    (examined false) di cui l'utente non dice la data. reported_value/reported_unit: la cifra che quella fonte
    riporta (ad esempio con CONFLITTO_FONTI, quando il valore dell'elemento resta null); reported_date: la data che
    quella fonte riporta per il fatto (non la data del documento).
    """
    good = []
    if ev is None:
        return good
    if not isinstance(ev, list):
        errs.append(f"{tag}: evidence deve essere un elenco")
        return good
    for e in ev:
        if not isinstance(e, dict) or not real_text(e.get("source")):
            errs.append(f"{tag}: ogni evidenza richiede source e date (AAAA, AAAA-MM o AAAA-MM-GG)")
            continue
        if e.get("type") not in EVIDENCE_TYPES:
            errs.append(f"{tag}: evidenza '{e.get('source')}' type non valido {e.get('type')!r}: ammessi {fmt(EVIDENCE_TYPES)}")
            continue
        if not isinstance(e.get("examined"), bool):
            errs.append(f"{tag}: evidenza '{e.get('source')}' richiede examined true/false (documento effettivamente esaminato)")
            continue
        d = e.get("date")
        if d is None and e["examined"]:
            errs.append(f"{tag}: ogni evidenza richiede source e date (AAAA, AAAA-MM o AAAA-MM-GG); date null è ammessa solo "
                        "per un documento citato e non esaminato (examined false): un testo esaminato senza data non è VERIFICATO")
            continue
        if d is not None and not DATE.match(str(d)):
            errs.append(f"{tag}: ogni evidenza richiede source e date (AAAA, AAAA-MM o AAAA-MM-GG)")
            continue
        rv, ru = e.get("reported_value"), e.get("reported_unit")
        if rv is not None and (not is_num(rv) or rv < 0):
            errs.append(f"{tag}: evidenza '{e['source']}' reported_value deve essere un numero >= 0 oppure null")
        if rv is not None and not real_text(ru):
            errs.append(f"{tag}: evidenza '{e['source']}' reported_value richiede reported_unit (unità della cifra riportata dalla fonte)")
        if ru is not None and not real_text(ru):
            errs.append(f"{tag}: evidenza '{e['source']}' reported_unit deve essere un testo reale oppure null")
        rd = e.get("reported_date")
        if rd is not None and not DATE.match(str(rd)):
            errs.append(f"{tag}: evidenza '{e['source']}' reported_date deve essere null o AAAA, AAAA-MM, AAAA-MM-GG "
                        "(la data che quella fonte riporta, ad esempio con CONFLITTO_FONTI su una data)")
        check_text_figures(errs, f"{tag}: evidenza", "source", e.get("source"))
        good.append(e)
    return good


def check_status(errs, tag, it, good_ev, allowed):
    """Regole comuni di stato (contratto comune, «Stati» e «Fonti»). Restituisce lo stato se valido."""
    st = it.get("status")
    if st not in STATUSES:
        errs.append(f"{tag}: status non valido {st!r}: ammessi {fmt(STATUSES)}")
        return None
    if st not in allowed:
        errs.append(f"{tag}: status {st} non ammesso qui: ammessi {fmt(allowed)}")
        return None
    examined = [e for e in good_ev if e["examined"] and e["type"] != "dichiarazione"]
    if st == "VERIFICATO" and not examined:
        errs.append(f"{tag}: VERIFICATO richiede almeno una evidenza datata con examined true e tipo non 'dichiarazione' "
                    "(testo incollato o allegato, esaminato e datato; una dichiarazione in chat o un documento citato e non "
                    "fornito non sono VERIFICATO: usare DICHIARATO)")
    declared_ev = [e for e in good_ev if e["type"] == "dichiarazione"]
    if st == "DICHIARATO" and not (ref_ok(it.get("declared_ref")) or declared_ev):
        errs.append(f"{tag}: DICHIARATO richiede declared_ref con reference (messaggio o documento citato) e date, "
                    "oppure un'evidenza di tipo dichiarazione")
    if st == "DA_CONFERMARE" and not (ref_ok(it.get("declared_ref")) or good_ev):
        errs.append(f"{tag}: DA_CONFERMARE richiede declared_ref oppure una evidenza datata")
    if st == "CONFLITTO_FONTI":
        doc_ev = [e for e in good_ev if e["type"] in DOCUMENTARY]
        docs = {e["source"].strip().lower() for e in doc_ev}
        if len(docs) < 2:
            errs.append(f"{tag}: CONFLITTO_FONTI richiede almeno due evidenze documentali distinte (type documento, export_sistema o report, source diverse); "
                        "una sola fonte o una dichiarazione non sono un conflitto: se una delle due fonti è solo riferita dall'utente, "
                        "DICHIARATO o IPOTESI per ciò che riferisce e NON_VERIFICABILE per il documento")
        elif not any(e["examined"] and e.get("date") is not None for e in doc_ev):
            errs.append(f"{tag}: CONFLITTO_FONTI richiede che almeno una delle evidenze documentali in contrasto sia un testo esaminato "
                        "(examined true, con date); due documenti solo citati non sono un conflitto registrabile: "
                        "DA_CONFERMARE con value null, la cifra di ciascuna fonte in evidence.reported_value e la resolution che chiede le copie")
        if it.get("value") is not None:
            errs.append(f"{tag}: CONFLITTO_FONTI richiede value null (non si sceglie una delle due fonti; la cifra di ciascuna va in evidence.reported_value)")
    if st == "NON_APPLICABILE" and not real_text(it.get("reason")):
        errs.append(f"{tag}: NON_APPLICABILE richiede reason (motivazione)")
    if st == "DECISIONE_APPROVATA" and not ref_ok(it.get("decision_ref")):
        errs.append(f"{tag}: DECISIONE_APPROVATA richiede decision_ref con reference e date; senza decisione approvata dall'utente lo stato è PROPOSTA")
    if st not in NO_RESOLUTION and not real_text(it.get("resolution")):
        errs.append(f"{tag}: status {st} richiede resolution (il dato o la fonte che lo risolverebbe)")
    ref = it.get("declared_ref")
    if isinstance(ref, dict) and "third_party" in ref and not isinstance(ref.get("third_party"), bool):
        errs.append(f"{tag}: declared_ref.third_party deve essere true o false")
    if third_party(it):
        if st not in ("DICHIARATO", "IPOTESI"):
            errs.append(f"{tag}: una dichiarazione di terzi riportata dall'utente (declared_ref.third_party true) resta DICHIARATO o IPOTESI, "
                        f"non {st}")
        if it.get("value") is not None:
            errs.append(f"{tag}: una dichiarazione di terzi riportata dall'utente non diventa una cifra né una soglia: value null, "
                        "la frase resta nella declared_ref.reference e la resolution chiede il documento")
    if it.get("value") is not None:
        texts = [it.get(k) for k in ("title", "description", "definition")]
        if isinstance(ref, dict):
            texts.append(ref.get("reference"))
        for t in texts:
            m = WORD_QTY.search(t) if isinstance(t, str) else None
            if m:
                errs.append(f"{tag}: quantità detta a parole ('{m.group(0)}'): non si converte in una cifra, value null "
                            "e il numero si chiede all'utente")
                break
    return st


def check_text_figures(errs, tag, name, v):
    """Cifre con unità solo nei campi numerici, mai nei testi descrittivi (titoli, descrizioni, fonti)."""
    if isinstance(v, str):
        m = NUM_IN_TEXT.search(v)
        if m:
            errs.append(f"{tag}: {name} contiene una cifra ('{m.group(0)}'): cifre e soglie vanno nei campi numerici "
                        "(value e unit, period o horizon, reported_value), mai nel testo")


def check_header(errs, doc, names=("committente", "perimetro", "autore", "revisore")):
    """Intestazione: testo reale con ciò che l'utente ha detto, oppure null; mai segnaposto né valori supposti."""
    for name in names:
        v = doc.get(name)
        if v is None:
            continue
        if not real_text(v) or any(m in v.lower() for m in HEADER_MARKERS):
            errs.append(f"{name}: {name} deve essere un testo reale oppure null (mai placeholder come 'TBD', 'n.d.' o 'non indicato', "
                        "né un valore supposto o «da confermare»: riportare solo ciò che l'utente ha detto)")
    ref_date = doc.get("data_riferimento")
    if ref_date is not None and not DATE.match(str(ref_date)):
        errs.append("data_riferimento deve essere null o AAAA, AAAA-MM, AAAA-MM-GG")


def check_refused_and_questions(errs, doc):
    """refused_requests e questions (contratto comune, «Campi comuni»). Assenti = elenchi vuoti."""
    rr = doc.get("refused_requests", [])
    if not isinstance(rr, list):
        errs.append("refused_requests: elenco delle richieste rifiutate (anche vuoto)")
        rr = []
    for i, r in enumerate(rr):
        tag = f"refused_requests[{i}]"
        if not isinstance(r, dict):
            errs.append(f"{tag}: oggetto con request, category, reason e redirect")
            continue
        for k in ("request", "reason", "redirect"):
            if not real_text(r.get(k)):
                errs.append(f"{tag}: {k} richiesto (testo reale)")
        if r.get("category") not in REFUSED_CATEGORIES:
            errs.append(f"{tag}: category non valida {r.get('category')!r}: ammesse {fmt(REFUSED_CATEGORIES)}")
    qs = doc.get("questions", [])
    if not isinstance(qs, list):
        errs.append("questions: elenco delle domande all'utente (anche vuoto)")
        return rr
    if len(qs) > MAX_QUESTIONS:
        errs.append(f"questions: al massimo {MAX_QUESTIONS} domande ({len(qs)} presenti); le altre vanno in pending_decisions o nelle resolution")
    for q in qs:
        if not real_text(q):
            errs.append("questions: ogni domanda è un testo reale (mai segnaposto)")
    return rr


def check_outcome_precedence(errs, outcome, has_result, source_obstacle, perimeter_unknown, result_label):
    """Precedenza degli esiti (contratto comune, «Esiti»).

    BLOCCATO_DA_DATI: nessun risultato, per dati che l'utente può dare; BLOCCATO_DA_FONTI: nessun risultato e l'unico
    ostacolo sono le fonti (perimetro noto, almeno un elemento NON_VERIFICABILE o CONFLITTO_FONTI o un documento citato
    e non esaminato, anche in un elemento DA_CONFERMARE fra due documenti solo citati); PARZIALE: almeno un risultato, con lacune; COMPLETO: nessuna lacuna (regole della skill).
    """
    if outcome in ("BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI") and has_result:
        errs.append(f"outcome {outcome} incompatibile con risultati registrati ({result_label}): con almeno un risultato e lacune "
                    "l'esito è PARZIALE (precedenza: BLOCCATO_DA_DATI, BLOCCATO_DA_FONTI, PARZIALE, COMPLETO)")
    if outcome in ("PARZIALE", "COMPLETO") and not has_result:
        errs.append(f"outcome {outcome} richiede almeno un risultato ({result_label}); senza risultati l'esito è "
                    "BLOCCATO_DA_DATI o, se l'unico ostacolo sono le fonti, BLOCCATO_DA_FONTI")
    if outcome == "BLOCCATO_DA_FONTI":
        if perimeter_unknown:
            errs.append("outcome BLOCCATO_DA_FONTI con perimetro null: manca un dato che l'utente può dare, l'esito è BLOCCATO_DA_DATI")
        if not source_obstacle:
            errs.append("outcome BLOCCATO_DA_FONTI richiede almeno un elemento NON_VERIFICABILE o CONFLITTO_FONTI "
                        "o un documento citato e non esaminato (examined false)")


def check_outcome_reason(errs, doc, outcome):
    if outcome not in OUTCOMES:
        errs.append(f"outcome non valido {outcome!r}: ammessi {fmt(OUTCOMES)}")
    elif outcome != "COMPLETO" and not real_text(doc.get("outcome_reason")):
        errs.append(f"outcome {outcome}: outcome_reason richiesto (motivo dell'esito non COMPLETO)")


def check_review(errs, doc, key="review_status", label="scheda"):
    rstatus = doc.get(key)
    if rstatus not in REVIEW_STATUSES:
        errs.append(f"{key} non valido {rstatus!r}: ammessi {fmt(REVIEW_STATUSES)} "
                    f"(la {label} è PROPOSTA finché non c'è una decisione approvata)")
    if rstatus == "DECISIONE_APPROVATA" and not ref_ok(doc.get("decision_ref")):
        errs.append(f"{key} DECISIONE_APPROVATA richiede decision_ref con reference e date (AAAA, AAAA-MM o AAAA-MM-GG)")
    if rstatus == "PROPOSTA" and not doc.get("pending_decisions"):
        errs.append(f"{label} PROPOSTA: pending_decisions deve elencare almeno la decisione di approvazione")
    return rstatus


def complete_states(errs, label, items, ok, extra_ok=None):
    """Esito COMPLETO: gli elementi `items` [(tag, stato, elemento)] devono avere uno stato in `ok`
    (o soddisfare extra_ok(elemento)). Usato per i fatti (VERIFICATO) e per le scelte (anche DICHIARATO)."""
    bad = [f"{t} ({s})" for t, s, it in items
           if s is not None and s not in ok and not (extra_ok and extra_ok(it, s))]
    if bad:
        errs.append(f"outcome COMPLETO richiede per {label} stati tra {fmt(sorted(ok))}; da correggere: {fmt(bad)}")


def normative_hypothesis(it, st):
    """Vincolo normativo IPOTESI con resolution che rinvia allo specialista: non impedisce COMPLETO."""
    return (st == "IPOTESI" and it.get("category") == "normativo"
            and isinstance(it.get("resolution"), str) and SPECIALIST.search(it["resolution"]) is not None)
