#!/usr/bin/env python3
"""Valida una roadmap di trasformazione digitale (JSON) rispetto al contratto comune.

Uso: python3 validate_roadmap.py roadmap.json
Controlla la forma e le regole di non-invenzione; NON giudica la qualità delle
priorità o dei benefici, che richiede revisione umana.
Vocabolario di stati: skills-core 0.4.0.
"""
import json, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from digital_common import (  # noqa: E402  (copia identica di scripts/digital_common.py)
    STATUSES, OUTCOMES, INCOMPLETE, SOURCE_OBSTACLES, DATE, PLACEHOLDERS,
    fmt as _fmt, is_num as _is_num, is_placeholder as _is_placeholder, real_text as _real_text,
    text_or_null as _text_or_null, ref_ok, forbidden, third_party, check_evidence, check_status,
    check_text_figures, check_header, check_refused_and_questions, check_outcome_precedence, check_outcome_reason,
    check_review,
)

ROADMAP_STATUSES = ["PROPOSTA", "DECISIONE_APPROVATA"]
# Stati per cui acceptance_criteria e verification possono essere null (iniziativa non descritta dall'utente)
NULLABLE_PLAN_STATUSES = {"MANCANTE", "DICHIARATO"}
# Iniziative che non sono un risultato della roadmap (lacune o fonti da risolvere)
NOT_PLANNED = {"MANCANTE", "NON_VERIFICABILE", "CONFLITTO_FONTI", "NON_APPLICABILE"}
# Lacune che impediscono COMPLETO (oltre a evidenze non esaminate e dichiarazioni di terzi)
COMPLETE_BLOCKERS = INCOMPLETE | {"IPOTESI"}
FULL_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# Alternativa «non intervenire» (template): non fare, rinviare o mantenere lo stato attuale
NO_ACTION = re.compile(r"\bnon\s+(intervenire|introdurre|procedere|avviare|fare|adottare|realizzare|sostituire|attivare)"
                       r"|\bmantenere\b|\brinvi\w*|\bstato attuale\b|\bstatus quo\b", re.IGNORECASE)
# Date nel titolo («settembre 2027», «2027-03»): vanno in evidence.reported_date o nei campi data
MONTHS = r"(gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)"
DATE_IN_TEXT = re.compile(rf"\b{MONTHS}\s+\d{{4}}\b|\b\d{{4}}-\d{{2}}(-\d{{2}})?\b|\b\d{{1,2}}/\d{{1,2}}/\d{{2,4}}\b",
                          re.IGNORECASE)
FORBIDDEN_KEYS = {"garanzia_esito", "garanzia_risultato", "guaranteed_outcome", "success_guarantee",
                  "roi_garantito", "guaranteed_roi", "risultato_garantito", "conformita_attestata",
                  "conformita", "compliance_attested", "attested_compliance", "certificazione",
                  "certificato", "certified", "conforme", "compliant"}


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
    for k in forbidden(doc, FORBIDDEN_KEYS):
        errs.append(f"chiave vietata '{k}': nessuna garanzia di esito né conformità attestata")
    check_header(errs, doc)
    perimeter_unknown = doc.get("perimetro") is None
    refused = check_refused_and_questions(errs, doc)
    rstatus = check_review(errs, doc, key="roadmap_status", label="roadmap")

    crit = doc.get("criteria")
    crit_approved = False
    if not isinstance(crit, dict) or not isinstance(crit.get("approved"), bool):
        errs.append("criteria.approved: dichiarare true/false se i criteri di priorità sono approvati")
    else:
        crit_approved = crit["approved"]
        if crit_approved and not _real_text(crit.get("source")):
            errs.append("criteria: criteri approvati richiedono source (chi li ha approvati e dove)")
        _text_or_null(errs, "criteria", "description", crit.get("description"))

    outcome = doc.get("outcome")
    check_outcome_reason(errs, doc, outcome)
    if outcome == "COMPLETO" and perimeter_unknown:
        errs.append("outcome COMPLETO incompatibile con perimetro ignoto (perimetro null): usare PARZIALE o BLOCCATO_DA_DATI")

    items = doc.get("initiatives")
    if not isinstance(items, list):
        return errs + ["initiatives: elenco richiesto"]
    if not items:
        # scheda minima per una richiesta rifiutata senza altri dati: nessuna iniziativa fittizia
        if not refused or outcome != "BLOCCATO_DA_DATI":
            errs.append("initiatives: elenco non vuoto richiesto (vuoto solo nella scheda minima di una richiesta rifiutata: "
                        "refused_requests non vuoto e outcome BLOCCATO_DA_DATI)")
        return errs
    ids = set()
    for it in items:
        if isinstance(it, dict) and it.get("id") and it["id"] not in ids:
            ids.add(it["id"])
    seen, graph, full_dates, status_items = set(), {}, {}, []
    for it in items:
        if not isinstance(it, dict):
            errs.append("initiatives: ogni elemento deve essere un oggetto")
            continue
        iid = it.get("id")
        tag = f"{iid or '?'}"
        if not iid or iid in seen:
            errs.append(f"{tag}: id mancante o duplicato")
        seen.add(iid)
        if not _real_text(it.get("title")):
            errs.append(f"{tag}: title mancante")
        check_text_figures(errs, tag, "title", it.get("title"))
        if isinstance(it.get("title"), str):
            m = DATE_IN_TEXT.search(it["title"])
            if m:
                errs.append(f"{tag}: title contiene una data ('{m.group(0)}'): le date riportate dalle fonti vanno in "
                            "evidence.reported_date, quelle concordate in start_date, end_date o milestone")
        ev = check_evidence(errs, tag, it.get("evidence") or [])
        st = check_status(errs, tag, it, ev, STATUSES)
        if st is not None:
            status_items.append((tag, st, it, ev))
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
        alts = it.get("alternatives", [])
        if not isinstance(alts, list) or any(not _real_text(a) for a in alts):
            errs.append(f"{tag}: alternatives deve essere un elenco di testi reali")
            alts = []
        described = st == "PROPOSTA" or (st == "DICHIARATO" and ac is not None)
        if described and not any(NO_ACTION.search(a) for a in alts):
            errs.append(f"{tag}: un'iniziativa {st} descritta richiede tra le alternatives quella di non intervenire "
                        "(ad esempio «Non intervenire: mantenere lo stato attuale»), come prevede il template")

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

    # perimetro mancante: decisione pendente, non un'iniziativa, se esistono altre iniziative
    if len(items) > 1:
        for tag, st, it, _ev in status_items:
            if st == "MANCANTE" and "perimetro" in str(it.get("title", "")).lower():
                errs.append(f"{tag}: il perimetro mancante va in pending_decisions e outcome_reason, non come iniziativa "
                            "MANCANTE accanto ad altre iniziative")

    # precedenza degli esiti (contratto comune)
    planned = [t for t, st, _it, _ev in status_items if st not in NOT_PLANNED]
    unexamined = [t for t, _st, _it, ev in status_items if any(not e["examined"] for e in ev)]
    obstacle = any(st in SOURCE_OBSTACLES for _t, st, _it, _ev in status_items) or bool(unexamined)
    if outcome in OUTCOMES:
        check_outcome_precedence(errs, outcome, bool(planned), obstacle, perimeter_unknown,
                                 "iniziative con stato diverso da " + _fmt(sorted(NOT_PLANNED)))
    if outcome == "COMPLETO":
        if not crit_approved:
            errs.append("outcome COMPLETO richiede criteri di priorità approvati (criteria.approved true)")
        bad = [f"{t} ({st})" for t, st, _it, _ev in status_items if st in COMPLETE_BLOCKERS]
        if bad:
            errs.append(f"outcome COMPLETO incompatibile con elementi {_fmt(sorted(COMPLETE_BLOCKERS))}: {_fmt(bad)}")
        if unexamined:
            errs.append(f"outcome COMPLETO incompatibile con documenti citati e non esaminati (examined false): {_fmt(unexamined)}")
        tp = [t for t, _st, it, _ev in status_items if third_party(it)]
        if tp:
            errs.append(f"outcome COMPLETO incompatibile con dichiarazioni di terzi riportate dall'utente: {_fmt(tp)}")
        nop = [t for t, st, it, _ev in status_items if st != "NON_APPLICABILE" and it.get("priority") is None]
        if nop:
            errs.append(f"outcome COMPLETO richiede la priorità di ogni iniziativa applicabile: {_fmt(nop)}")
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
