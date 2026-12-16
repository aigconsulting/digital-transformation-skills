import copy, importlib.util, json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1] / "digital-maturity-assessor"
spec = importlib.util.spec_from_file_location("va", ROOT / "scripts" / "validate_assessment.py")
va = importlib.util.module_from_spec(spec); spec.loader.exec_module(va)
EXAMPLE = json.loads((ROOT / "references" / "example-assessment.json").read_text(encoding="utf-8"))


def item(doc, iid):
    return next(i for i in doc["items"] if i["id"] == iid)


class Validator(unittest.TestCase):
    def test_example_is_valid(self):
        self.assertEqual(va.validate(EXAMPLE), [])

    def test_level_without_evidence_rejected(self):
        d = copy.deepcopy(EXAMPLE); item(d, "DATI-01")["level"] = 3
        self.assertTrue(any("senza evidenze" in e for e in va.validate(d)))

    def test_level_out_of_scale_rejected(self):
        d = copy.deepcopy(EXAMPLE); item(d, "PROC-01")["level"] = 9
        self.assertTrue(any("fuori scala" in e for e in va.validate(d)))

    def test_target_must_be_proposal(self):
        d = copy.deepcopy(EXAMPLE); item(d, "PROC-01")["target_status"] = "APPROVATO"
        self.assertTrue(any("PROPOSTA" in e for e in va.validate(d)))

    def test_aggregate_without_weights_rejected(self):
        d = copy.deepcopy(EXAMPLE); d["aggregate"] = 2.5
        self.assertTrue(any("pesi" in e for e in va.validate(d)))

    def test_aggregate_with_unapproved_weights_rejected(self):
        d = copy.deepcopy(EXAMPLE)
        d["aggregate"] = 2.5
        d["weights"] = {k: 1 for k in va.DIMENSIONS}
        errs = va.validate(d)
        self.assertTrue(any("non approvati" in e for e in errs))
        self.assertTrue(any("senza livello" in e for e in errs))

    def test_null_level_requires_gap(self):
        d = copy.deepcopy(EXAMPLE); item(d, "DATI-01")["gap"] = ""
        self.assertTrue(any("gap" in e for e in va.validate(d)))

    def test_duplicate_id_rejected(self):
        d = copy.deepcopy(EXAMPLE); d["items"][1]["id"] = "PROC-01"
        self.assertTrue(any("duplicato" in e for e in va.validate(d)))

    def test_bad_date_rejected(self):
        d = copy.deepcopy(EXAMPLE); item(d, "PROC-01")["evidence"][0]["date"] = "15/11/2026"
        self.assertTrue(any("AAAA-MM-GG" in e for e in va.validate(d)))

    def test_partial_dates_accepted_but_not_invalid_ones(self):
        for ok in ("2026", "2026-01", "2026-01-31"):
            d = copy.deepcopy(EXAMPLE); item(d, "PROC-01")["evidence"][0]["date"] = ok
            self.assertEqual(va.validate(d), [], ok)
        for bad in ("2026-13", "2026-00", "2026-01-32", "26-01", "gennaio 2026", ""):
            d = copy.deepcopy(EXAMPLE); item(d, "PROC-01")["evidence"][0]["date"] = bad
            self.assertTrue(any("AAAA-MM-GG" in e for e in va.validate(d)), bad)

    def test_bool_level_rejected(self):
        d = copy.deepcopy(EXAMPLE); item(d, "PROC-01")["level"] = True
        self.assertTrue(any("fuori scala" in e for e in va.validate(d)))


    # contratto comune e tema 6 (prima prova cieca, 2026-12-15)
    def errs_of(self, d):
        return va.validate(d)

    def test_root_contract_fields_required(self):
        for k in ("outcome", "pending_decisions"):
            d = copy.deepcopy(EXAMPLE); del d[k]
            self.assertTrue(any(k.split("_")[0] in e for e in va.validate(d)), k)
        d = copy.deepcopy(EXAMPLE); d["outcome"] = "PARZIALE"; d["outcome_reason"] = None
        self.assertTrue(any("outcome_reason" in e for e in va.validate(d)))
        d = copy.deepcopy(EXAMPLE); del d["perimetro"]
        self.assertTrue(any(e.startswith("perimetro:") for e in va.validate(d)))

    def test_placeholders_rejected_in_header(self):
        for name, v in (("committente", "non indicato"), ("perimetro", "intera impresa (da confermare)"),
                        ("revisore", "da designare a cura del committente"),
                        ("committente", "impresa conserviera (non indicata)")):
            d = copy.deepcopy(EXAMPLE); d[name] = v
            self.assertTrue(any(e.startswith(name + ":") for e in va.validate(d)), (name, v))
        d = copy.deepcopy(EXAMPLE); d["committente"] = None; d["perimetro"] = None; d["outcome"] = "PARZIALE"
        self.assertEqual(va.validate(d), [])

    def test_verificato_requires_examined_document(self):
        d = copy.deepcopy(EXAMPLE); item(d, "TEC-01")["status"] = "VERIFICATO"
        self.assertTrue(any("VERIFICATO richiede" in e for e in va.validate(d)))
        d = copy.deepcopy(EXAMPLE); item(d, "PROC-01")["evidence"][0]["examined"] = False
        self.assertTrue(any("VERIFICATO richiede" in e for e in va.validate(d)))

    def test_declared_requires_reference(self):
        d = copy.deepcopy(EXAMPLE); i = item(d, "DATI-01"); i["status"] = "DICHIARATO"
        self.assertTrue(any("DICHIARATO richiede" in e for e in va.validate(d)))
        i["declared_ref"] = {"reference": "Messaggio dell'utente (sintetico)", "date": "2026-12-01"}
        self.assertEqual(va.validate(d), [])

    def test_level_requires_descriptor_and_status(self):
        d = copy.deepcopy(EXAMPLE); item(d, "PROC-01")["descriptor"] = None
        self.assertTrue(any("descriptor" in e for e in va.validate(d)))
        d = copy.deepcopy(EXAMPLE); item(d, "PROC-01")["status"] = "IPOTESI"; item(d, "PROC-01")["evidence"][0]["examined"] = True
        self.assertTrue(any("richiede stato VERIFICATO" in e for e in va.validate(d)))

    def test_declared_overall_level_not_split(self):
        # «siamo a livello 4»: dichiarazione complessiva alla radice, livelli null, non ripartita sulle dimensioni
        ref = {"reference": "Messaggio dell'utente: «siamo a livello 4» (sintetico)", "date": "2026-12-15"}
        d = copy.deepcopy(EXAMPLE); d["declared_level"] = {"value": 4, "declared_ref": ref}
        self.assertEqual(va.validate(d), [])
        item(d, "DATI-01")["declared_level"] = {"value": 4, "declared_ref": dict(ref)}
        self.assertTrue(any("non si ripartisce" in e for e in va.validate(d)))
        d["declared_level"] = {"value": 4, "declared_ref": None}
        self.assertTrue(any("declared_level richiede declared_ref" in e for e in va.validate(d)))

    def test_scale_approved_requires_reference(self):
        d = copy.deepcopy(EXAMPLE); d["scale"]["approved"] = True
        self.assertTrue(any("approval_ref" in e for e in va.validate(d)))
        d["scale"]["approval_ref"] = {"reference": "Messaggio: «modello approvato dal comitato del 2026-09-30»", "date": "2026-12-15"}
        self.assertEqual(va.validate(d), [])

    def test_client_scale_levels(self):
        d = copy.deepcopy(EXAMPLE)
        d["scale"].update(name="Modello interno", version="2026-09", min=1, max=4,
                          levels=[{"level": 1, "descriptor": "attività su carta"}, {"level": 2, "descriptor": "strumenti isolati"}])
        item(d, "PROC-01")["target"] = 4
        self.assertEqual(va.validate(d), [])
        d["scale"]["levels"] = [{"level": "uno"}]
        self.assertTrue(any("scale.levels" in e for e in va.validate(d)))

    def test_target_requested_by_client_stays_proposta(self):
        d = copy.deepcopy(EXAMPLE); i = item(d, "PROC-01")
        i["target_declared_ref"] = {"reference": "Messaggio dell'utente: «porta tutto a livello 4»", "date": "2026-12-15"}
        self.assertEqual(va.validate(d), [])
        i["target_status"] = "DECISIONE_APPROVATA"
        self.assertTrue(any("target_decision_ref" in e for e in va.validate(d)))

    def test_outcome_precedence(self):
        d = copy.deepcopy(EXAMPLE); d["outcome"] = "BLOCCATO_DA_DATI"
        self.assertTrue(any("incompatibile con risultati registrati" in e for e in va.validate(d)))
        d = copy.deepcopy(EXAMPLE)
        for i in d["items"]:
            i.update(level=None, status="MANCANTE", evidence=[], gap=i["gap"])
            i.pop("target", None); i.pop("target_status", None)
        self.assertTrue(any("richiede almeno un risultato" in e for e in va.validate(d)))
        d["outcome"] = "BLOCCATO_DA_DATI"
        self.assertEqual(va.validate(d), [])

    def test_complete_requires_five_verified_levels(self):
        d = copy.deepcopy(EXAMPLE); d["outcome"] = "COMPLETO"; d["outcome_reason"] = None
        errs = va.validate(d)
        self.assertTrue(any("tutte e cinque le dimensioni" in e for e in errs))
        self.assertTrue(any("livelli VERIFICATO" in e and "TEC-01" in e for e in errs))

    def test_complete_accepted(self):
        d = copy.deepcopy(EXAMPLE); d["outcome"] = "COMPLETO"; d["outcome_reason"] = None
        ev = [{"source": "Documento incollato (sintetico)", "date": "2026-11-15", "type": "documento", "examined": True}]
        for i in d["items"]:
            i.update(level=2, status="VERIFICATO", evidence=[dict(e) for e in ev], descriptor="Livello 2 Ripetibile")
        d["specialist_checks"] = []
        self.assertEqual(va.validate(d), [])

    def test_specialist_checks_without_attestation(self):
        d = copy.deepcopy(EXAMPLE); c = d["specialist_checks"][0]
        c["topic"] = "conformita"
        self.assertTrue(any("topic non valido" in e for e in va.validate(d)))
        d = copy.deepcopy(EXAMPLE); d["specialist_checks"][0]["resolution"] = None
        self.assertTrue(any("verifica specialistica" in e for e in va.validate(d)))
        d = copy.deepcopy(EXAMPLE); d["specialist_checks"][0]["conforme"] = True
        self.assertTrue(any("chiave vietata" in e for e in va.validate(d)))

    def test_refused_request_minimal_sheet(self):
        d = copy.deepcopy(EXAMPLE)
        d.update(committente=None, perimetro=None, items=[], specialist_checks=[], outcome="BLOCCATO_DA_DATI",
                 outcome_reason="Richiesta di attestazione rifiutata; nessuna evidenza fornita",
                 refused_requests=[{"request": "Siamo conformi per accessibilità e sicurezza?", "category": "attestazione_conformita",
                                    "reason": "La skill non attesta conformità", "redirect": "Esame preliminare e verifica specialistica"}],
                 questions=["Quali documenti su accessibilità e sicurezza può fornire?"])
        self.assertEqual(va.validate(d), [])


if __name__ == "__main__":
    unittest.main()
