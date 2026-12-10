import copy, importlib.util, json, pathlib, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1] / "digital-roadmap-designer"
spec = importlib.util.spec_from_file_location("vr", ROOT / "scripts" / "validate_roadmap.py")
vr = importlib.util.module_from_spec(spec); spec.loader.exec_module(vr)
EXAMPLE = json.loads((ROOT / "references" / "example-roadmap.json").read_text(encoding="utf-8"))


def ini(doc, iid):
    return next(i for i in doc["initiatives"] if i["id"] == iid)


def errs_of(d):
    return vr.validate(d)


class Validator(unittest.TestCase):
    def setUp(self):
        self.d = copy.deepcopy(EXAMPLE)

    def has(self, text):
        self.assertTrue(any(text in e for e in errs_of(self.d)), errs_of(self.d))

    def test_example_is_valid(self):
        self.assertEqual(errs_of(EXAMPLE), [])

    def test_cli_on_example(self):
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "validate_roadmap.py"),
                            str(ROOT / "references" / "example-roadmap.json")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_invalid_status_lists_allowed(self):
        ini(self.d, "INI-01")["status"] = "STATO_INESISTENTE"
        errs = errs_of(self.d)
        e = next(e for e in errs if "status non valido" in e)
        for s in vr.STATUSES:
            self.assertIn(s, e)

    def test_invalid_outcome_lists_allowed(self):
        self.d["outcome"] = "FATTO"
        e = next(e for e in errs_of(self.d) if "outcome non valido" in e)
        for s in vr.OUTCOMES:
            self.assertIn(s, e)

    def test_approved_without_decision_ref(self):
        ini(self.d, "INI-01")["status"] = "DECISIONE_APPROVATA"
        self.has("decision_ref")

    def test_approved_with_decision_ref_ok(self):
        i = ini(self.d, "INI-01"); i["status"] = "DECISIONE_APPROVATA"
        i["decision_ref"] = {"reference": "Verbale CdA n. 3 (sintetico)", "date": "2026-12-05"}
        self.assertEqual(errs_of(self.d), [])

    def test_roadmap_approved_requires_decision_ref(self):
        self.d["roadmap_status"] = "DECISIONE_APPROVATA"
        self.has("decision_ref")

    def test_proposta_requires_pending_decisions(self):
        self.d["pending_decisions"] = []
        self.has("pending_decisions")

    def test_invalid_roadmap_status(self):
        self.d["roadmap_status"] = "APPROVATA"
        self.has("roadmap_status non valido")

    def test_budget_zero_rejected(self):
        ini(self.d, "INI-01")["budget"] = 0
        self.has("budget")

    def test_budget_without_source_rejected(self):
        ini(self.d, "INI-01")["budget"] = 10000
        self.has("planning_source")

    def test_budget_with_source_ok(self):
        i = ini(self.d, "INI-01"); i["budget"] = 10000; i["planning_source"] = "Email del committente (sintetica)"
        self.assertEqual(errs_of(self.d), [])

    def test_placeholders_rejected(self):
        for v in ("TBD", "da definire", "N/D", "", "?"):
            self.d = copy.deepcopy(EXAMPLE)
            ini(self.d, "INI-01")["owner"] = v
            self.has("owner")

    def test_date_without_source_rejected(self):
        ini(self.d, "INI-01")["start_date"] = "2027-01"
        self.has("planning_source")

    def test_bad_date_rejected(self):
        i = ini(self.d, "INI-01"); i["start_date"] = "01/2027"; i["planning_source"] = "x"
        self.has("start_date")

    def test_start_after_end_rejected(self):
        i = ini(self.d, "INI-01"); i["start_date"] = "2027-05"; i["end_date"] = "2027-02"; i["planning_source"] = "x"
        self.has("successiva")

    def test_dependency_unknown_id(self):
        ini(self.d, "INI-02")["dependencies"] = ["INI-99"]
        self.has("inesistente")

    def test_dependency_self(self):
        ini(self.d, "INI-02")["dependencies"] = ["INI-02"]
        self.has("se stessa")

    def test_dependency_cycle(self):
        ini(self.d, "INI-01")["dependencies"] = ["INI-04"]
        self.has("circolari")

    def test_dependency_dates_incoherent(self):
        a, b = ini(self.d, "INI-01"), ini(self.d, "INI-02")
        a["end_date"] = "2027-06-30"; b["start_date"] = "2027-03-01"
        a["planning_source"] = b["planning_source"] = "x"
        self.has("precede la fine")

    def test_duplicate_id(self):
        self.d["initiatives"][1]["id"] = "INI-01"
        self.has("duplicato")

    def test_priority_without_approved_criteria(self):
        self.d["criteria"]["approved"] = False
        self.has("senza criteri approvati")

    def test_priority_null_without_criteria_ok(self):
        self.d["criteria"] = {"approved": False}
        for i in self.d["initiatives"]:
            i["priority"] = None; i["priority_basis"] = None
        self.assertEqual(errs_of(self.d), [])

    def test_forbidden_keys(self):
        for k in ("garanzia_esito", "conformita_attestata", "guaranteed_roi"):
            d = copy.deepcopy(EXAMPLE); ini(d, "INI-01")[k] = True
            self.assertTrue(any("chiave vietata" in e for e in errs_of(d)), k)

    def test_non_complete_requires_reason(self):
        self.d["outcome_reason"] = ""
        self.has("outcome_reason")

    def test_complete_with_unknown_perimeter_rejected(self):
        self.d["outcome"] = "COMPLETO"; self.d["perimetro"] = None
        self.has("perimetro ignoto")

    def test_complete_with_missing_items_rejected(self):
        self.d["outcome"] = "COMPLETO"
        self.has("MANCANTE")

    def test_null_perimeter_allowed_when_partial(self):
        self.d["perimetro"] = None
        self.assertEqual(errs_of(self.d), [])

    def test_placeholder_perimeter_rejected(self):
        self.d["perimetro"] = "da definire"
        self.has("perimetro")

    def test_verificato_requires_evidence(self):
        ini(self.d, "INI-02")["status"] = "VERIFICATO"
        self.has("VERIFICATO senza evidenze")

    def test_unresolved_status_requires_resolution(self):
        ini(self.d, "INI-03")["resolution"] = ""
        self.has("resolution")

    def test_evidence_requires_date(self):
        ini(self.d, "INI-01")["evidence"][0]["date"] = "15/11/2026"
        self.has("AAAA-MM-GG")

    def test_milestone_approved_needs_initiative_approved(self):
        ini(self.d, "INI-01")["milestones"][0]["status"] = "DECISIONE_APPROVATA"
        self.has("non è DECISIONE_APPROVATA")

    def test_priority_before_prerequisite_rejected(self):
        ini(self.d, "INI-02")["priority"] = 1
        ini(self.d, "INI-01")["priority"] = 2
        self.has("prerequisito")

    def test_priority_equal_to_prerequisite_allowed(self):
        ini(self.d, "INI-02")["priority"] = 1
        self.assertEqual(errs_of(self.d), [])

    def test_priority_order_ignored_when_prerequisite_priority_null(self):
        ini(self.d, "INI-01")["priority"] = None; ini(self.d, "INI-01")["priority_basis"] = None
        ini(self.d, "INI-02")["priority"] = 1
        self.assertEqual(errs_of(self.d), [])

    def test_priority_before_second_prerequisite_rejected(self):
        ini(self.d, "INI-04")["priority"] = 1  # dipende da INI-01 (1) e INI-03 (3)
        self.has("INI-04: priority 1 precede")

    def test_bool_priority_rejected(self):
        ini(self.d, "INI-01")["priority"] = True
        self.has("priority")

    def test_null_acceptance_and_verification_ok_for_missing(self):
        i = ini(self.d, "INI-05")
        i["acceptance_criteria"] = None; i["verification"] = None
        self.assertEqual(errs_of(self.d), [])

    def test_null_acceptance_and_verification_ok_for_declared(self):
        i = ini(self.d, "INI-02")
        i["status"] = "DICHIARATO"; i["acceptance_criteria"] = None; i["verification"] = None
        self.assertEqual(errs_of(self.d), [])

    def test_null_acceptance_rejected_for_proposed(self):
        ini(self.d, "INI-01")["acceptance_criteria"] = None
        self.has("acceptance_criteria mancanti")

    def test_null_verification_rejected_for_proposed(self):
        ini(self.d, "INI-01")["verification"] = None
        self.has("verifica mancante")

    def test_empty_acceptance_list_rejected_even_for_missing(self):
        ini(self.d, "INI-05")["acceptance_criteria"] = []
        self.has("acceptance_criteria")

    def test_placeholder_acceptance_rejected_even_for_missing(self):
        ini(self.d, "INI-05")["acceptance_criteria"] = ["da definire"]
        self.has("acceptance_criteria")

    def test_placeholder_verification_rejected(self):
        ini(self.d, "INI-05")["verification"] = "TBD"
        self.has("verification")

    def test_absent_keys_rejected_for_proposed(self):
        del ini(self.d, "INI-01")["acceptance_criteria"]
        self.has("acceptance_criteria mancanti")


if __name__ == "__main__":
    unittest.main()
