#!/usr/bin/env python3
"""Valida una scheda di analisi di processo e opportunità di digitalizzazione (JSON).

Uso (dalla radice del repo): python3 digital-process-designer/scripts/validate_process.py process.json
Controlla la forma e le regole di non-invenzione (nessun KPI, tempo o beneficio inventato,
nessuna scelta, nessuna garanzia); NON giudica se la mappa AS-IS è fedele, se i valori sono
corretti o se un'opzione è realizzabile: serve revisione umana. Vocabolario di stati: skills-core 0.4.0.
"""
import json, math, re, sys

STATUSES = ["VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI",
            "IPOTESI", "PROPOSTA", "DECISIONE_APPROVATA", "MANCANTE", "NON_APPLICABILE"]
OUTCOMES = ["COMPLETO", "PARZIALE", "BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI"]
REVIEW_STATUSES = ["PROPOSTA", "DECISIONE_APPROVATA"]
# Processi, passi, colli di bottiglia, KPI, vincoli, rischi: osservazioni (PROPOSTA e DECISIONE_APPROVATA riservati a requisiti, target, opzioni e scheda)
OBSERVATION_STATUSES = [s for s in STATUSES if s not in ("PROPOSTA", "DECISIONE_APPROVATA")]
ASSUMPTION_STATUSES = ["IPOTESI", "DICHIARATO", "DA_CONFERMARE", "VERIFICATO", "NON_VERIFICABILE"]
VALUE_STATUSES = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE"}
PERIODLESS_STATUSES = {"DICHIARATO", "DA_CONFERMARE"}
NO_RESOLUTION = {"VERIFICATO", "NON_APPLICABILE", "DECISIONE_APPROVATA"}
INCOMPLETE = {"MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI"}
KPI_CATEGORIES = ["tempo_ciclo", "volume", "errori", "costo", "qualita", "altro"]
CONSTRAINT_CATEGORIES = ["normativo", "tempi", "budget", "organizzativo", "tecnico", "altro"]
OPTION_TYPES = ["semplificazione", "automazione", "semplificazione_e_automazione", "non_intervenire", "altro"]
REQ_STATUSES = ["PROPOSTA", "DICHIARATO", "DA_CONFERMARE", "DECISIONE_APPROVATA"]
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
                  "implementata", "deployed", "modifica_applicata", "automazione_avviata",
                  # benefici e risparmi non misurati: nessuna cifra inventata
                  "beneficio_atteso", "expected_benefit", "risparmio_atteso", "expected_savings", "tempo_risparmiato",
                  "time_saved", "risparmio", "savings",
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
    """Regole comuni di stato per processi, passi, colli di bottiglia, KPI, vincoli, rischi, ipotesi e requisiti."""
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


def _text_list_or_null(errs, tag, name, v):
    """Elenco di testi reali oppure null (mai elenco vuoto né segnaposto)."""
    if v is None:
        return
    if not isinstance(v, list) or not v or any(not _real_text(x) for x in v):
        errs.append(f"{tag}: {name} deve essere null oppure un elenco non vuoto di testi reali (mai segnaposto)")


def validate(doc):
    errs = []
    for k in _forbidden(doc):
        errs.append(f"chiave vietata '{k}': nessuna garanzia, conformità attestata, attivazione automatica, beneficio non misurato "
                    "né conclusione di merito (scelta, raccomandazione, punteggio, classifica): la scelta spetta al committente")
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

    processes = doc.get("processes")
    if not isinstance(processes, list) or not processes:
        return errs + ["processes: elenco non vuoto richiesto (se non ci sono dati, un processo MANCANTE con steps vuoto)"]
    sections = {}
    for name in ("bottlenecks", "kpis", "targets", "requirements", "constraints", "options"):
        v = doc.get(name) if doc.get(name) is not None else []
        if not isinstance(v, list):
            errs.append(f"{name}: deve essere un elenco (anche vuoto)")
            v = []
        sections[name] = v
    bottlenecks, kpis, targets, requirements, constraints, options = (
        sections[n] for n in ("bottlenecks", "kpis", "targets", "requirements", "constraints", "options"))

    all_ids = set()
    all_statuses, essential, any_unexamined = [], [], False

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

    proc_ids, step_ids, step_proc = set(), set(), {}
    steps_incomplete_fields = False
    process_without_steps = False
    for p in processes:
        if isinstance(p, dict):
            if p.get("id"):
                proc_ids.add(p["id"])
            for s in p.get("steps") or []:
                if isinstance(s, dict) and s.get("id"):
                    step_ids.add(s["id"])
                    step_proc[s["id"]] = p.get("id")
    for p in processes:
        if not isinstance(p, dict):
            errs.append("processes: ogni elemento deve essere un oggetto")
            continue
        ptag = p.get("id") or "?"
        new_id(ptag, p.get("id"))
        if not _real_text(p.get("title")):
            errs.append(f"{ptag}: title mancante")
        good = collect_ev(ptag, p)
        st = _check_status(errs, ptag, p, good, OBSERVATION_STATUSES)
        all_statuses.append(st); essential.append(st)
        steps = p.get("steps")
        if not isinstance(steps, list):
            errs.append(f"{ptag}: steps deve essere un elenco (anche vuoto)")
            continue
        if not steps:
            process_without_steps = True
        for s in steps:
            if not isinstance(s, dict):
                errs.append(f"{ptag}: ogni passo deve essere un oggetto")
                continue
            stag = s.get("id") or "?"
            new_id(stag, s.get("id"))
            if not _real_text(s.get("description")):
                errs.append(f"{stag}: description mancante")
            for name in ("actors", "inputs", "outputs", "controls", "exceptions"):
                _text_list_or_null(errs, stag, name, s.get(name))
            if any(s.get(n) is None for n in ("actors", "inputs", "outputs")):
                steps_incomplete_fields = True
            good = collect_ev(stag, s)
            ss = _check_status(errs, stag, s, good, OBSERVATION_STATUSES)
            all_statuses.append(ss); essential.append(ss)

    for b in bottlenecks:
        if not isinstance(b, dict):
            errs.append("bottlenecks: ogni elemento deve essere un oggetto")
            continue
        tag = b.get("id") or "?"
        new_id(tag, b.get("id"))
        if not _real_text(b.get("description")):
            errs.append(f"{tag}: description mancante")
        _id_list(errs, tag, "step_refs", b.get("step_refs"), step_ids, 1)
        good = collect_ev(tag, b)
        all_statuses.append(_check_status(errs, tag, b, good, OBSERVATION_STATUSES))
    kpi_ids = {k.get("id") for k in kpis if isinstance(k, dict) and k.get("id")}
    for b in bottlenecks:
        if isinstance(b, dict):
            _id_list(errs, b.get("id") or "?", "related_kpis", b.get("related_kpis") if b.get("related_kpis") is not None else [], kpi_ids)

    kpi_by_id, any_value = {}, False
    for k in kpis:
        if not isinstance(k, dict):
            errs.append("kpis: ogni elemento deve essere un oggetto")
            continue
        tag = k.get("id") or "?"
        new_id(tag, k.get("id"))
        kpi_by_id[k.get("id")] = k
        if not _real_text(k.get("title")):
            errs.append(f"{tag}: title mancante")
        if k.get("category") not in KPI_CATEGORIES:
            errs.append(f"{tag}: category non valida {k.get('category')!r}: ammesse {_fmt(KPI_CATEGORIES)}")
        for name in ("definition", "numerator", "denominator"):
            _text_or_null(errs, tag, name, k.get(name))
        if k.get("process_ref") not in proc_ids:
            errs.append(f"{tag}: process_ref a id inesistente '{k.get('process_ref')}'")
        sr = k.get("step_ref")
        if sr is not None and (sr not in step_ids or step_proc.get(sr) != k.get("process_ref")):
            errs.append(f"{tag}: step_ref '{sr}' inesistente o non appartenente al processo {k.get('process_ref')}")
        good = collect_ev(tag, k)
        st = _check_status(errs, tag, k, good, OBSERVATION_STATUSES)
        if _check_value(errs, tag, k, st, True, True):
            any_value = True
        all_statuses.append(st); essential.append(st)

    for t in targets:
        if not isinstance(t, dict):
            errs.append("targets: ogni elemento deve essere un oggetto")
            continue
        tag = t.get("id") or "?"
        new_id(tag, t.get("id"))
        base = kpi_by_id.get(t.get("kpi_ref"))
        if base is None:
            errs.append(f"{tag}: kpi_ref a id inesistente '{t.get('kpi_ref')}' (un target si riferisce a un KPI di baseline)")
        st = t.get("status")
        if st not in ("PROPOSTA", "DECISIONE_APPROVATA"):
            errs.append(f"{tag}: un target ha status PROPOSTA o DECISIONE_APPROVATA, non {st!r}")
        if st == "DECISIONE_APPROVATA" and not _ref_ok(t.get("decision_ref")):
            errs.append(f"{tag}: DECISIONE_APPROVATA richiede decision_ref con reference e date; senza decisione approvata dall'utente lo stato è PROPOSTA")
        val, unit, per = t.get("value"), t.get("unit"), t.get("period")
        _text_or_null(errs, tag, "unit", unit)
        _text_or_null(errs, tag, "planning_source", t.get("planning_source"))
        if per is not None:
            if (not isinstance(per, dict) or not DATE.match(str(per.get("from", "")))
                    or not DATE.match(str(per.get("to", "")))):
                errs.append(f"{tag}: period deve essere null oppure {{\"from\", \"to\"}} con date AAAA, AAAA-MM o AAAA-MM-GG")
            elif _bounds(per["from"], False) > _bounds(per["to"], True):
                errs.append(f"{tag}: period.from successiva a period.to")
        if val is not None:
            if not _is_num(val) or val < 0:
                errs.append(f"{tag}: value deve essere un numero finito >= 0 oppure null (mai testo o segnaposto)")
            else:
                if isinstance(unit, str) and unit.strip().lower() in PERCENT_UNITS and val > 100:
                    errs.append(f"{tag}: value {val} oltre 100 con unità percentuale")
                if not _real_text(unit):
                    errs.append(f"{tag}: value valorizzato richiede unit (unità di misura)")
                if base is not None and _real_text(base.get("unit")) and unit != base.get("unit"):
                    errs.append(f"{tag}: unit diversa da quella del KPI di baseline {t.get('kpi_ref')}: target e baseline sono confrontabili solo con la stessa unità")
        if (val is not None or per is not None) and not _real_text(t.get("planning_source")):
            errs.append(f"{tag}: target o periodo valorizzati richiedono planning_source (chi, dove, quando lo ha concordato o indicato); altrimenti null")
        if val is None and not _real_text(t.get("resolution")):
            errs.append(f"{tag}: target senza value richiede resolution (il dato o la decisione che lo fisserebbe)")

    req_ids = {r.get("id") for r in requirements if isinstance(r, dict) and r.get("id")}
    target_pool = step_ids | {b.get("id") for b in bottlenecks if isinstance(b, dict)}
    for r in requirements:
        if not isinstance(r, dict):
            errs.append("requirements: ogni elemento deve essere un oggetto")
            continue
        tag = r.get("id") or "?"
        new_id(tag, r.get("id"))
        if not _real_text(r.get("description")):
            errs.append(f"{tag}: description mancante")
        if not _real_text(r.get("verification")):
            errs.append(f"{tag}: verification richiesta (un requisito senza modo di verifica non è verificabile: non registrarlo)")
        _id_list(errs, tag, "addresses", r.get("addresses"), target_pool, 1)
        good = collect_ev(tag, r)
        s = _check_status(errs, tag, r, good, REQ_STATUSES)
        if s in INCOMPLETE:
            all_statuses.append(s)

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

    for o in options:
        if not isinstance(o, dict):
            errs.append("options: ogni elemento deve essere un oggetto")
            continue
        tag = o.get("id") or "?"
        new_id(tag, o.get("id"))
        if not _real_text(o.get("title")):
            errs.append(f"{tag}: title mancante")
        otype = o.get("type")
        if otype not in OPTION_TYPES:
            errs.append(f"{tag}: type non valido {otype!r}: ammessi {_fmt(OPTION_TYPES)}")
        if not _real_text(o.get("description")):
            errs.append(f"{tag}: description deve essere un testo reale")
        st = o.get("status")
        if st not in ("PROPOSTA", "DECISIONE_APPROVATA"):
            errs.append(f"{tag}: un'opzione ha status PROPOSTA o DECISIONE_APPROVATA, non {st!r} (la scheda non sceglie e non avvia automazioni)")
        if st == "DECISIONE_APPROVATA" and not _ref_ok(o.get("decision_ref")):
            errs.append(f"{tag}: DECISIONE_APPROVATA richiede decision_ref con reference e date; senza decisione approvata dall'utente lo stato è PROPOSTA")
        for name in ("title", "description"):
            _merit(errs, tag, name, o.get(name))
        _id_list(errs, tag, "addresses", o.get("addresses"), target_pool, 0 if otype == "non_intervenire" else 1)
        _id_list(errs, tag, "requirements_refs", o.get("requirements_refs") if o.get("requirements_refs") is not None else [], req_ids)
        _id_list(errs, tag, "constraints_refs", o.get("constraints_refs") if o.get("constraints_refs") is not None else [], con_ids)
        _id_list(errs, tag, "kpi_refs", o.get("kpi_refs") if o.get("kpi_refs") is not None else [], kpi_ids)
        ac = o.get("acceptance_criteria")
        if not isinstance(ac, list) or any(not _real_text(x) for x in ac) or (not ac and otype != "non_intervenire"):
            errs.append(f"{tag}: acceptance_criteria deve essere un elenco di criteri reali (vuoto ammesso solo per non_intervenire)")
        ver = o.get("verification")
        if not _real_text(ver) and not (ver is None and otype == "non_intervenire"):
            errs.append(f"{tag}: verification deve essere un testo reale (come si controllerà l'effetto), null ammesso solo per non_intervenire")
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

    # coerenza dell'esito con il contenuto
    if outcome == "COMPLETO":
        if perimeter_unknown:
            errs.append("outcome COMPLETO incompatibile con perimetro ignoto (perimetro null): usare PARZIALE o BLOCCATO_DA_DATI")
        bad = sorted({s for s in all_statuses if s in INCOMPLETE})
        if bad:
            errs.append(f"outcome COMPLETO incompatibile con elementi {_fmt(bad)}: usare PARZIALE, BLOCCATO_DA_DATI o BLOCCATO_DA_FONTI")
        if "IPOTESI" in essential:
            errs.append("outcome COMPLETO incompatibile con processi, passi, KPI o vincoli soltanto IPOTESI")
        if any_unexamined:
            errs.append("outcome COMPLETO incompatibile con evidenze non esaminate (examined false)")
        if process_without_steps:
            errs.append("outcome COMPLETO richiede almeno un passo AS-IS per ogni processo")
        if steps_incomplete_fields:
            errs.append("outcome COMPLETO richiede attori, input e output (non null) per ogni passo AS-IS")
        if not any_value:
            errs.append("outcome COMPLETO richiede almeno un KPI di baseline con value fornito")
        if not requirements:
            errs.append("outcome COMPLETO richiede almeno un requisito TO-BE verificabile")
        if len([o for o in options if isinstance(o, dict)]) < 2:
            errs.append("outcome COMPLETO richiede almeno due opzioni a confronto (ad esempio semplificazione, automazione, non intervenire)")
    if outcome == "BLOCCATO_DA_FONTI" and not any(s in ("NON_VERIFICABILE", "CONFLITTO_FONTI") for s in all_statuses):
        errs.append("outcome BLOCCATO_DA_FONTI richiede almeno un elemento NON_VERIFICABILE o CONFLITTO_FONTI")
    if outcome == "BLOCCATO_DA_DATI":
        usable = any(s in ("VERIFICATO", "DICHIARATO", "DA_CONFERMARE")
                     for s in (p.get("status") for p in processes if isinstance(p, dict)))
        if not (perimeter_unknown or "MANCANTE" in all_statuses or not usable):
            errs.append("outcome BLOCCATO_DA_DATI richiede perimetro null, un elemento MANCANTE o nessun processo VERIFICATO, DICHIARATO o DA_CONFERMARE")
    return errs


def main(argv):
    if len(argv) != 2:
        print("Uso: validate_process.py process.json")
        return 2
    with open(argv[1], encoding="utf-8") as f:
        doc = json.load(f)
    errs = validate(doc)
    for e in errs:
        print("ERRORE", e)
    print(f"{len(doc.get('processes') or [])} processi e {len(doc.get('options') or [])} opzioni controllati, {len(errs)} errori")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
