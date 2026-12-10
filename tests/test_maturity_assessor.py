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


if __name__ == "__main__":
    unittest.main()
