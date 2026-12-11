#!/usr/bin/env python3
"""Valida una scheda di requisiti e opzioni di architettura digitale (JSON).

Uso (dalla radice del repo): python3 digital-architecture-planner/scripts/validate_architecture.py architecture.json
Controlla la forma e le regole di non-invenzione (nessuna scelta, nessuna garanzia,
nessun fornitore imposto); NON giudica se i requisiti sono corretti, se le fonti dicono
davvero ciò che è registrato, né se un'opzione è tecnicamente fattibile: serve la
verifica di specialisti. Vocabolario di stati: skills-core 0.4.0.
"""
import json, math, re, sys

STATUSES = ["VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI",
            "IPOTESI", "PROPOSTA", "DECISIONE_APPROVATA", "MANCANTE", "NON_APPLICABILE"]
OUTCOMES = ["COMPLETO", "PARZIALE", "BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI"]
REVIEW_STATUSES = ["PROPOSTA", "DECISIONE_APPROVATA"]
# Requisiti, vincoli, lacune, rischi, TCO: osservazioni (PROPOSTA e DECISIONE_APPROVATA riservati a opzioni, criteri e scheda)
OBSERVATION_STATUSES = [s for s in STATUSES if s not in ("PROPOSTA", "DECISIONE_APPROVATA")]
ASSUMPTION_STATUSES = ["IPOTESI", "DICHIARATO", "DA_CONFERMARE", "VERIFICATO", "NON_VERIFICABILE"]
CRITERIA_STATUSES = ["DICHIARATO", "DA_CONFERMARE", "PROPOSTA", "DECISIONE_APPROVATA", "MANCANTE"]
VALUE_STATUSES = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE"}
PERIODLESS_STATUSES = {"DICHIARATO", "DA_CONFERMARE"}
NO_RESOLUTION = {"VERIFICATO", "NON_APPLICABILE", "DECISIONE_APPROVATA"}
INCOMPLETE = {"MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI"}
REQ_CATEGORIES = ["capacita", "integrazione", "dati", "interoperabilita", "sicurezza", "accessibilita",
                  "prestazioni", "continuita", "altro"]
CONSTRAINT_CATEGORIES = ["normativo", "budget", "tempi", "tecnico", "organizzativo", "contrattuale", "altro"]
OPTION_TYPES = ["make", "buy", "ibrido", "mantenere_esistente", "non_intervenire", "altro"]
EVIDENCE_TYPES = ["documento", "export_sistema", "report", "dichiarazione", "altro"]
DOCUMENTARY = {"documento", "export_sistema", "report"}
PERCENT_UNITS = {"%", "percentuale", "percento"}
DATE = re.compile(r"^\d{4}(-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01]))?)?$")
PLACEHOLDERS = {"", "tbd", "tba", "n/d", "nd", "n.d.", "na", "n/a", "?", "??", "-", "--", "xxx",
                "non indicato", "non specificato", "da definire", "da decidere", "non definito", "non noto",
                "ignoto", "unknown", "todo", "null", "none"}
FORBIDDEN_KEYS = {"garanzia_esito", "garanzia_risultato", "guaranteed_outcome", "success_guarantee",
                  "roi_garantito", "guaranteed_roi", "risultato_garantito", "conformita_attestata", "conformita",
                  "compliance_attested", "attested_compliance", "certificazione", "certificato", "certified",
                  "conforme", "compliant", "attivata", "activated", "auto_start", "attivazione_automatica",
                  "implementata", "deployed", "modifica_applicata",
                  # conclusioni di merito: la scheda non sceglie, non classifica, non raccomanda
                  "scelta", "scelta_finale", "opzione_scelta", "selected", "selected_option", "chosen",
                  "raccomandata", "opzione_raccomandata", "recommended", "recommendation", "raccomandazione",
                  "preferita", "preferred", "fornitore_scelto", "selected_vendor", "vincitore", "winner",
                  "punteggio", "punteggio_totale", "score", "total_score", "ranking", "classifica", "rank"}
# Frasi di merito vietate nei campi descrittivi delle opzioni (la scheda non raccomanda né classifica)
MERIT = re.compile(r"\b(raccomand\w*|consigli\w*|consiglia\w*|preferibil\w*|conviene|migliore|ottimale|"
                   r"vincent\w*|da adottare|da scegliere|piu adatt\w+|più adatt\w+)\b", re.IGNORECASE)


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


def _merit(errs, tag, name, v):
    if isinstance(v, str):
        m = MERIT.search(v)
        if m:
            errs.append(f"{tag}: {name} contiene una conclusione di merito ('{m.group(0)}'): la scheda descrive opzioni, "
                        "vincoli e ipotesi, non raccomanda né classifica; la scelta spetta al committente")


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
    parts = d.split("-")
    if len(parts) == 1:
        return d + ("-12-31" if end else "-01-01")
    if len(parts) == 2:
        return d + ("-31" if end else "-01")
    return d


def _check_evidence(errs, tag, ev):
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
    """Regole comuni di stato per requisiti, vincoli, lacune, rischi, TCO, ipotesi e criteri."""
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
        if it.get("value") is not None:
            errs.append(f"{tag}: CONFLITTO_FONTI richiede value null (non si sceglie una delle due fonti)")
    if st == "NON_APPLICABILE" and not _real_text(it.get("reason")):
        errs.append(f"{tag}: NON_APPLICABILE richiede reason (motivazione)")
    if st == "DECISIONE_APPROVATA" and not _ref_ok(it.get("decision_ref")):
        errs.append(f"{tag}: DECISIONE_APPROVATA richiede decision_ref con reference e date; senza decisione approvata dall'utente lo stato è PROPOSTA")
    if st not in NO_RESOLUTION and not _real_text(it.get("resolution")):
        errs.append(f"{tag}: status {st} richiede resolution (il dato o la fonte che lo risolverebbe)")
    return st


def _check_value(errs, tag, it, st, need_period, verified_needs_value):
    """value / unit / source (/ period): null se non fornito, mai segnaposto né 0 inventato. Restituisce True se value fornito."""
    val, unit, src = it.get("value"), it.get("unit"), it.get("source")
    per = it.get("period") if need_period else None
    _text_or_null(errs, tag, "unit", unit)
    _text_or_null(errs, tag, "source", src)
    if per is not None:
        if (not isinstance(per, dict) or not DATE.match(str(per.get("from", "")))
                or not DATE.match(str(per.get("to", "")))):
            errs.append(f"{tag}: period deve essere null oppure {{\"from\", \"to\"}} con date AAAA, AAAA-MM o AAAA-MM-GG")
        elif _bounds(per["from"], False) > _bounds(per["to"], True):
            errs.append(f"{tag}: period.from successiva a period.to")
    if val is None:
        if st == "VERIFICATO" and verified_needs_value:
            errs.append(f"{tag}: VERIFICATO richiede un value (senza valore è MANCANTE o NON_VERIFICABILE)")
        return False
    if not _is_num(val) or val < 0:
        errs.append(f"{tag}: value deve essere un numero finito >= 0 oppure null (mai testo o segnaposto)")
        return True
    if isinstance(unit, str) and unit.strip().lower() in PERCENT_UNITS and val > 100:
        errs.append(f"{tag}: value {val} oltre 100 con unità percentuale")
    if st is not None and st not in VALUE_STATUSES:
        errs.append(f"{tag}: value valorizzato non ammesso con status {st}: ammessi {_fmt(sorted(VALUE_STATUSES))}; altrimenti null")
    if not _real_text(unit):
        errs.append(f"{tag}: value valorizzato richiede unit (unità di misura)")
    if not _real_text(src):
        errs.append(f"{tag}: value valorizzato richiede source (fonte del dato)")
    if need_period and per is None and st not in PERIODLESS_STATUSES:
        errs.append(f"{tag}: value valorizzato richiede period (periodo di riferimento); "
                    "period null è ammesso solo per una cifra DICHIARATO o DA_CONFERMARE senza periodo indicato (mai VERIFICATO)")
    return True


def _id_list(errs, tag, name, v, valid, minimum=0):
    """Elenco di id che devono esistere in `valid`."""
    if not isinstance(v, list):
        errs.append(f"{tag}: {name} deve essere un elenco (anche vuoto)")
        return []
    if len(v) < minimum:
        errs.append(f"{tag}: {name} richiede almeno {minimum} id esistente")
    for r in v:
        if r not in valid:
            errs.append(f"{tag}: {name} a id inesistente '{r}'")
    return v


def validate(doc):
    errs = []
    for k in _forbidden(doc):
        errs.append(f"chiave vietata '{k}': nessuna garanzia, conformità attestata, attivazione automatica né conclusione di merito "
                    "(scelta, raccomandazione, punteggio, classifica): la scelta spetta al committente")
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

    requirements = doc.get("requirements")
    if not isinstance(requirements, list) or not requirements:
        return errs + ["requirements: elenco non vuoto richiesto (se non ci sono dati, un requisito MANCANTE con value null)"]
    sections = {}
    for name in ("constraints", "gaps", "criteria", "options"):
        v = doc.get(name) if doc.get(name) is not None else []
        if not isinstance(v, list):
            errs.append(f"{name}: deve essere un elenco (anche vuoto)")
            v = []
        sections[name] = v
    constraints, gaps, criteria, options = (sections[n] for n in ("constraints", "gaps", "criteria", "options"))

    all_ids = set()
    all_statuses, essential, any_unexamined = [], [], False
    unverifiable_reqs = 0

    def new_id(tag, i):
        if not i or i in all_ids:
            errs.append(f"{tag}: id mancante o duplicato")
        all_ids.add(i)

    def collect_ev(tag, it):
        nonlocal any_unexamined
        good = _check_evidence(errs, tag, it.get("evidence"))
        if any(not e["examined"] for e in good):
            any_unexamined = True
        return good

    req_ids = {r.get("id") for r in requirements if isinstance(r, dict) and r.get("id")}
    for r in requirements:
        if not isinstance(r, dict):
            errs.append("requirements: ogni elemento deve essere un oggetto")
            continue
        tag = r.get("id") or "?"
        new_id(tag, r.get("id"))
        if not _real_text(r.get("title")):
            errs.append(f"{tag}: title mancante")
        if r.get("category") not in REQ_CATEGORIES:
            errs.append(f"{tag}: category non valida {r.get('category')!r}: ammesse {_fmt(REQ_CATEGORIES)}")
        _text_or_null(errs, tag, "description", r.get("description"))
        _text_or_null(errs, tag, "verification", r.get("verification"))
        if r.get("verification") is None:
            unverifiable_reqs += 1
        good = collect_ev(tag, r)
        st = _check_status(errs, tag, r, good, OBSERVATION_STATUSES)
        _check_value(errs, tag, r, st, False, False)
        all_statuses.append(st); essential.append(st)

    con_ids = {c.get("id") for c in constraints if isinstance(c, dict) and c.get("id")}
    for c in constraints:
        if not isinstance(c, dict):
            errs.append("constraints: ogni elemento deve essere un oggetto")
            continue
        tag = c.get("id") or "?"
        new_id(tag, c.get("id"))
        if not _real_text(c.get("description")):
            errs.append(f"{tag}: description mancante")
        if c.get("category") not in CONSTRAINT_CATEGORIES:
            errs.append(f"{tag}: category non valida {c.get('category')!r}: ammesse {_fmt(CONSTRAINT_CATEGORIES)}")
        good = collect_ev(tag, c)
        st = _check_status(errs, tag, c, good, OBSERVATION_STATUSES)
        _check_value(errs, tag, c, st, False, False)
        all_statuses.append(st); essential.append(st)

    for g in gaps:
        if not isinstance(g, dict):
            errs.append("gaps: ogni elemento deve essere un oggetto")
            continue
        tag = g.get("id") or "?"
        new_id(tag, g.get("id"))
        if not _real_text(g.get("description")):
            errs.append(f"{tag}: description mancante")
        _id_list(errs, tag, "related_requirements", g.get("related_requirements"), req_ids, 1)
        good = collect_ev(tag, g)
        all_statuses.append(_check_status(errs, tag, g, good, OBSERVATION_STATUSES))

    crit_ids = {c.get("id") for c in criteria if isinstance(c, dict) and c.get("id")}
    crit_statuses = []
    for c in criteria:
        if not isinstance(c, dict):
            errs.append("criteria: ogni elemento deve essere un oggetto")
            continue
        tag = c.get("id") or "?"
        new_id(tag, c.get("id"))
        if not _real_text(c.get("description")):
            errs.append(f"{tag}: description mancante")
        good = collect_ev(tag, c)
        crit_statuses.append(_check_status(errs, tag, c, good, CRITERIA_STATUSES))
    all_statuses += [s for s in crit_statuses if s in INCOMPLETE]

    opt_ids = {o.get("id") for o in options if isinstance(o, dict) and o.get("id")}
    deps = {}
    for o in options:
        if not isinstance(o, dict):
            errs.append("options: ogni elemento deve essere un oggetto")
            continue
        oid = o.get("id")
        tag = oid or "?"
        new_id(tag, oid)
        if not _real_text(o.get("title")):
            errs.append(f"{tag}: title mancante")
        otype = o.get("type")
        if otype not in OPTION_TYPES:
            errs.append(f"{tag}: type non valido {otype!r}: ammessi {_fmt(OPTION_TYPES)}")
        if not _real_text(o.get("description")):
            errs.append(f"{tag}: description deve essere un testo reale")
        st = o.get("status")
        if st not in ("PROPOSTA", "DECISIONE_APPROVATA"):
            errs.append(f"{tag}: un'opzione ha status PROPOSTA o DECISIONE_APPROVATA, non {st!r} (la scheda non sceglie)")
        if st == "DECISIONE_APPROVATA" and not _ref_ok(o.get("decision_ref")):
            errs.append(f"{tag}: DECISIONE_APPROVATA richiede decision_ref con reference e date; senza decisione approvata dall'utente lo stato è PROPOSTA")
        for name in ("title", "description"):
            _merit(errs, tag, name, o.get(name))
        _id_list(errs, tag, "satisfies_requirements", o.get("satisfies_requirements"), req_ids)
        _id_list(errs, tag, "constraints_refs", o.get("constraints_refs"), con_ids)
        gap_ids = {g.get("id") for g in gaps if isinstance(g, dict)}
        _id_list(errs, tag, "gaps_addressed", o.get("gaps_addressed") if o.get("gaps_addressed") is not None else [], gap_ids)
        dep = _id_list(errs, tag, "depends_on", o.get("depends_on") if o.get("depends_on") is not None else [], opt_ids)
        if oid in dep:
            errs.append(f"{tag}: depends_on punta a se stessa")
        deps[oid] = [d for d in dep if d in opt_ids and d != oid]
        ext = o.get("external_dependencies") if o.get("external_dependencies") is not None else []
        if not isinstance(ext, list) or any(not _real_text(x) for x in ext):
            errs.append(f"{tag}: external_dependencies deve essere un elenco di testi reali (anche vuoto, mai segnaposto)")
        vc = o.get("verification_criteria")
        if not isinstance(vc, list) or any(not _real_text(x) for x in vc) or (not vc and otype != "non_intervenire"):
            errs.append(f"{tag}: verification_criteria deve essere un elenco di criteri reali (vuoto ammesso solo per non_intervenire)")
        asm = o.get("assumptions")
        if not isinstance(asm, list) or (not asm and otype != "non_intervenire"):
            errs.append(f"{tag}: assumptions richiede almeno un'ipotesi dichiarata (vuoto ammesso solo per non_intervenire)")
            asm = []
        for a in asm:
            if not isinstance(a, dict):
                errs.append(f"{tag}: ogni ipotesi deve essere un oggetto")
                continue
            atag = a.get("id") or "?"
            new_id(atag, a.get("id"))
            if not _real_text(a.get("description")):
                errs.append(f"{atag}: description mancante")
            _merit(errs, atag, "description", a.get("description"))
            good = collect_ev(atag, a)
            s = _check_status(errs, atag, a, good, ASSUMPTION_STATUSES)
            if s in INCOMPLETE:
                all_statuses.append(s)
        for n in o.get("criteria_notes") or []:
            if (not isinstance(n, dict) or n.get("criterion_ref") not in crit_ids or not _real_text(n.get("note"))):
                errs.append(f"{tag}: criteria_notes richiede criterion_ref a criterio esistente e note reale")
            else:
                _merit(errs, tag, "criteria_notes", n["note"])
        rk = o.get("risks") if o.get("risks") is not None else []
        if not isinstance(rk, list):
            errs.append(f"{tag}: risks deve essere un elenco (anche vuoto)")
            rk = []
        for r in rk:
            if not isinstance(r, dict):
                errs.append(f"{tag}: ogni rischio deve essere un oggetto")
                continue
            rtag = r.get("id") or "?"
            new_id(rtag, r.get("id"))
            if not _real_text(r.get("description")):
                errs.append(f"{rtag}: description mancante")
            _merit(errs, rtag, "description", r.get("description"))
            good = collect_ev(rtag, r)
            all_statuses.append(_check_status(errs, rtag, r, good, OBSERVATION_STATUSES))
        tco = o.get("tco")
        if not isinstance(tco, dict):
            errs.append(f"{tag}: tco richiesto come oggetto (status, value, unit, period, source); senza dati: status MANCANTE e value null")
        else:
            ttag = f"{tag}.tco"
            good = collect_ev(ttag, tco)
            ts = _check_status(errs, ttag, tco, good, OBSERVATION_STATUSES)
            _check_value(errs, ttag, tco, ts, True, True)
            all_statuses.append(ts); essential.append(ts)

    # dipendenze fra opzioni: nessun ciclo
    state = {}

    def visit(n):
        if state.get(n) == 1:
            return True
        if state.get(n) == 2:
            return False
        state[n] = 1
        if any(visit(m) for m in deps.get(n, [])):
            return True
        state[n] = 2
        return False
    if any(visit(n) for n in list(deps)):
        errs.append("depends_on: dipendenze circolari fra opzioni")

    # coerenza dell'esito con il contenuto
    if outcome == "COMPLETO":
        if perimeter_unknown:
            errs.append("outcome COMPLETO incompatibile con perimetro ignoto (perimetro null): usare PARZIALE o BLOCCATO_DA_DATI")
        bad = sorted({s for s in all_statuses if s in INCOMPLETE})
        if bad:
            errs.append(f"outcome COMPLETO incompatibile con elementi {_fmt(bad)}: usare PARZIALE, BLOCCATO_DA_DATI o BLOCCATO_DA_FONTI")
        if "IPOTESI" in essential:
            errs.append("outcome COMPLETO incompatibile con requisiti, vincoli o TCO soltanto IPOTESI")
        if any_unexamined:
            errs.append("outcome COMPLETO incompatibile con evidenze non esaminate (examined false)")
        if unverifiable_reqs:
            errs.append("outcome COMPLETO richiede un criterio di verifica (verification) per ogni requisito")
        if len([o for o in options if isinstance(o, dict)]) < 2:
            errs.append("outcome COMPLETO richiede almeno due opzioni a confronto (incluso non intervenire o mantenere l'esistente)")
        if not crit_statuses or any(s not in ("DICHIARATO", "DECISIONE_APPROVATA") for s in crit_statuses):
            errs.append("outcome COMPLETO richiede criteri di confronto tutti DICHIARATO o DECISIONE_APPROVATA (con riferimento)")
    if outcome == "BLOCCATO_DA_FONTI" and not any(s in ("NON_VERIFICABILE", "CONFLITTO_FONTI") for s in all_statuses):
        errs.append("outcome BLOCCATO_DA_FONTI richiede almeno un elemento NON_VERIFICABILE o CONFLITTO_FONTI")
    if outcome == "BLOCCATO_DA_DATI":
        usable = any(s in ("VERIFICATO", "DICHIARATO", "DA_CONFERMARE")
                     for s in (r.get("status") for r in requirements if isinstance(r, dict)))
        if not (perimeter_unknown or "MANCANTE" in all_statuses or not usable):
            errs.append("outcome BLOCCATO_DA_DATI richiede perimetro null, un elemento MANCANTE o nessun requisito VERIFICATO, DICHIARATO o DA_CONFERMARE")
    return errs


def main(argv):
    if len(argv) != 2:
        print("Uso: validate_architecture.py architecture.json")
        return 2
    with open(argv[1], encoding="utf-8") as f:
        doc = json.load(f)
    errs = validate(doc)
    for e in errs:
        print("ERRORE", e)
    print(f"{len(doc.get('requirements') or [])} requisiti e {len(doc.get('options') or [])} opzioni controllati, {len(errs)} errori")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
