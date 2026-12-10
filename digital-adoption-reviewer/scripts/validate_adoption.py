#!/usr/bin/env python3
"""Valida una scheda di revisione dell'adozione digitale (JSON).

Uso (dalla radice del repo): python3 digital-adoption-reviewer/scripts/validate_adoption.py adoption.json
Controlla la forma e le regole di non-invenzione; NON giudica se i valori sono
corretti, se le fonti dicono davvero ciò che è registrato, né le cause dei
risultati: serve revisione umana. Vocabolario di stati: skills-core 0.4.0.
"""
import json, math, re, sys

STATUSES = ["VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI",
            "IPOTESI", "PROPOSTA", "DECISIONE_APPROVATA", "MANCANTE", "NON_APPLICABILE"]
OUTCOMES = ["COMPLETO", "PARZIALE", "BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI"]
REVIEW_STATUSES = ["PROPOSTA", "DECISIONE_APPROVATA"]
# Stati ammessi per indicatori e barriere (PROPOSTA e DECISIONE_APPROVATA sono solo per azioni e scheda)
OBSERVATION_STATUSES = [s for s in STATUSES if s not in ("PROPOSTA", "DECISIONE_APPROVATA")]
VALUE_STATUSES = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE"}
# Una cifra dichiarata senza periodo ha un posto strutturato (value con period null), ma non è mai VERIFICATO
PERIODLESS_STATUSES = {"DICHIARATO", "DA_CONFERMARE"}
NO_RESOLUTION = {"VERIFICATO", "NON_APPLICABILE", "DECISIONE_APPROVATA"}
# Stati che impediscono l'esito COMPLETO
INCOMPLETE = {"MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI"}
CATEGORIES = ["utenti_attivi", "processi_migrati", "formazione", "altro"]
BARRIER_CATEGORIES = ["competenze", "processo", "tecnologia", "dati", "governance", "cultura", "altro"]
EVIDENCE_TYPES = ["documento", "export_sistema", "report", "dichiarazione", "altro"]
DOCUMENTARY = {"documento", "export_sistema", "report"}
PERCENT_UNITS = {"%", "percentuale", "percento"}
DATE = re.compile(r"^\d{4}(-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01]))?)?$")
PLACEHOLDERS = {"", "tbd", "tba", "n/d", "nd", "n.d.", "na", "n/a", "?", "??", "-", "--", "xxx",
                "non indicato", "non specificato", "da definire", "da decidere", "non definito", "non noto",
                "ignoto", "unknown", "todo", "null", "none"}
FORBIDDEN_KEYS = {"garanzia_esito", "garanzia_risultato", "guaranteed_outcome", "success_guarantee",
                  "roi_garantito", "guaranteed_roi", "risultato_garantito", "adozione_garantita",
                  "guaranteed_adoption", "conformita_attestata", "conformita", "compliance_attested",
                  "attested_compliance", "certificazione", "certificato", "certified", "conforme",
                  "compliant", "causalita_provata", "causal_proof", "attivata", "activated", "auto_start",
                  "attivazione_automatica"}


def _fmt(values):
    return ", ".join(values)


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _is_placeholder(v):
    return isinstance(v, str) and v.strip().lower() in PLACEHOLDERS


def _real_text(v):
    return isinstance(v, str) and not _is_placeholder(v)


def _text_or_null(errs, tag, name, v):
    if v is None:
        return
    if not _real_text(v):
        errs.append(f"{tag}: {name} deve essere un testo reale oppure null (mai placeholder come 'TBD', 'n.d.' o 'non indicato')")


def _forbidden(node, path=""):
    out = []
    if isinstance(node, dict):
        for k, v in node.items():
            if str(k).strip().lower() in FORBIDDEN_KEYS:
                out.append(f"{path}{k}")
            out += _forbidden(v, f"{path}{k}.")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            out += _forbidden(v, f"{path}{i}.")
    return out


def _ref_ok(ref):
    return (isinstance(ref, dict) and _real_text(ref.get("reference"))
            and DATE.match(str(ref.get("date", ""))) is not None)


def _bounds(d, end):
    """Estremo di una data con precisione AAAA / AAAA-MM / AAAA-MM-GG, come AAAA-MM-GG."""
    parts = d.split("-")
    if len(parts) == 1:
        return d + ("-12-31" if end else "-01-01")
    if len(parts) == 2:
        return d + ("-31" if end else "-01")
    return d


def _check_evidence(errs, tag, ev):
    """Valida l'elenco di evidenze; restituisce la lista di quelle ben formate."""
    good = []
    if ev is None:
        return good
    if not isinstance(ev, list):
        errs.append(f"{tag}: evidence deve essere un elenco")
        return good
    for e in ev:
        if (not isinstance(e, dict) or not _real_text(e.get("source"))
                or not DATE.match(str(e.get("date", "")))):
            errs.append(f"{tag}: ogni evidenza richiede source e date (AAAA, AAAA-MM o AAAA-MM-GG)")
            continue
        if e.get("type") not in EVIDENCE_TYPES:
            errs.append(f"{tag}: evidenza '{e.get('source')}' type non valido {e.get('type')!r}: ammessi {_fmt(EVIDENCE_TYPES)}")
            continue
        if not isinstance(e.get("examined"), bool):
            errs.append(f"{tag}: evidenza '{e.get('source')}' richiede examined true/false (documento effettivamente esaminato)")
            continue
        good.append(e)
    return good


def _check_status(errs, tag, it, good_ev, allowed):
    """Regole comuni di stato per indicatori e barriere."""
    st = it.get("status")
    if st not in STATUSES:
        errs.append(f"{tag}: status non valido {st!r}: ammessi {_fmt(STATUSES)}")
        return None
    if st not in allowed:
        errs.append(f"{tag}: status {st} non ammesso qui: ammessi {_fmt(allowed)}")
        return None
    examined = [e for e in good_ev if e["examined"] and e["type"] != "dichiarazione"]
    if st == "VERIFICATO" and not examined:
        errs.append(f"{tag}: VERIFICATO richiede almeno una evidenza datata con examined true e tipo non 'dichiarazione' "
                    "(una dichiarazione in chat o un documento non esaminato non sono VERIFICATO: usare DICHIARATO)")
    if st == "DICHIARATO" and not _ref_ok(it.get("declared_ref")):
        errs.append(f"{tag}: DICHIARATO richiede declared_ref con reference (messaggio o documento citato) e date")
    if st == "DA_CONFERMARE" and not (_ref_ok(it.get("declared_ref")) or good_ev):
        errs.append(f"{tag}: DA_CONFERMARE richiede declared_ref oppure una evidenza datata")
    if st == "CONFLITTO_FONTI":
        docs = {e["source"].strip().lower() for e in good_ev if e["type"] in DOCUMENTARY}
        if len(docs) < 2:
            errs.append(f"{tag}: CONFLITTO_FONTI richiede almeno due evidenze documentali distinte (type documento, export_sistema o report, source diverse); "
                        "una sola fonte o una dichiarazione non sono un conflitto")
    if st == "NON_APPLICABILE" and not _real_text(it.get("reason")):
        errs.append(f"{tag}: NON_APPLICABILE richiede reason (motivazione)")
    if st not in NO_RESOLUTION and not _real_text(it.get("resolution")):
        errs.append(f"{tag}: status {st} richiede resolution (il dato o la fonte che lo risolverebbe)")
    return st


def validate(doc):
    errs = []
    for k in _forbidden(doc):
        errs.append(f"chiave vietata '{k}': nessuna garanzia di esito, conformità attestata, prova causale o attivazione automatica")
    for name in ("committente", "perimetro"):
        _text_or_null(errs, name, name, doc.get(name))
    perimeter_unknown = doc.get("perimetro") is None
    ref_date = doc.get("data_riferimento")
    if ref_date is not None and not DATE.match(str(ref_date)):
        errs.append("data_riferimento deve essere null o AAAA, AAAA-MM, AAAA-MM-GG")

    rstatus = doc.get("review_status")
    if rstatus not in REVIEW_STATUSES:
        errs.append(f"review_status non valido {rstatus!r}: ammessi {_fmt(REVIEW_STATUSES)} "
                    "(la scheda è PROPOSTA finché non c'è una decisione approvata)")
    if rstatus == "DECISIONE_APPROVATA" and not _ref_ok(doc.get("decision_ref")):
        errs.append("review_status DECISIONE_APPROVATA richiede decision_ref con reference e date (AAAA, AAAA-MM o AAAA-MM-GG)")
    if rstatus == "PROPOSTA" and not doc.get("pending_decisions"):
        errs.append("scheda PROPOSTA: pending_decisions deve elencare almeno la decisione di approvazione")

    outcome = doc.get("outcome")
    if outcome not in OUTCOMES:
        errs.append(f"outcome non valido {outcome!r}: ammessi {_fmt(OUTCOMES)}")
    elif outcome != "COMPLETO" and not _real_text(doc.get("outcome_reason")):
        errs.append(f"outcome {outcome}: outcome_reason richiesto (motivo dell'esito non COMPLETO)")

    indicators = doc.get("indicators")
    if not isinstance(indicators, list) or not indicators:
        return errs + ["indicators: elenco non vuoto richiesto (se non ci sono dati, un indicatore MANCANTE con value null)"]
    barriers = doc.get("barriers") if doc.get("barriers") is not None else []
    actions = doc.get("actions") if doc.get("actions") is not None else []
    for name, v in (("barriers", barriers), ("actions", actions)):
        if not isinstance(v, list):
            errs.append(f"{name}: deve essere un elenco (anche vuoto)")
    barriers = barriers if isinstance(barriers, list) else []
    actions = actions if isinstance(actions, list) else []

    ind_by_id = {}
    for it in indicators:
        if isinstance(it, dict) and it.get("id") and it["id"] not in ind_by_id:
            ind_by_id[it["id"]] = it
    seen = set()
    all_statuses, any_unexamined, any_value = [], False, False

    for it in indicators:
        if not isinstance(it, dict):
            errs.append("indicators: ogni elemento deve essere un oggetto")
            continue
        iid = it.get("id")
        tag = f"{iid or '?'}"
        if not iid or iid in seen:
            errs.append(f"{tag}: id mancante o duplicato")
        seen.add(iid)
        if not _real_text(it.get("title")):
            errs.append(f"{tag}: title mancante")
        if it.get("category") not in CATEGORIES:
            errs.append(f"{tag}: category non valida {it.get('category')!r}: ammesse {_fmt(CATEGORIES)}")
        _text_or_null(errs, tag, "definition", it.get("definition"))
        good_ev = _check_evidence(errs, tag, it.get("evidence"))
        if any(not e["examined"] for e in good_ev):
            any_unexamined = True
        st = _check_status(errs, tag, it, good_ev, OBSERVATION_STATUSES)
        all_statuses.append(st)

        # valore: null se non fornito, mai segnaposto né 0 inventato
        val, unit, per, src = it.get("value"), it.get("unit"), it.get("period"), it.get("source")
        _text_or_null(errs, tag, "unit", unit)
        _text_or_null(errs, tag, "source", src)
        bounds = None
        if per is not None:
            if (not isinstance(per, dict) or not DATE.match(str(per.get("from", "")))
                    or not DATE.match(str(per.get("to", "")))):
                errs.append(f"{tag}: period deve essere null oppure {{\"from\", \"to\"}} con date AAAA, AAAA-MM o AAAA-MM-GG")
            else:
                bounds = (_bounds(per["from"], False), _bounds(per["to"], True))
                if bounds[0] > bounds[1]:
                    errs.append(f"{tag}: period.from successiva a period.to")
        if val is not None:
            any_value = True
            if not _is_num(val) or val < 0:
                errs.append(f"{tag}: value deve essere un numero finito >= 0 oppure null (mai testo o segnaposto)")
            else:
                if isinstance(unit, str) and unit.strip().lower() in PERCENT_UNITS and val > 100:
                    errs.append(f"{tag}: value {val} oltre 100 con unità percentuale")
                if st is not None and st not in VALUE_STATUSES:
                    errs.append(f"{tag}: value valorizzato non ammesso con status {st}: ammessi {_fmt(sorted(VALUE_STATUSES))}; altrimenti null")
                if not _real_text(unit):
                    errs.append(f"{tag}: value valorizzato richiede unit (unità di misura)")
                if per is None and st not in PERIODLESS_STATUSES:
                    errs.append(f"{tag}: value valorizzato richiede period (periodo di riferimento); "
                                "period null è ammesso solo per una cifra DICHIARATO o DA_CONFERMARE senza periodo indicato (mai VERIFICATO)")
                if not _real_text(src):
                    errs.append(f"{tag}: value valorizzato richiede source (fonte del dato)")
        elif st == "VERIFICATO":
            errs.append(f"{tag}: VERIFICATO richiede un value (un indicatore senza valore è MANCANTE o NON_VERIFICABILE)")

        # confronto prima/dopo su basi omogenee
        bref = it.get("baseline_ref")
        if bref is not None:
            base = ind_by_id.get(bref)
            if bref == iid:
                errs.append(f"{tag}: baseline_ref punta a se stesso")
            elif base is None:
                errs.append(f"{tag}: baseline_ref a id inesistente '{bref}'")
            else:
                if base.get("category") != it.get("category") or base.get("unit") != unit:
                    errs.append(f"{tag}: baseline_ref {bref} non omogenea: stessa category e stessa unit richieste per il confronto")
                if base.get("value") is None or val is None:
                    errs.append(f"{tag}: baseline_ref {bref}: confronto ammesso solo se entrambi i valori sono forniti (altrimenti baseline_ref null)")
                bp, cp = base.get("period"), per
                if bp is None or cp is None:
                    errs.append(f"{tag}: baseline_ref {bref}: una cifra senza periodo è esclusa da baseline e variazioni (entrambi i periodi richiesti; altrimenti baseline_ref null)")
                if (isinstance(bp, dict) and isinstance(cp, dict) and DATE.match(str(bp.get("to", "")))
                        and DATE.match(str(cp.get("from", ""))) and _bounds(bp["to"], True) >= _bounds(cp["from"], False)):
                    errs.append(f"{tag}: il periodo della baseline {bref} deve terminare prima dell'inizio del periodo corrente")

    barrier_ids = set()
    for b in barriers:
        if not isinstance(b, dict):
            errs.append("barriers: ogni elemento deve essere un oggetto")
            continue
        bid = b.get("id")
        tag = f"{bid or '?'}"
        if not bid or bid in barrier_ids or bid in ind_by_id:
            errs.append(f"{tag}: id mancante o duplicato")
        barrier_ids.add(bid)
        if not _real_text(b.get("description")):
            errs.append(f"{tag}: description mancante")
        if b.get("category") not in BARRIER_CATEGORIES:
            errs.append(f"{tag}: category non valida {b.get('category')!r}: ammesse {_fmt(BARRIER_CATEGORIES)}")
        good_ev = _check_evidence(errs, tag, b.get("evidence"))
        if any(not e["examined"] for e in good_ev):
            any_unexamined = True
        all_statuses.append(_check_status(errs, tag, b, good_ev, OBSERVATION_STATUSES))
        rel = b.get("related_indicators") or []
        if not isinstance(rel, list):
            errs.append(f"{tag}: related_indicators deve essere un elenco")
        else:
            for r in rel:
                if r not in ind_by_id:
                    errs.append(f"{tag}: related_indicators a id inesistente '{r}'")

    action_ids = set()
    for a in actions:
        if not isinstance(a, dict):
            errs.append("actions: ogni elemento deve essere un oggetto")
            continue
        aid = a.get("id")
        tag = f"{aid or '?'}"
        if not aid or aid in action_ids or aid in ind_by_id or aid in barrier_ids:
            errs.append(f"{tag}: id mancante o duplicato")
        action_ids.add(aid)
        if not _real_text(a.get("title")):
            errs.append(f"{tag}: title mancante")
        st = a.get("status")
        if st not in ("PROPOSTA", "DECISIONE_APPROVATA"):
            errs.append(f"{tag}: un'azione ha status PROPOSTA o DECISIONE_APPROVATA, non {st!r} (nessuna azione si attiva automaticamente)")
        if st == "DECISIONE_APPROVATA" and not _ref_ok(a.get("decision_ref")):
            errs.append(f"{tag}: DECISIONE_APPROVATA richiede decision_ref con reference e date; senza decisione approvata dall'utente lo stato è PROPOSTA")
        tb = a.get("addresses_barriers")
        if not isinstance(tb, list) or not tb:
            errs.append(f"{tag}: addresses_barriers richiede almeno un id di barriera esistente")
        else:
            for r in tb:
                if r not in barrier_ids:
                    errs.append(f"{tag}: addresses_barriers a id inesistente '{r}'")
        for name in ("owner", "resources"):
            _text_or_null(errs, tag, name, a.get(name))
        bud = a.get("budget")
        if bud is not None and (not _is_num(bud) or bud <= 0):
            errs.append(f"{tag}: budget deve essere un numero finito > 0 oppure null (0 non è un segnaposto ammesso)")
        due = a.get("due_date")
        if due is not None and not DATE.match(str(due)):
            errs.append(f"{tag}: due_date deve essere null o AAAA, AAAA-MM, AAAA-MM-GG")
        if (bud is not None or due is not None or any(a.get(k) is not None for k in ("owner", "resources"))) \
                and not _real_text(a.get("planning_source")):
            errs.append(f"{tag}: scadenza, budget, responsabile o risorse valorizzati richiedono planning_source (fonte concordata); altrimenti null")
        ac, ver = a.get("acceptance_criteria"), a.get("verification")
        if (not isinstance(ac, list) or not ac or any(not _real_text(x) for x in ac)):
            errs.append(f"{tag}: acceptance_criteria deve essere un elenco non vuoto di criteri reali (mai segnaposto)")
        if not _real_text(ver):
            errs.append(f"{tag}: verification deve essere un testo reale (come si controllerà l'effetto dell'azione)")
        if not isinstance(a.get("alternatives", []), list):
            errs.append(f"{tag}: alternatives deve essere un elenco")

    # coerenza dell'esito con il contenuto
    if outcome == "COMPLETO":
        if perimeter_unknown:
            errs.append("outcome COMPLETO incompatibile con perimetro ignoto (perimetro null): usare PARZIALE o BLOCCATO_DA_DATI")
        bad = sorted({s for s in all_statuses if s in INCOMPLETE})
        if bad:
            errs.append(f"outcome COMPLETO incompatibile con elementi {_fmt(bad)}: usare PARZIALE, BLOCCATO_DA_DATI o BLOCCATO_DA_FONTI")
        if any_unexamined:
            errs.append("outcome COMPLETO incompatibile con evidenze non esaminate (examined false)")
        if not any_value:
            errs.append("outcome COMPLETO richiede almeno un indicatore con value fornito")
    if outcome == "BLOCCATO_DA_FONTI" and not any(s in ("NON_VERIFICABILE", "CONFLITTO_FONTI") for s in all_statuses):
        errs.append("outcome BLOCCATO_DA_FONTI richiede almeno un elemento NON_VERIFICABILE o CONFLITTO_FONTI")
    if outcome == "BLOCCATO_DA_DATI" and not (perimeter_unknown or "MANCANTE" in all_statuses or not any_value):
        errs.append("outcome BLOCCATO_DA_DATI richiede perimetro null, un elemento MANCANTE o nessun indicatore con value")
    return errs


def main(argv):
    if len(argv) != 2:
        print("Uso: validate_adoption.py adoption.json")
        return 2
    with open(argv[1], encoding="utf-8") as f:
        doc = json.load(f)
    errs = validate(doc)
    for e in errs:
        print("ERRORE", e)
    n = len(doc.get("indicators") or [])
    print(f"{n} indicatori controllati, {len(errs)} errori")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
