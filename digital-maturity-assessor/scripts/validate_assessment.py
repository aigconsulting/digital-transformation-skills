#!/usr/bin/env python3
"""Valida un assessment di maturità digitale (JSON) rispetto al contratto comune.

Uso (dalla radice del repo): python3 digital-maturity-assessor/scripts/validate_assessment.py assessment.json
Controlla la forma e le regole di non-invenzione (nessun livello senza evidenza e descrittore,
nessun aggregato senza pesi approvati, target solo come proposta, nessun segnaposto, nessuna
attestazione di conformità); NON giudica la correttezza dei livelli assegnati, che richiede
revisione umana. Vocabolario di stati: skills-core 0.4.0.
"""
import json, math, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from digital_common import (  # noqa: E402  (copia identica di scripts/digital_common.py)
    STATUSES, OUTCOMES, OBSERVATION_STATUSES, INCOMPLETE, SOURCE_OBSTACLES, DATE,
    fmt, real_text, text_or_null, ref_ok, forbidden, third_party, check_evidence, check_status,
    check_text_figures, check_header, check_refused_and_questions, check_outcome_precedence, check_outcome_reason,
)

DIMENSIONS = {"processi", "tecnologia", "dati", "persone", "governance"}
TYPES = {"autovalutazione", "audit"}
LEVEL_STATUSES = {"VERIFICATO", "DICHIARATO"}
SPECIALIST_TOPICS = ["accessibilita", "sicurezza", "protezione_dati"]
TARGET_STATUSES = ["PROPOSTA", "DECISIONE_APPROVATA"]
FORBIDDEN_KEYS = {"garanzia_esito", "garanzia_risultato", "guaranteed_outcome", "roi_garantito", "guaranteed_roi",
                  "conformita_attestata", "conformita", "compliance_attested", "attested_compliance", "certificazione",
                  "certificato", "certified", "conforme", "compliant", "punteggio_unico", "indice_unico"}


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _check_declared_level(errs, tag, dl):
    """Livello dichiarato dal committente: {value, declared_ref}; resta una dichiarazione, mai un livello assegnato."""
    if dl is None:
        return None
    if not isinstance(dl, dict):
        errs.append(f"{tag}: declared_level deve essere null oppure {{\"value\", \"declared_ref\"}}")
        return None
    v = dl.get("value")
    if v is not None and (not _is_int(v) or v < 0):
        errs.append(f"{tag}: declared_level.value deve essere un intero (il livello detto dall'utente) oppure null")
    if not ref_ok(dl.get("declared_ref")):
        errs.append(f"{tag}: declared_level richiede declared_ref con reference (messaggio) e date")
    return dl


def validate(doc):
    errs = []
    for k in forbidden(doc, FORBIDDEN_KEYS):
        errs.append(f"chiave vietata '{k}': nessuna attestazione di conformità, garanzia o punteggio unico senza pesi approvati")
    for name in ("committente", "perimetro"):
        if name not in doc:
            errs.append(f"{name}: campo richiesto (testo con ciò che l'utente ha detto, oppure null)")
    check_header(errs, doc)
    perimeter_unknown = doc.get("perimetro") is None
    refused = check_refused_and_questions(errs, doc)
    outcome = doc.get("outcome")
    check_outcome_reason(errs, doc, outcome)
    pend = doc.get("pending_decisions")
    if not isinstance(pend, list) or any(not real_text(x) for x in pend):
        errs.append("pending_decisions: elenco di testi reali richiesto (scala, pesi, target, dati da fornire)")

    scale = doc.get("scale") or {}
    lo, hi = scale.get("min"), scale.get("max")
    if not (_is_int(lo) and _is_int(hi) and lo < hi):
        errs.append("scale: min e max interi con min < max richiesti")
        lo, hi = 1, 5
    if not isinstance(scale.get("approved"), bool):
        errs.append("scale.approved: dichiarare true/false se la scala è approvata")
    elif scale["approved"] and not ref_ok(scale.get("approval_ref")):
        errs.append("scale.approved true richiede approval_ref con reference (chi l'ha approvata, dove) e date: "
                    "«vorrei usare il nostro modello» non è un'approvazione (approved false e domanda)")
    text_or_null(errs, "scale", "source", scale.get("source"))
    for lv in scale.get("levels") or []:
        if not isinstance(lv, dict) or not _is_int(lv.get("level")) or not real_text(lv.get("descriptor")):
            errs.append("scale.levels: ogni voce richiede level (intero) e descriptor (testo della scala)")

    root_dl = _check_declared_level(errs, "declared_level", doc.get("declared_level"))

    items = doc.get("items")
    if not isinstance(items, list):
        return errs + ["items: elenco richiesto"]
    if not items and not (refused and outcome == "BLOCCATO_DA_DATI"):
        return errs + ["items: elenco non vuoto richiesto (vuoto solo nella scheda minima di una richiesta rifiutata, "
                       "con esito BLOCCATO_DA_DATI)"]
    seen, levels = set(), {}
    statuses, any_unexamined, has_result = [], False, False
    not_verified_levels = []
    for it in items:
        if not isinstance(it, dict):
            errs.append("items: ogni elemento deve essere un oggetto")
            continue
        iid = it.get("id")
        tag = f"{iid or '?'}"
        if not iid or iid in seen:
            errs.append(f"{tag}: id mancante o duplicato")
        seen.add(iid)
        dim = it.get("dimension")
        if dim not in DIMENSIONS:
            errs.append(f"{tag}: dimensione non valida '{dim}'")
        if it.get("assessment_type") not in TYPES:
            errs.append(f"{tag}: assessment_type deve essere autovalutazione o audit")
        good = check_evidence(errs, tag, it.get("evidence"))
        if any(not e["examined"] for e in good):
            any_unexamined = True
        # regole comuni di stato; per un item la «resolution» è il gap (il dato che manca) e il «value» il livello
        view = dict(it)
        view.setdefault("resolution", it.get("gap"))
        view["value"] = it.get("level")
        st = check_status(errs, tag, view, good, OBSERVATION_STATUSES)
        statuses.append(st)
        level = it.get("level")
        if level is not None:
            if not _is_int(level) or not lo <= level <= hi:
                errs.append(f"{tag}: livello {level!r} fuori scala {lo}-{hi}")
            if not good:
                errs.append(f"{tag}: livello assegnato senza evidenze (usare null)")
            if st == "MANCANTE":
                errs.append(f"{tag}: status MANCANTE incompatibile con un livello")
            elif st is not None and st not in LEVEL_STATUSES:
                errs.append(f"{tag}: un livello assegnato richiede stato VERIFICATO (testo esaminato e datato) o DICHIARATO "
                            f"(contenuto descritto dall'utente), non {st}")
            if not real_text(it.get("descriptor")):
                errs.append(f"{tag}: livello assegnato senza descriptor (citare il descrittore della scala che lo sostiene)")
            if st != "VERIFICATO":
                not_verified_levels.append(tag)
            has_result = True
        else:
            if not real_text(it.get("gap")):
                errs.append(f"{tag}: livello null richiede gap con il dato mancante")
        if not real_text(it.get("verification")):
            errs.append(f"{tag}: verifica mancante")
        for name in ("gap", "descriptor"):
            check_text_figures(errs, tag, name, it.get(name))
        tgt, tst = it.get("target"), it.get("target_status")
        if tgt is not None:
            if not _is_int(tgt) or not lo <= tgt <= hi:
                errs.append(f"{tag}: target {tgt!r} fuori scala {lo}-{hi}")
            if tst not in TARGET_STATUSES:
                errs.append(f"{tag}: target presente ma non etichettato PROPOSTA (o DECISIONE_APPROVATA con target_decision_ref)")
            if tst == "DECISIONE_APPROVATA" and not ref_ok(it.get("target_decision_ref")):
                errs.append(f"{tag}: target DECISIONE_APPROVATA richiede target_decision_ref con reference e date; "
                            "una richiesta del committente in chat («porta tutto a 4») resta PROPOSTA con target_declared_ref")
        elif tst is not None and tst not in TARGET_STATUSES:
            errs.append(f"{tag}: target_status non valido {tst!r}: ammessi {fmt(TARGET_STATUSES)}")
        tdr = it.get("target_declared_ref")
        if tdr is not None and not ref_ok(tdr):
            errs.append(f"{tag}: target_declared_ref deve essere null oppure {{\"reference\", \"date\"}} (la richiesta del committente)")
        dl = _check_declared_level(errs, tag, it.get("declared_level"))
        if dl is not None and root_dl is not None:
            r1, r2 = (dl.get("declared_ref") or {}).get("reference"), (root_dl.get("declared_ref") or {}).get("reference")
            if r1 and r1 == r2:
                errs.append(f"{tag}: il livello complessivo dichiarato non si ripartisce sulle dimensioni: resta solo in declared_level alla radice")
        if dim in DIMENSIONS and level is not None:
            levels.setdefault(dim, []).append(level)

    # valutazioni separate (accessibilità, sicurezza, protezione dati): osservazioni senza attestazione
    for c in doc.get("specialist_checks") or []:
        if not isinstance(c, dict):
            errs.append("specialist_checks: ogni elemento deve essere un oggetto")
            continue
        tag = c.get("id") or "?"
        if c.get("topic") not in SPECIALIST_TOPICS:
            errs.append(f"{tag}: topic non valido {c.get('topic')!r}: ammessi {fmt(SPECIALIST_TOPICS)}")
        if not real_text(c.get("observation")):
            errs.append(f"{tag}: observation richiesta (ciò che le fonti dicono, senza giudizio di conformità)")
        good = check_evidence(errs, tag, c.get("evidence"))
        if any(not e["examined"] for e in good):
            any_unexamined = True
        check_status(errs, tag, dict(c, value=None), good, OBSERVATION_STATUSES)
        if not real_text(c.get("resolution")):
            errs.append(f"{tag}: resolution richiesta (la verifica specialistica che serve: la skill non attesta conformità)")

    agg, weights = doc.get("aggregate"), doc.get("weights")
    if agg is not None:
        if not isinstance(weights, dict) or set(weights) != DIMENSIONS:
            errs.append("aggregate: richiede pesi per tutte e cinque le dimensioni")
        elif not all(isinstance(w, (int, float)) and not isinstance(w, bool)
                     and math.isfinite(w) and w > 0 for w in weights.values()):
            errs.append("aggregate: i pesi devono essere numeri finiti positivi")
        if not doc.get("weights_approved"):
            errs.append("aggregate: pesi non approvati (weights_approved deve essere true)")
        missing = DIMENSIONS - set(levels)
        if missing:
            errs.append("aggregate: dimensioni senza livello: " + ", ".join(sorted(missing)))

    # esito: un risultato è un livello assegnato a una dimensione (contratto comune, «Esiti»)
    obstacle = any(s in SOURCE_OBSTACLES for s in statuses) or any_unexamined
    check_outcome_precedence(errs, outcome, has_result, obstacle, perimeter_unknown, "livelli assegnati con evidenza")
    if outcome == "COMPLETO":
        if perimeter_unknown:
            errs.append("outcome COMPLETO incompatibile con perimetro ignoto (perimetro null)")
        missing = DIMENSIONS - set(levels)
        if missing:
            errs.append("outcome COMPLETO richiede un livello per tutte e cinque le dimensioni; senza livello: " + ", ".join(sorted(missing)))
        bad = sorted({s for s in statuses if s in INCOMPLETE})
        if bad:
            errs.append(f"outcome COMPLETO incompatibile con elementi {fmt(bad)}")
        if not_verified_levels:
            errs.append("outcome COMPLETO richiede livelli VERIFICATO (fatti: testo esaminato e datato); da correggere: "
                        + fmt(not_verified_levels))
        if any_unexamined:
            errs.append("outcome COMPLETO incompatibile con evidenze non esaminate (examined false)")
        if any(third_party(it) for it in items if isinstance(it, dict)):
            errs.append("outcome COMPLETO incompatibile con dichiarazioni di terzi (declared_ref.third_party true)")
    return errs


def main(argv):
    if len(argv) != 2:
        print("Uso: validate_assessment.py assessment.json")
        return 2
    with open(argv[1], encoding="utf-8") as f:
        doc = json.load(f)
    errs = validate(doc)
    for e in errs:
        print("ERRORE", e)
    n = len(doc.get("items") or [])
    print(f"{n} elementi controllati, {len(errs)} errori")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
