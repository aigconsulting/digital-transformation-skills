#!/usr/bin/env python3
"""Valida una scheda di revisione dell'adozione digitale (JSON).

Uso (dalla radice del repo): python3 digital-adoption-reviewer/scripts/validate_adoption.py adoption.json
Controlla la forma e le regole di non-invenzione; NON giudica se i valori sono
corretti, se le fonti dicono davvero ciò che è registrato, né le cause dei
risultati: serve revisione umana. Vocabolario di stati: skills-core 0.4.0.
"""
import json, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from digital_common import (  # noqa: E402  (copia identica di scripts/digital_common.py)
    STATUSES, OUTCOMES, REVIEW_STATUSES, OBSERVATION_STATUSES, VALUE_STATUSES, PERIODLESS_STATUSES,
    INCOMPLETE, RESULT_STATUSES, SOURCE_OBSTACLES, EVIDENCE_TYPES, DOCUMENTARY, PERCENT_UNITS, DATE, PLACEHOLDERS,
    fmt as _fmt, is_num as _is_num, real_text as _real_text, text_or_null as _text_or_null, ref_ok as _ref_ok,
    bounds as _bounds, forbidden, check_evidence as _check_evidence, check_status as _check_status,
    check_text_figures, check_header, check_refused_and_questions, check_outcome_precedence, check_outcome_reason,
    check_review, complete_states,
)

CATEGORIES = ["utenti_attivi", "processi_migrati", "formazione", "altro"]
BARRIER_CATEGORIES = ["competenze", "processo", "tecnologia", "dati", "governance", "cultura", "altro"]
FORBIDDEN_KEYS = {"garanzia_esito", "garanzia_risultato", "guaranteed_outcome", "success_guarantee",
                  "roi_garantito", "guaranteed_roi", "risultato_garantito", "adozione_garantita",
                  "guaranteed_adoption", "conformita_attestata", "conformita", "compliance_attested",
                  "attested_compliance", "certificazione", "certificato", "certified", "conforme",
                  "compliant", "causalita_provata", "causal_proof", "attivata", "activated", "auto_start",
                  "attivazione_automatica"}


def validate(doc):
    errs = []
    for k in forbidden(doc, FORBIDDEN_KEYS):
        errs.append(f"chiave vietata '{k}': nessuna garanzia di esito, conformità attestata, prova causale o attivazione automatica")
    check_header(errs, doc)
    perimeter_unknown = doc.get("perimetro") is None
    refused = check_refused_and_questions(errs, doc)
    check_review(errs, doc)
    outcome = doc.get("outcome")
    check_outcome_reason(errs, doc, outcome)

    indicators = doc.get("indicators")
    if not isinstance(indicators, list):
        return errs + ["indicators: elenco richiesto (se non ci sono dati, un indicatore MANCANTE con value null)"]
    if not indicators and not (refused and outcome == "BLOCCATO_DA_DATI"):
        return errs + ["indicators: elenco non vuoto richiesto (se non ci sono dati, un indicatore MANCANTE con value null; "
                       "vuoto solo nella scheda minima di una richiesta rifiutata, con esito BLOCCATO_DA_DATI)"]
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
    facts, has_result = [], False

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
        check_text_figures(errs, tag, "title", it.get("title"))
        check_text_figures(errs, tag, "definition", it.get("definition"))
        if it.get("category") not in CATEGORIES:
            errs.append(f"{tag}: category non valida {it.get('category')!r}: ammesse {_fmt(CATEGORIES)}")
        _text_or_null(errs, tag, "definition", it.get("definition"))
        good_ev = _check_evidence(errs, tag, it.get("evidence"))
        if any(not e["examined"] for e in good_ev):
            any_unexamined = True
        st = _check_status(errs, tag, it, good_ev, OBSERVATION_STATUSES)
        all_statuses.append(st)
        facts.append((tag, st, it))
        has_result = has_result or st in RESULT_STATUSES

        # valore: null se non fornito, mai segnaposto né 0 inventato
        val, unit, per, src = it.get("value"), it.get("unit"), it.get("period"), it.get("source")
        _text_or_null(errs, tag, "unit", unit)
        _text_or_null(errs, tag, "source", src)
        check_text_figures(errs, tag, "source", src)
        # as_of: data alla quale la fonte riporta un conteggio cumulativo («registro chiuso il ...»), come scritta
        as_of = it.get("as_of")
        if as_of is not None and not DATE.match(str(as_of)):
            errs.append(f"{tag}: as_of deve essere null o una data AAAA, AAAA-MM, AAAA-MM-GG scritta nella fonte (mai calcolata)")
        if as_of is not None and val is None:
            errs.append(f"{tag}: as_of ammesso solo con un value (data alla quale la fonte riporta il conteggio)")
        # denominator_value: il totale di riferimento indicato dalla fonte («38 su 40 abilitati»), stessa unità di value
        den = it.get("denominator_value")
        if den is not None:
            if not _is_num(den) or den <= 0:
                errs.append(f"{tag}: denominator_value deve essere un numero > 0 oppure null (il totale indicato dalla fonte, stessa unità di value)")
            if val is None:
                errs.append(f"{tag}: denominator_value ammesso solo con un value (nessun totale senza la cifra a cui si riferisce)")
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
                if per is None and as_of is None and st not in PERIODLESS_STATUSES:
                    errs.append(f"{tag}: value valorizzato richiede period (periodo di riferimento) oppure as_of (data alla quale la fonte "
                                "riporta un conteggio cumulativo); period null è ammesso solo per una cifra DICHIARATO o DA_CONFERMARE "
                                "senza periodo indicato (mai VERIFICATO)")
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
        check_text_figures(errs, tag, "description", b.get("description"))
        if b.get("category") not in BARRIER_CATEGORIES:
            errs.append(f"{tag}: category non valida {b.get('category')!r}: ammesse {_fmt(BARRIER_CATEGORIES)}")
        good_ev = _check_evidence(errs, tag, b.get("evidence"))
        if any(not e["examined"] for e in good_ev):
            any_unexamined = True
        bst = _check_status(errs, tag, b, good_ev, OBSERVATION_STATUSES)
        all_statuses.append(bst)
        has_result = has_result or bst in RESULT_STATUSES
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

    # coerenza dell'esito con il contenuto (precedenza comune, contratto comune «Esiti»)
    obstacle = any(s in SOURCE_OBSTACLES for s in all_statuses) or any_unexamined
    check_outcome_precedence(errs, outcome, has_result, obstacle, perimeter_unknown,
                             "indicatori o barriere VERIFICATO, DICHIARATO o DA_CONFERMARE")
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
        # gli indicatori sono fatti: VERIFICATO (testo esaminato e datato) o NON_APPLICABILE; le barriere riferite
        # dagli utenti possono restare DICHIARATO o IPOTESI
        complete_states(errs, "gli indicatori (fatti)", facts, {"VERIFICATO", "NON_APPLICABILE"})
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
