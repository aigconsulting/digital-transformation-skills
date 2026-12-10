#!/usr/bin/env python3
"""Valida un assessment di maturità digitale (JSON) rispetto al contratto comune.

Uso: python3 validate_assessment.py assessment.json
Controlla la forma e le regole di non-invenzione; NON giudica la correttezza
dei livelli assegnati, che richiede revisione umana.
"""
import json, math, re, sys

DIMENSIONS = {"processi", "tecnologia", "dati", "persone", "governance"}
STATUSES = {"VERIFICATO", "DICHIARATO", "IPOTESI", "MANCANTE"}
TYPES = {"autovalutazione", "audit"}
DATE = re.compile(r"^\d{4}(-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01]))?)?$")  # AAAA, AAAA-MM o AAAA-MM-GG: la precisione dichiarata non si completa


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def validate(doc):
    errs = []
    scale = doc.get("scale") or {}
    lo, hi = scale.get("min"), scale.get("max")
    if not (_is_int(lo) and _is_int(hi) and lo < hi):
        errs.append("scale: min e max interi con min < max richiesti")
        lo, hi = 1, 5
    if not isinstance(scale.get("approved"), bool):
        errs.append("scale.approved: dichiarare true/false se la scala è approvata")
    items = doc.get("items")
    if not isinstance(items, list) or not items:
        return errs + ["items: elenco non vuoto richiesto"]
    seen, levels = set(), {}
    for it in items:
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
        if it.get("status") not in STATUSES:
            errs.append(f"{tag}: status non valido '{it.get('status')}'")
        ev = it.get("evidence") or []
        for e in ev:
            if not e.get("source") or not DATE.match(str(e.get("date", ""))):
                errs.append(f"{tag}: ogni evidenza richiede source e date (AAAA, AAAA-MM o AAAA-MM-GG)")
        level = it.get("level")
        if level is not None:
            if not _is_int(level) or not lo <= level <= hi:
                errs.append(f"{tag}: livello {level!r} fuori scala {lo}-{hi}")
            if not ev:
                errs.append(f"{tag}: livello assegnato senza evidenze (usare null)")
            if it.get("status") == "MANCANTE":
                errs.append(f"{tag}: status MANCANTE incompatibile con un livello")
        else:
            if not it.get("gap"):
                errs.append(f"{tag}: livello null richiede gap con il dato mancante")
        if not it.get("verification"):
            errs.append(f"{tag}: verifica mancante")
        if it.get("target") is not None and it.get("target_status") != "PROPOSTA":
            errs.append(f"{tag}: target presente ma non etichettato PROPOSTA")
        if dim in DIMENSIONS and level is not None:
            levels.setdefault(dim, []).append(level)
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
