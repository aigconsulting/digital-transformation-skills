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
        self.has("VERIFICATO richiede")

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
        i["declared_ref"] = {"reference": "Messaggio dell'utente: «serve un catalogo dei dati»", "date": "2026-12-01"}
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

    # --- Tema 7: stati di fonte, evidenze esaminate, alternative «non intervenire»
    def test_verificato_with_declaration_rejected(self):
        i = ini(self.d, "INI-03"); i["status"] = "VERIFICATO"
        self.has("VERIFICATO richiede")

    def test_verificato_with_examined_document_ok(self):
        i = ini(self.d, "INI-01"); i["status"] = "VERIFICATO"; i["resolution"] = None
        self.assertEqual(errs_of(self.d), [])

    def test_evidence_requires_examined(self):
        del ini(self.d, "INI-01")["evidence"][0]["examined"]
        self.has("examined true/false")

    def test_conflict_with_declaration_rejected(self):
        ini(self.d, "INI-06")["evidence"][1]["type"] = "dichiarazione"
        self.has("CONFLITTO_FONTI richiede almeno due evidenze documentali")

    # CONFLITTO_FONTI solo con almeno un testo esaminato (decisione del 2026-12-16)
    def test_conflict_examined_plus_cited_ok(self):
        ev = ini(self.d, "INI-06")["evidence"]
        ev[1]["examined"] = False; ev[1]["date"] = None   # secondo documento solo citato
        self.assertEqual(errs_of(self.d), [])

    def test_conflict_two_cited_rejected(self):
        for e in ini(self.d, "INI-06")["evidence"]:
            e["examined"] = False; e["date"] = None
        self.has("almeno una delle evidenze documentali in contrasto sia un testo esaminato")

    def test_two_cited_as_da_confermare_ok(self):
        it = ini(self.d, "INI-06"); it["status"] = "DA_CONFERMARE"
        for e in it["evidence"]:
            e["examined"] = False; e["date"] = None
        it["resolution"] = "Copie dei due documenti, con data, per confrontare gli anni riportati"
        self.assertEqual(errs_of(self.d), [])

    def test_conflict_reported_date_accepted(self):
        self.assertEqual(ini(self.d, "INI-06")["evidence"][0]["reported_date"], "2024")
        ini(self.d, "INI-06")["evidence"][0]["reported_date"] = "settembre 2027"
        self.has("reported_date")

    def test_date_in_title_rejected(self):
        ini(self.d, "INI-06")["title"] = "Avvio del gestionale: settembre 2027 o marzo 2027"
        self.has("title contiene una data")

    def test_figure_in_evidence_source_rejected(self):
        ini(self.d, "INI-01")["evidence"][0]["source"] = "Mappa processo: 12 ore di fermo"
        self.has("contiene una cifra")

    def test_proposed_without_no_action_alternative_rejected(self):
        ini(self.d, "INI-02")["alternatives"] = []
        self.has("non intervenire")

    def test_proposed_with_other_alternatives_only_rejected(self):
        ini(self.d, "INI-01")["alternatives"] = ["Campionamento manuale su una sola linea"]
        self.has("INI-01: un'iniziativa PROPOSTA descritta richiede")

    def test_no_action_variants_accepted(self):
        for alt in ("Non introdurre un MES", "Rinviare la decisione", "Mantenere lo stato attuale"):
            d = copy.deepcopy(EXAMPLE); ini(d, "INI-02")["alternatives"] = [alt]
            self.assertEqual(errs_of(d), [], alt)

    def test_missing_initiative_needs_no_alternatives(self):
        self.assertEqual(ini(self.d, "INI-05")["alternatives"], [])
        self.assertEqual(errs_of(self.d), [])

    # --- precedenza degli esiti e perimetro (Temi 7 e 10)
    def test_blocked_by_sources_with_planned_initiatives_rejected(self):
        self.d["outcome"] = "BLOCCATO_DA_FONTI"
        self.has("incompatibile con risultati registrati")

    def test_blocked_by_data_with_planned_initiatives_rejected(self):
        self.d["outcome"] = "BLOCCATO_DA_DATI"
        self.has("incompatibile con risultati registrati")

    def _only_sources(self):
        self.d["initiatives"] = [ini(self.d, "INI-06")]
        nv = {"id": "INI-07", "title": "Verbale del comitato di progetto", "status": "NON_VERIFICABILE",
              "evidence": [], "priority": None, "priority_basis": None, "expected_benefit": None,
              "start_date": None, "end_date": None, "budget": None, "owner": None, "resources": None,
              "milestones": [], "acceptance_criteria": ["Verbale ricevuto e letto"], "alternatives": [],
              "verification": "Lettura del verbale", "dependencies": [], "resolution": "Copia del verbale"}
        self.d["initiatives"].append(nv)
        for i in self.d["initiatives"]:
            i["priority"] = None; i["priority_basis"] = None
        self.d["outcome"] = "BLOCCATO_DA_FONTI"

    def test_blocked_by_sources_ok_with_only_source_items(self):
        self._only_sources()
        self.assertEqual(errs_of(self.d), [])

    def test_blocked_by_sources_with_null_perimeter_rejected(self):
        self._only_sources(); self.d["perimetro"] = None
        self.has("BLOCCATO_DA_FONTI con perimetro null")

    def test_partial_without_planned_initiatives_rejected(self):
        self._only_sources(); self.d["outcome"] = "PARZIALE"
        self.has("richiede almeno un risultato")

    def test_perimeter_as_missing_initiative_with_others_rejected(self):
        i = ini(self.d, "INI-05"); i["title"] = "Definizione del perimetro"
        self.has("perimetro mancante va in pending_decisions")

    def test_perimeter_as_only_missing_initiative_ok(self):
        i = ini(self.d, "INI-05"); i["title"] = "Definizione del perimetro"
        self.d["initiatives"] = [i]; self.d["perimetro"] = None; self.d["outcome"] = "BLOCCATO_DA_DATI"
        self.assertEqual(errs_of(self.d), [])

    def test_header_placeholder_rejected(self):
        self.d["perimetro"] = "nuovo gestionale (da confermare)"
        self.has("perimetro")

    def test_partial_perimeter_ok(self):
        self.d["perimetro"] = "Nuovo gestionale"
        self.assertEqual(errs_of(self.d), [])

    # --- COMPLETO
    def _complete(self):
        self.d["initiatives"] = [i for i in self.d["initiatives"] if i["id"] in ("INI-01", "INI-02")]
        self.d["outcome"] = "COMPLETO"; self.d["outcome_reason"] = None

    def test_complete_ok(self):
        self._complete()
        self.assertEqual(errs_of(self.d), [])

    def test_complete_with_null_dates_and_budget_ok(self):
        self._complete()
        self.assertIsNone(ini(self.d, "INI-01")["budget"])
        self.assertEqual(errs_of(self.d), [])

    def test_complete_without_approved_criteria_rejected(self):
        self._complete(); self.d["criteria"]["approved"] = False
        for i in self.d["initiatives"]:
            i["priority"] = None; i["priority_basis"] = None
        self.has("criteri di priorità approvati")

    def test_complete_with_null_priority_rejected(self):
        self._complete(); ini(self.d, "INI-02")["priority"] = None; ini(self.d, "INI-02")["priority_basis"] = None
        self.has("priorità di ogni iniziativa")

    def test_complete_with_hypothesis_rejected(self):
        self._complete(); ini(self.d, "INI-02")["status"] = "IPOTESI"
        self.has("INI-02 (IPOTESI)")

    def test_complete_with_unexamined_evidence_rejected(self):
        self._complete(); ini(self.d, "INI-01")["evidence"][0]["examined"] = False
        self.has("non esaminati")

    # --- richieste rifiutate, domande, scheda minima
    def test_refused_request_minimal_sheet_ok(self):
        self.d["initiatives"] = []; self.d["outcome"] = "BLOCCATO_DA_DATI"
        self.d["refused_requests"] = [{"request": "Garantire il ROI della roadmap", "category": "garanzia",
                                       "reason": "Nessuna garanzia di esito", "redirect": "Simulazione di investimento con dati forniti"}]
        self.assertEqual(errs_of(self.d), [])

    def test_empty_initiatives_rejected_when_partial(self):
        self.d["initiatives"] = []
        self.has("initiatives: elenco non vuoto")

    def test_bad_refused_category_rejected(self):
        self.d["refused_requests"] = [{"request": "x y", "category": "altro", "reason": "r r", "redirect": "s s"}]
        self.has("category non valida")

    def test_max_three_questions(self):
        self.d["questions"] = ["Domanda uno?", "Domanda due?", "Domanda tre?", "Domanda quattro?"]
        self.has("al massimo 3 domande")


if __name__ == "__main__":
    unittest.main()
