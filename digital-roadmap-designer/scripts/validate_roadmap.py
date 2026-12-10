#!/usr/bin/env python3
"""Valida una roadmap di trasformazione digitale (JSON) rispetto al contratto comune.

Uso: python3 validate_roadmap.py roadmap.json
Controlla la forma e le regole di non-invenzione; NON giudica la qualità delle
priorità o dei benefici, che richiede revisione umana.
Vocabolario di stati: skills-core 0.4.0.
"""
import json, math, re, sys

STATUSES = ["VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI",
            "IPOTESI", "PROPOSTA", "DECISIONE_APPROVATA", "MANCANTE", "NON_APPLICABILE"]
OUTCOMES = ["COMPLETO", "PARZIALE", "BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI"]
ROADMAP_STATUSES = ["PROPOSTA", "DECISIONE_APPROVATA"]
# Stati che non richiedono il dato o la fonte che li risolverebbe (regola del vocabolario)
# Stati per cui acceptance_criteria e verification possono essere null (iniziativa non descritta dall'utente)
NULLABLE_PLAN_STATUSES = {"MANCANTE", "DICHIARATO"}
NO_RESOLUTION = {"VERIFICATO", "NON_APPLICABILE", "DECISIONE_APPROVATA"}
DATE = re.compile(r"^\d{4}(-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01]))?)?$")
FULL_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PLACEHOLDERS = {"", "tbd", "tba", "n/d", "nd", "n.d.", "na", "n/a", "?", "??", "-", "--", "xxx",
                "da definire", "da decidere", "non definito", "non noto", "ignoto", "todo", "null", "none"}
FORBIDDEN_KEYS = {"garanzia_esito", "garanzia_risultato", "guaranteed_outcome", "success_guarantee",
                  "roi_garantito", "guaranteed_roi", "risultato_garantito", "conformita_attestata",
                  "conformita", "compliance_attested", "attested_compliance", "certificazione",
                  "certificato", "certified", "conforme", "compliant"}


def _fmt(values):
    return ", ".join(values)


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _is_placeholder(v):
    return isinstance(v, str) and v.strip().lower() in PLACEHOLDERS


def _text_or_null(errs, tag, name, v):
    """Campo testuale che l'utente può non fornire: null ammesso, mai placeholder."""
    if v is None:
        return
    if not isinstance(v, str) or _is_placeholder(v):
        errs.append(f"{tag}: {name} deve essere un testo reale oppure null (mai placeholder come 'TBD' o 'da definire')")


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


def _decision_ok(ref):
    return (isinstance(ref, dict) and isinstance(ref.get("reference"), str) and ref["reference"].strip()
            and not _is_placeholder(ref["reference"]) and DATE.match(str(ref.get("date", ""))))


def _cycles(graph):
    state, found = {}, []

    def visit(n, stack):
        state[n] = 1
        for m in graph.get(n, []):
            if state.get(m) == 1:
                found.append(" -> ".join(stack[stack.index(m):] + [m]) if m in stack else f"{n} -> {m}")
            elif m not in state:
                visit(m, stack + [m])
        state[n] = 2

    for n in graph:
        if n not in state:
            visit(n, [n])
    return found


def validate(doc):
    errs = []
    for k in _forbidden(doc):
        errs.append(f"chiave vietata '{k}': nessuna garanzia di esito né conformità attestata")
    _text_or_null(errs, "perimetro", "perimetro", doc.get("perimetro"))
    perimeter_unknown = doc.get("perimetro") is None

    rstatus = doc.get("roadmap_status")
    if rstatus not in ROADMAP_STATUSES:
        errs.append(f"roadmap_status non valido {rstatus!r}: ammessi {_fmt(ROADMAP_STATUSES)} "
                    "(la roadmap è PROPOSTA finché non c'è una decisione approvata)")
    if rstatus == "DECISIONE_APPROVATA" and not _decision_ok(doc.get("decision_ref")):
        errs.append("roadmap_status DECISIONE_APPROVATA richiede decision_ref con reference e date (AAAA, AAAA-MM o AAAA-MM-GG)")
    if rstatus == "PROPOSTA" and not doc.get("pending_decisions"):
        errs.append("roadmap PROPOSTA: pending_decisions deve elencare almeno la decisione di approvazione")

    crit = doc.get("criteria")
    crit_approved = False
    if not isinstance(crit, dict) or not isinstance(crit.get("approved"), bool):
        errs.append("criteria.approved: dichiarare true/false se i criteri di priorità sono approvati")
    else:
        crit_approved = crit["approved"]
        if crit_approved and (not crit.get("source") or _is_placeholder(crit.get("source"))):
            errs.append("criteria: criteri approvati richiedono source (chi li ha approvati e dove)")

    outcome = doc.get("outcome")
    if outcome not in OUTCOMES:
        errs.append(f"outcome non valido {outcome!r}: ammessi {_fmt(OUTCOMES)}")
    elif outcome != "COMPLETO":
        r = doc.get("outcome_reason")
        if not isinstance(r, str) or _is_placeholder(r):
            errs.append(f"outcome {outcome}: outcome_reason richiesto (motivo dell'esito non COMPLETO)")
    elif perimeter_unknown:
        errs.append("outcome COMPLETO incompatibile con perimetro ignoto (perimetro null): usare PARZIALE o BLOCCATO_DA_DATI")

    items = doc.get("initiatives")
    if not isinstance(items, list) or not items:
        return errs + ["initiatives: elenco non vuoto richiesto"]
    ids = set()
    for it in items:
        if isinstance(it, dict) and it.get("id") and it["id"] not in ids:
            ids.add(it["id"])
    seen, graph, full_dates = set(), {}, {}
    for it in items:
        if not isinstance(it, dict):
            errs.append("initiatives: ogni elemento deve essere un oggetto")
            continue
        iid = it.get("id")
        tag = f"{iid or '?'}"
        if not iid or iid in seen:
            errs.append(f"{tag}: id mancante o duplicato")
        seen.add(iid)
        st = it.get("status")
        if st not in STATUSES:
            errs.append(f"{tag}: status non valido {st!r}: ammessi {_fmt(STATUSES)}")
        if not it.get("title"):
            errs.append(f"{tag}: title mancante")
        if outcome == "COMPLETO" and st == "MANCANTE":
            errs.append(f"{tag}: outcome COMPLETO incompatibile con elementi MANCANTE")
        ev = it.get("evidence") or []
        for e in ev:
            if not isinstance(e, dict) or not e.get("source") or not DATE.match(str(e.get("date", ""))):
                errs.append(f"{tag}: ogni evidenza richiede source e date (AAAA, AAAA-MM o AAAA-MM-GG)")
        if st == "VERIFICATO" and not ev:
            errs.append(f"{tag}: status VERIFICATO senza evidenze datate (usare DICHIARATO, DA_CONFERMARE o MANCANTE)")
        if st == "DECISIONE_APPROVATA" and not _decision_ok(it.get("decision_ref")):
            errs.append(f"{tag}: DECISIONE_APPROVATA richiede decision_ref con reference e date; senza decisione approvata dall'utente lo stato è PROPOSTA")
        if st == "NON_APPLICABILE" and not it.get("reason"):
            errs.append(f"{tag}: NON_APPLICABILE richiede reason (motivazione)")
        if st in STATUSES and st not in NO_RESOLUTION and not it.get("resolution"):
            errs.append(f"{tag}: status {st} richiede resolution (il dato o la fonte che lo risolverebbe)")

        # priorità
        pr = it.get("priority")
        if pr is not None:
            if isinstance(pr, bool) or not isinstance(pr, int) or pr < 1:
                errs.append(f"{tag}: priority deve essere un intero >= 1 oppure null")
            elif not crit_approved:
                errs.append(f"{tag}: priority assegnata senza criteri approvati (criteria.approved false): usare null")
            elif not it.get("priority_basis"):
                errs.append(f"{tag}: priority richiede priority_basis (criterio applicato)")

        # campi che l'utente può non fornire: null, mai placeholder né 0
        for name in ("expected_benefit", "owner", "resources"):
            _text_or_null(errs, tag, name, it.get(name))
        bud = it.get("budget")
        if bud is not None and (not _is_num(bud) or bud <= 0):
            errs.append(f"{tag}: budget deve essere un numero finito > 0 oppure null (0 non è un segnaposto ammesso)")
        dates = {}
        for name in ("start_date", "end_date"):
            v = it.get(name)
            if v is not None:
                if not DATE.match(str(v)):
                    errs.append(f"{tag}: {name} deve essere null o AAAA, AAAA-MM, AAAA-MM-GG")
                else:
                    dates[name] = str(v)
        ms = it.get("milestones") or []
        for m in ms:
            if not isinstance(m, dict) or not m.get("name"):
                errs.append(f"{tag}: ogni milestone richiede name")
                continue
            if m.get("status") not in ("PROPOSTA", "DECISIONE_APPROVATA"):
                errs.append(f"{tag}: milestone '{m.get('name')}' status deve essere PROPOSTA o DECISIONE_APPROVATA")
            if m.get("status") == "DECISIONE_APPROVATA" and st != "DECISIONE_APPROVATA":
                errs.append(f"{tag}: milestone '{m.get('name')}' approvata ma l'iniziativa non è DECISIONE_APPROVATA")
            md = m.get("date")
            if md is not None:
                if not DATE.match(str(md)):
                    errs.append(f"{tag}: milestone '{m.get('name')}' date deve essere null o AAAA, AAAA-MM, AAAA-MM-GG")
                else:
                    dates["milestone:" + m["name"]] = str(md)
        has_plan = bud is not None or dates or any(it.get(k) is not None for k in ("owner", "resources"))
        if has_plan and not it.get("planning_source"):
            errs.append(f"{tag}: date, budget, responsabile o risorse valorizzati richiedono planning_source (fonte concordata); altrimenti null")
        if "start_date" in dates and "end_date" in dates and dates["start_date"] > dates["end_date"]:
            errs.append(f"{tag}: start_date successiva a end_date")
        for k in ("start_date", "end_date"):
            if k in dates and FULL_DATE.match(dates[k]):
                full_dates[(iid, k)] = dates[k]
        # criteri di accettazione e verifica: per iniziative che l'utente non ha descritto
        # (MANCANTE o DICHIARATO senza dettaglio) ammesso null; mai testo segnaposto
        nullable = st in NULLABLE_PLAN_STATUSES
        ac, ver = it.get("acceptance_criteria"), it.get("verification")
        if ac is None:
            if not nullable:
                errs.append(f"{tag}: acceptance_criteria mancanti (null ammesso solo per stato {_fmt(sorted(NULLABLE_PLAN_STATUSES))})")
        elif (not isinstance(ac, list) or not ac
              or any(not isinstance(x, str) or _is_placeholder(x) for x in ac)):
            errs.append(f"{tag}: acceptance_criteria deve essere un elenco di criteri reali oppure null (mai segnaposto)")
        if ver is None:
            if not nullable:
                errs.append(f"{tag}: verifica mancante (null ammesso solo per stato {_fmt(sorted(NULLABLE_PLAN_STATUSES))})")
        elif not isinstance(ver, str) or _is_placeholder(ver):
            errs.append(f"{tag}: verification deve essere un testo reale oppure null (mai segnaposto)")
        if not isinstance(it.get("alternatives", []), list):
            errs.append(f"{tag}: alternatives deve essere un elenco")

        deps = it.get("dependencies")
        if not isinstance(deps, list):
            errs.append(f"{tag}: dependencies deve essere un elenco (anche vuoto)")
            deps = []
        graph[iid] = []
        for d in deps:
            if d == iid:
                errs.append(f"{tag}: dipendenza da se stessa")
            elif d not in ids:
                errs.append(f"{tag}: dipendenza da id inesistente '{d}'")
            else:
                graph[iid].append(d)

    for cyc in _cycles(graph):
        errs.append(f"dipendenze circolari: {cyc}")
    # ordine di priorità coerente con le dipendenze (solo se entrambe le priorità sono valorizzate;
    # 1 è la priorità più alta; a parità si ammette lavoro in parallelo)
    prio = {it.get("id"): it.get("priority") for it in items if isinstance(it, dict)}
    for iid, deps_ok in graph.items():
        p = prio.get(iid)
        if isinstance(p, bool) or not isinstance(p, int):
            continue
        for d in deps_ok:
            q = prio.get(d)
            if not isinstance(q, bool) and isinstance(q, int) and p < q:
                errs.append(f"{iid}: priority {p} precede quella del prerequisito {d} (priority {q}): "
                            "un'iniziativa non può avere priorità più alta di un suo prerequisito")
    for it in items:
        if not isinstance(it, dict):
            continue
        for d in it.get("dependencies") or []:
            s, e = full_dates.get((it.get("id"), "start_date")), full_dates.get((d, "end_date"))
            if s and e and s < e:
                errs.append(f"{it.get('id')}: start_date {s} precede la fine di {d} ({e}) da cui dipende")
    return errs


def main(argv):
    if len(argv) != 2:
        print("Uso: validate_roadmap.py roadmap.json")
        return 2
    with open(argv[1], encoding="utf-8") as f:
        doc = json.load(f)
    errs = validate(doc)
    for e in errs:
        print("ERRORE", e)
    n = len(doc.get("initiatives") or [])
    print(f"{n} iniziative controllate, {len(errs)} errori")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
