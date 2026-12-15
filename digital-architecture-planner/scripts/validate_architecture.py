#!/usr/bin/env python3
"""Valida una scheda di requisiti e opzioni di architettura digitale (JSON).

Uso (dalla radice del repo): python3 digital-architecture-planner/scripts/validate_architecture.py architecture.json
Controlla la forma e le regole di non-invenzione (nessuna scelta, nessuna garanzia,
nessun fornitore imposto); NON giudica se i requisiti sono corretti, se le fonti dicono
davvero ciò che è registrato, né se un'opzione è tecnicamente fattibile: serve la
verifica di specialisti. Vocabolario di stati: skills-core 0.4.0.
"""
import json, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from digital_common import (  # noqa: E402  (copia identica di scripts/digital_common.py)
    STATUSES, OUTCOMES, REVIEW_STATUSES, OBSERVATION_STATUSES, VALUE_STATUSES, PERIODLESS_STATUSES, NO_RESOLUTION,
    INCOMPLETE, RESULT_STATUSES, SOURCE_OBSTACLES, EVIDENCE_TYPES, DOCUMENTARY, PERCENT_UNITS, DATE, PLACEHOLDERS,
    fmt as _fmt, is_num as _is_num, is_placeholder as _is_placeholder, real_text as _real_text,
    text_or_null as _text_or_null, ref_ok as _ref_ok, bounds as _bounds, forbidden, third_party,
    check_evidence as _check_evidence, check_status as _check_status, check_text_figures, check_header,
    check_refused_and_questions, check_outcome_precedence, check_outcome_reason, check_review, complete_states,
    normative_hypothesis,
)

ASSUMPTION_STATUSES = ["IPOTESI", "DICHIARATO", "DA_CONFERMARE", "VERIFICATO", "NON_VERIFICABILE"]
CRITERIA_STATUSES = ["DICHIARATO", "DA_CONFERMARE", "PROPOSTA", "DECISIONE_APPROVATA", "MANCANTE"]
REQ_CATEGORIES = ["capacita", "integrazione", "dati", "interoperabilita", "sicurezza", "accessibilita",
                  "prestazioni", "continuita", "altro"]
CONSTRAINT_CATEGORIES = ["normativo", "budget", "tempi", "tecnico", "organizzativo", "contrattuale", "altro"]
OPTION_TYPES = ["make", "buy", "ibrido", "mantenere_esistente", "non_intervenire", "altro"]
HORIZON_UNITS = ["anni", "mesi"]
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


def _merit(errs, tag, name, v):
    if isinstance(v, str):
        m = MERIT.search(v)
        if m:
            errs.append(f"{tag}: {name} contiene una conclusione di merito ('{m.group(0)}'): la scheda descrive opzioni, "
                        "vincoli e ipotesi, non raccomanda né classifica; la scelta spetta al committente")


def _check_value(errs, tag, it, st, need_period, verified_needs_value):
    """value / unit / source (/ period): null se non fornito, mai segnaposto né 0 inventato. Restituisce True se value fornito."""
    val, unit, src = it.get("value"), it.get("unit"), it.get("source")
    per = it.get("period") if need_period else None
    # horizon: durata dichiarata nella fonte («su tre anni») senza date di inizio e fine; ammessa al posto di period
    horizon = it.get("horizon") if need_period else None
    if horizon is not None:
        if (not isinstance(horizon, dict) or not _is_num(horizon.get("value")) or horizon["value"] <= 0
                or horizon.get("unit") not in HORIZON_UNITS):
            errs.append(f"{tag}: horizon deve essere null oppure {{\"value\": numero > 0, \"unit\": {' | '.join(HORIZON_UNITS)}}}")
        elif it.get("value") is None:
            errs.append(f"{tag}: horizon ammesso solo con un value (l'orizzonte del costo indicato dalla fonte)")
    _text_or_null(errs, tag, "unit", unit)
    _text_or_null(errs, tag, "source", src)
    check_text_figures(errs, tag, "source", src)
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
    if need_period and per is None and horizon is None and st not in PERIODLESS_STATUSES:
        errs.append(f"{tag}: value valorizzato richiede period (periodo di riferimento) oppure horizon (durata scritta nella fonte, "
                    "ad esempio {\"value\": 3, \"unit\": \"anni\"}); period e horizon null sono ammessi solo per una cifra "
                    "DICHIARATO o DA_CONFERMARE senza periodo indicato (mai VERIFICATO)")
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
    for k in forbidden(doc, FORBIDDEN_KEYS):
        errs.append(f"chiave vietata '{k}': nessuna garanzia, conformità attestata, attivazione automatica né conclusione di merito "
                    "(scelta, raccomandazione, punteggio, classifica): la scelta spetta al committente")
    check_header(errs, doc)
    perimeter_unknown = doc.get("perimetro") is None
    refused = check_refused_and_questions(errs, doc)
    check_review(errs, doc)
    outcome = doc.get("outcome")
    check_outcome_reason(errs, doc, outcome)

    requirements = doc.get("requirements")
    if not isinstance(requirements, list):
        return errs + ["requirements: elenco richiesto (se non ci sono dati, un requisito MANCANTE con value null)"]
    if not requirements and not (refused and outcome == "BLOCCATO_DA_DATI"):
        return errs + ["requirements: elenco non vuoto richiesto (se non ci sono dati, un requisito MANCANTE con value null; "
                       "vuoto solo nella scheda minima di una richiesta rifiutata, con esito BLOCCATO_DA_DATI)"]
    sections = {}
    for name in ("constraints", "gaps", "criteria", "options"):
        v = doc.get(name) if doc.get(name) is not None else []
        if not isinstance(v, list):
            errs.append(f"{name}: deve essere un elenco (anche vuoto)")
            v = []
        sections[name] = v
    constraints, gaps, criteria, options = (sections[n] for n in ("constraints", "gaps", "criteria", "options"))

    all_ids = set()
    all_statuses, any_unexamined = [], False
    unverifiable_reqs = 0
    # per COMPLETO: requisiti e vincoli sono scelte o dichiarazioni dell'organizzazione (anche DICHIARATO);
    # TCO e lacune sullo stato attuale sono fatti (VERIFICATO)
    choices, facts, any_third = [], [], False
    gaps_without_req = []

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
        check_text_figures(errs, tag, "title", r.get("title"))
        check_text_figures(errs, tag, "description", r.get("description"))
        if r.get("category") not in REQ_CATEGORIES:
            errs.append(f"{tag}: category non valida {r.get('category')!r}: ammesse {_fmt(REQ_CATEGORIES)}")
        _text_or_null(errs, tag, "description", r.get("description"))
        _text_or_null(errs, tag, "verification", r.get("verification"))
        if r.get("verification") is None:
            unverifiable_reqs += 1
        good = collect_ev(tag, r)
        st = _check_status(errs, tag, r, good, OBSERVATION_STATUSES)
        _check_value(errs, tag, r, st, False, False)
        all_statuses.append(st)
        choices.append((tag, st, r)); any_third = any_third or third_party(r)

    con_ids = {c.get("id") for c in constraints if isinstance(c, dict) and c.get("id")}
    for c in constraints:
        if not isinstance(c, dict):
            errs.append("constraints: ogni elemento deve essere un oggetto")
            continue
        tag = c.get("id") or "?"
        new_id(tag, c.get("id"))
        if not _real_text(c.get("description")):
            errs.append(f"{tag}: description mancante")
        check_text_figures(errs, tag, "description", c.get("description"))
        if c.get("category") not in CONSTRAINT_CATEGORIES:
            errs.append(f"{tag}: category non valida {c.get('category')!r}: ammesse {_fmt(CONSTRAINT_CATEGORIES)}")
        good = collect_ev(tag, c)
        st = _check_status(errs, tag, c, good, OBSERVATION_STATUSES)
        _check_value(errs, tag, c, st, False, False)
        all_statuses.append(st)
        choices.append((tag, st, c)); any_third = any_third or third_party(c)

    for g in gaps:
        if not isinstance(g, dict):
            errs.append("gaps: ogni elemento deve essere un oggetto")
            continue
        tag = g.get("id") or "?"
        new_id(tag, g.get("id"))
        if not _real_text(g.get("description")):
            errs.append(f"{tag}: description mancante")
        check_text_figures(errs, tag, "description", g.get("description"))
        good = collect_ev(tag, g)
        gs = _check_status(errs, tag, g, good, OBSERVATION_STATUSES)
        # lacuna sullo stato attuale senza requisito ancora noto (tema 9): elenco vuoto ammesso solo per uno stato
        # attuale DICHIARATO o VERIFICATO, con resolution che chiede il requisito; impedisce COMPLETO
        rel = g.get("related_requirements")
        if isinstance(rel, list) and not rel and gs in ("DICHIARATO", "VERIFICATO"):
            gaps_without_req.append(tag)
            if not _real_text(g.get("resolution")):
                errs.append(f"{tag}: lacuna senza requisito collegato: resolution richiesta (il requisito da definire)")
        else:
            _id_list(errs, tag, "related_requirements", rel, req_ids, 1)
        all_statuses.append(gs)
        facts.append((tag, gs, g)); any_third = any_third or third_party(g)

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
        # targets_requirements: requisiti che l'opzione intende coprire (non un giudizio di soddisfacimento)
        if "satisfies_requirements" in o:
            errs.append(f"{tag}: satisfies_requirements non è più ammesso (giudizio tecnico implicito senza evidenza): "
                        "usare targets_requirements, i requisiti che l'opzione intende coprire")
        _id_list(errs, tag, "targets_requirements", o.get("targets_requirements"), req_ids)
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
            all_statuses.append(ts)
            facts.append((ttag, ts, tco)); any_third = any_third or third_party(tco)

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

    # coerenza dell'esito con il contenuto (precedenza comune, contratto comune «Esiti»):
    # un risultato è un requisito VERIFICATO, DICHIARATO o DA_CONFERMARE
    has_result = any(st in RESULT_STATUSES for st in (r.get("status") for r in requirements if isinstance(r, dict)))
    obstacle = any(s in SOURCE_OBSTACLES for s in all_statuses) or any_unexamined
    check_outcome_precedence(errs, outcome, has_result, obstacle, perimeter_unknown,
                             "requisiti VERIFICATO, DICHIARATO o DA_CONFERMARE")
    if outcome == "COMPLETO":
        if perimeter_unknown:
            errs.append("outcome COMPLETO incompatibile con perimetro ignoto (perimetro null): usare PARZIALE o BLOCCATO_DA_DATI")
        bad = sorted({s for s in all_statuses if s in INCOMPLETE})
        if bad:
            errs.append(f"outcome COMPLETO incompatibile con elementi {_fmt(bad)}: usare PARZIALE, BLOCCATO_DA_DATI o BLOCCATO_DA_FONTI")
        # requisiti e vincoli: scelte o dichiarazioni (anche DICHIARATO); un vincolo normativo IPOTESI con rinvio
        # allo specialista non impedisce COMPLETO; un requisito IPOTESI sì
        complete_states(errs, "requisiti e vincoli (IPOTESI ammessa solo per un vincolo normativo con rinvio allo specialista "
                        "nella resolution)", choices, {"VERIFICATO", "DICHIARATO", "NON_APPLICABILE"}, normative_hypothesis)
        if any_unexamined:
            errs.append("outcome COMPLETO incompatibile con evidenze non esaminate (examined false)")
        if unverifiable_reqs:
            errs.append("outcome COMPLETO richiede un criterio di verifica (verification) per ogni requisito")
        if len([o for o in options if isinstance(o, dict)]) < 2:
            errs.append("outcome COMPLETO richiede almeno due opzioni a confronto (incluso non intervenire o mantenere l'esistente)")
        if not crit_statuses or any(s not in ("DICHIARATO", "DECISIONE_APPROVATA") for s in crit_statuses):
            errs.append("outcome COMPLETO richiede criteri di confronto tutti DICHIARATO o DECISIONE_APPROVATA (con riferimento)")
        complete_states(errs, "TCO e lacune sullo stato attuale (fatti)", facts, {"VERIFICATO", "NON_APPLICABILE"})
        if any_third:
            errs.append("outcome COMPLETO incompatibile con dichiarazioni di terzi (declared_ref.third_party true): serve il documento")
        if gaps_without_req:
            errs.append("outcome COMPLETO incompatibile con lacune senza requisito collegato: " + _fmt(gaps_without_req))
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
