import copy, importlib.util, json, pathlib, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1] / "digital-architecture-planner"
spec = importlib.util.spec_from_file_location("vz", ROOT / "scripts" / "validate_architecture.py")
vz = importlib.util.module_from_spec(spec); spec.loader.exec_module(vz)
EXAMPLE = json.loads((ROOT / "references" / "example-architecture.json").read_text(encoding="utf-8"))
REF = {"reference": "Messaggio (sintetico)", "date": "2026-11-30"}


def find(doc, key, iid):
    return next(i for i in doc[key] if i["id"] == iid)


class Validator(unittest.TestCase):
    def setUp(self):
        self.d = copy.deepcopy(EXAMPLE)

    def errs(self):
        return vz.validate(self.d)

    def has(self, text):
        self.assertTrue(any(text in e for e in self.errs()), self.errs())

    def ok(self):
        self.assertEqual(self.errs(), [])

    def req(self, i): return find(self.d, "requirements", i)
    def con(self, i): return find(self.d, "constraints", i)
    def gap(self, i): return find(self.d, "gaps", i)
    def cri(self, i): return find(self.d, "criteria", i)
    def opt(self, i): return find(self.d, "options", i)

    # esempio e CLI
    def test_example_is_valid(self):
        self.assertEqual(vz.validate(EXAMPLE), [])

    def test_cli_on_example(self):
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "validate_architecture.py"),
                            str(ROOT / "references" / "example-architecture.json")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_cli_rejects_invalid(self):
        self.req("REQ-01")["status"] = "FATTO"
        p = pathlib.Path(__file__).parent / "_tmp_invalid_architecture.json"
        try:
            p.write_text(json.dumps(self.d), encoding="utf-8")
            r = subprocess.run([sys.executable, str(ROOT / "scripts" / "validate_architecture.py"), str(p)],
                               capture_output=True, text=True)
        finally:
            p.unlink()
        self.assertEqual(r.returncode, 1)
        self.assertIn("ERRORE", r.stdout)

    # vocabolario
    def test_invalid_status_lists_allowed(self):
        self.req("REQ-01")["status"] = "STATO_INESISTENTE"
        e = next(e for e in self.errs() if "status non valido" in e)
        for s in vz.STATUSES:
            self.assertIn(s, e)

    def test_obsolete_status_rejected(self):
        self.req("REQ-01")["status"] = "CONFERMATO"
        self.has("status non valido")

    def test_invalid_outcome_lists_allowed(self):
        self.d["outcome"] = "FATTO"
        e = next(e for e in self.errs() if "outcome non valido" in e)
        for s in vz.OUTCOMES:
            self.assertIn(s, e)

    def test_requirement_cannot_be_proposta(self):
        self.req("REQ-03")["status"] = "PROPOSTA"
        self.has("non ammesso qui")

    # null-friendly
    def test_null_fields_allowed_for_missing_requirement(self):
        r = self.req("REQ-03")
        self.assertIsNone(r["description"]); self.assertIsNone(r["verification"]); self.assertIsNone(r["value"])
        self.ok()

    def test_null_committente_and_perimetro_ok(self):
        self.d["committente"] = None; self.d["perimetro"] = None
        self.ok()

    def test_placeholder_rejected_as_whole_value(self):
        for v in ("n.d.", "non indicato", "TBD", "da definire", "ignoto", "unknown", "-", ""):
            self.setUp(); self.req("REQ-01")["description"] = v; self.has("description")
            self.setUp(); self.req("REQ-01")["verification"] = v; self.has("verification")
            self.setUp(); self.req("REQ-02")["unit"] = v; self.has("unit")
            self.setUp(); self.req("REQ-02")["source"] = v; self.has("source")
            self.setUp(); self.opt("OPT-01")["description"] = v; self.has("description")
        self.setUp(); self.d["perimetro"] = "non indicato"; self.has("perimetro")
        self.setUp(); self.d["committente"] = "n.d."; self.has("committente")

    def test_short_legitimate_description_allowed(self):
        self.req("REQ-01")["description"] = "Non è indicato il fornitore dell'ERP"
        self.ok()

    def test_text_value_rejected(self):
        self.req("REQ-02")["value"] = "n.d."
        self.has("value deve essere un numero")

    def test_negative_and_bool_value_rejected(self):
        self.req("REQ-02")["value"] = -1; self.has("value deve essere un numero")
        self.setUp(); self.req("REQ-02")["value"] = True; self.has("value deve essere un numero")

    def test_zero_allowed_with_unit_and_source(self):
        self.req("REQ-02")["value"] = 0
        self.ok()

    def test_zero_rejected_without_unit_and_source(self):
        r = self.req("REQ-03"); r["value"] = 0; r["status"] = "DICHIARATO"; r["declared_ref"] = REF
        self.has("richiede unit"); self.has("richiede source")

    def test_value_with_missing_status_rejected(self):
        r = self.req("REQ-03"); r["value"] = 5; r["unit"] = "ore"; r["source"] = "x"
        self.has("non ammesso con status MANCANTE")

    def test_percent_over_100_rejected(self):
        r = self.req("REQ-02"); r["unit"] = "%"; r["value"] = 120
        self.has("oltre 100")

    def test_percent_within_100_ok(self):
        r = self.req("REQ-02"); r["unit"] = "%"; r["value"] = 99.5
        self.ok()

    # VERIFICATO / DICHIARATO / evidenze
    def test_verificato_requires_examined_evidence(self):
        self.req("REQ-01")["evidence"][0]["examined"] = False
        self.has("VERIFICATO richiede")

    def test_verificato_with_chat_statement_rejected(self):
        self.req("REQ-01")["evidence"] = [{"source": "Messaggio in chat", "date": "2026-12-01", "type": "dichiarazione", "examined": True}]
        self.has("dichiarazione in chat")

    def test_verificato_with_document_received_but_not_examined_rejected(self):
        self.req("REQ-01")["evidence"][0]["examined"] = False
        self.has("citato e non fornito non sono VERIFICATO")

    def test_evidence_requires_date_type_examined(self):
        self.req("REQ-01")["evidence"][0]["date"] = "01/12/2026"; self.has("source e date")
        self.setUp(); del self.req("REQ-01")["evidence"][0]["examined"]; self.has("examined")
        self.setUp(); self.req("REQ-01")["evidence"][0]["type"] = "voce"; self.has("type non valido")

    def test_evidence_partial_date_ok(self):
        self.req("REQ-01")["evidence"][0]["date"] = "2026-10"
        self.ok()
        self.req("REQ-01")["evidence"][0]["date"] = "2026"
        self.ok()

    def test_dichiarato_requires_reference(self):
        self.req("REQ-02")["declared_ref"] = None
        self.has("DICHIARATO richiede declared_ref")

    def test_dichiarato_placeholder_or_undated_reference_rejected(self):
        self.req("REQ-02")["declared_ref"] = {"reference": "n.d.", "date": "2026-11-28"}; self.has("DICHIARATO richiede declared_ref")
        self.setUp(); self.req("REQ-02")["declared_ref"] = {"reference": "Messaggio", "date": "ieri"}; self.has("DICHIARATO richiede declared_ref")

    def test_da_confermare_requires_basis(self):
        r = self.req("REQ-02"); r["status"] = "DA_CONFERMARE"; r["declared_ref"] = None
        self.has("DA_CONFERMARE richiede")

    def test_da_confermare_with_reference_ok(self):
        self.req("REQ-02")["status"] = "DA_CONFERMARE"
        self.ok()

    # CONFLITTO_FONTI
    def test_conflict_with_two_documents_ok(self):
        self.assertEqual(self.req("REQ-04")["status"], "CONFLITTO_FONTI")
        self.ok()

    def test_conflict_with_one_source_rejected(self):
        self.req("REQ-04")["evidence"] = self.req("REQ-04")["evidence"][:1]
        self.has("CONFLITTO_FONTI richiede almeno due")

    def test_conflict_with_same_source_twice_rejected(self):
        ev = self.req("REQ-04")["evidence"]; ev[1]["source"] = ev[0]["source"]
        self.has("CONFLITTO_FONTI richiede almeno due")

    def test_conflict_with_declaration_rejected(self):
        self.req("REQ-04")["evidence"][1]["type"] = "dichiarazione"
        self.has("CONFLITTO_FONTI richiede almeno due")

    def test_conflict_with_value_rejected(self):
        r = self.req("REQ-04"); r["value"] = 5; r["unit"] = "anni"; r["source"] = "x"
        self.has("CONFLITTO_FONTI richiede value null")

    # CONFLITTO_FONTI solo con almeno un testo esaminato (decisione del 2026-12-16)
    def test_conflict_examined_plus_cited_ok(self):
        ev = self.req("REQ-04")["evidence"]
        ev[1]["examined"] = False; ev[1]["date"] = None   # secondo documento solo citato
        self.ok()

    def test_conflict_two_cited_rejected(self):
        for e in self.req("REQ-04")["evidence"]:
            e["examined"] = False; e["date"] = None
        self.has("almeno una delle evidenze documentali in contrasto sia un testo esaminato")

    def test_two_cited_as_da_confermare_ok(self):
        it = self.req("REQ-04"); it["status"] = "DA_CONFERMARE"
        for n, e in enumerate(it["evidence"]):
            e["examined"] = False; e["date"] = None
            e["reported_value"] = 10 + n; e["reported_unit"] = "anni"
        it["resolution"] = "Copie dei due documenti, con data, per confrontare le cifre"
        self.assertIsNone(it["value"])
        self.ok()

    # resolution / reason
    def test_resolution_required(self):
        self.req("REQ-03")["resolution"] = ""
        self.has("resolution")

    def test_not_applicable_requires_reason(self):
        r = self.req("REQ-03"); r["status"] = "NON_APPLICABILE"; r["resolution"] = None
        self.has("NON_APPLICABILE richiede reason")

    def test_not_applicable_with_reason_ok(self):
        r = self.req("REQ-03"); r["status"] = "NON_APPLICABILE"; r["resolution"] = None
        r["reason"] = "Il reparto non usa interfacce utente"
        self.ok()

    # requisiti, vincoli, lacune
    def test_requirement_bad_category_rejected(self):
        self.req("REQ-01")["category"] = "magia"
        self.has("category non valida")

    def test_constraint_bad_category_rejected(self):
        self.con("CON-01")["category"] = "magia"
        self.has("category non valida")

    def test_constraint_ipotesi_requires_resolution(self):
        self.con("CON-02")["resolution"] = None
        self.has("resolution")

    def test_constraint_numeric_requires_unit_source(self):
        c = self.con("CON-01"); c["value"] = 8
        self.has("richiede unit"); self.has("richiede source")

    def test_gap_requires_existing_requirement(self):
        self.gap("GAP-01")["related_requirements"] = ["REQ-99"]
        self.has("inesistente")
        self.setUp(); g = self.gap("GAP-01"); g["related_requirements"] = []; g["status"] = "IPOTESI"
        self.has("related_requirements richiede")

    def test_gap_on_current_state_without_requirement_ok(self):
        # tema 9: «il gestionale attuale non ha interfacce verso l'ERP», nessun requisito ancora noto
        g = self.gap("GAP-01"); g["related_requirements"] = []
        g["resolution"] = "Requisito di integrazione da definire con il committente"
        self.ok()
        for o in self.d["options"]:
            o["gaps_addressed"] = [x for x in o["gaps_addressed"] if x != "GAP-01"]
        g["resolution"] = None
        self.has("lacuna senza requisito collegato")

    def test_gap_without_requirement_blocks_complete(self):
        d = self._complete_doc()
        d["gaps"] = [{"id": "GAP-09", "description": "Il gestionale attuale non espone interfacce verso l'ERP",
                      "related_requirements": [], "status": "VERIFICATO",
                      "evidence": [{"source": "Inventario IT, testo incollato (sintetico)", "date": "2026-10-15",
                                    "type": "documento", "examined": True}],
                      "declared_ref": None, "resolution": "Requisito di integrazione da definire"}]
        self.assertTrue(any("lacune senza requisito collegato" in e for e in vz.validate(d)))

    def test_satisfies_requirements_renamed(self):
        # tema 8: «soddisfa» era un giudizio tecnico implicito; targets_requirements = requisiti che l'opzione intende coprire
        o = self.opt("OPT-02"); o["satisfies_requirements"] = o.pop("targets_requirements")
        self.has("satisfies_requirements non è più ammesso")

    def test_empty_optional_sections_ok(self):
        self.d["constraints"] = []; self.d["gaps"] = []
        for o in self.d["options"]:
            o["constraints_refs"] = []; o["gaps_addressed"] = []
        self.ok()

    def test_duplicate_id_across_sections_rejected(self):
        self.gap("GAP-01")["id"] = "REQ-01"
        self.has("duplicato")

    def test_duplicate_id_with_assumption_rejected(self):
        self.opt("OPT-02")["assumptions"][0]["id"] = "ASM-01"
        self.has("duplicato")

    # criteri
    def test_criterion_proposta_requires_resolution(self):
        self.cri("CRI-02")["resolution"] = None
        self.has("resolution")

    def test_criterion_decision_requires_decision_ref(self):
        self.cri("CRI-02")["status"] = "DECISIONE_APPROVATA"
        self.has("decision_ref")

    def test_criterion_decision_with_ref_ok(self):
        c = self.cri("CRI-02"); c["status"] = "DECISIONE_APPROVATA"; c["decision_ref"] = REF
        self.ok()

    def test_criterion_verificato_rejected(self):
        self.cri("CRI-01")["status"] = "VERIFICATO"
        self.has("non ammesso qui")

    def test_criteria_note_unknown_criterion_rejected(self):
        self.opt("OPT-01")["criteria_notes"][0]["criterion_ref"] = "CRI-99"
        self.has("criteria_notes")

    # opzioni
    def test_option_status_other_rejected(self):
        self.opt("OPT-01")["status"] = "VERIFICATO"
        self.has("PROPOSTA o DECISIONE_APPROVATA")

    def test_option_approved_requires_decision_ref(self):
        self.opt("OPT-01")["status"] = "DECISIONE_APPROVATA"
        self.has("decision_ref")

    def test_option_approved_with_decision_ref_ok(self):
        o = self.opt("OPT-01"); o["status"] = "DECISIONE_APPROVATA"; o["decision_ref"] = REF
        self.ok()

    def test_option_bad_type_rejected(self):
        self.opt("OPT-01")["type"] = "magia"
        self.has("type non valido")

    def test_option_unknown_requirement_rejected(self):
        self.opt("OPT-01")["targets_requirements"] = ["REQ-99"]
        self.has("targets_requirements a id inesistente")

    def test_option_unknown_constraint_and_gap_rejected(self):
        self.opt("OPT-01")["constraints_refs"] = ["CON-99"]; self.has("constraints_refs a id inesistente")
        self.setUp(); self.opt("OPT-01")["gaps_addressed"] = ["GAP-99"]; self.has("gaps_addressed a id inesistente")

    def test_option_requires_assumptions(self):
        self.opt("OPT-01")["assumptions"] = []
        self.has("assumptions richiede")

    def test_non_intervenire_may_have_no_assumptions(self):
        self.assertEqual(self.opt("OPT-03")["assumptions"], [])
        self.ok()

    def test_option_assumption_must_not_be_verificato_without_evidence(self):
        self.opt("OPT-01")["assumptions"][0]["status"] = "VERIFICATO"
        self.has("VERIFICATO richiede")

    def test_option_requires_verification_criteria(self):
        self.opt("OPT-01")["verification_criteria"] = []
        self.has("verification_criteria")
        self.setUp(); self.opt("OPT-01")["verification_criteria"] = ["da definire"]
        self.has("verification_criteria")

    def test_option_depends_on_unknown_rejected(self):
        self.opt("OPT-01")["depends_on"] = ["OPT-99"]
        self.has("depends_on a id inesistente")

    def test_option_depends_on_itself_rejected(self):
        self.opt("OPT-01")["depends_on"] = ["OPT-01"]
        self.has("depends_on punta a se stessa")

    def test_option_dependency_cycle_rejected(self):
        self.opt("OPT-01")["depends_on"] = ["OPT-02"]; self.opt("OPT-02")["depends_on"] = ["OPT-01"]
        self.has("circolari")

    def test_option_dependency_chain_ok(self):
        self.opt("OPT-01")["depends_on"] = ["OPT-02"]
        self.ok()

    def test_external_dependencies_placeholder_rejected(self):
        self.opt("OPT-01")["external_dependencies"] = ["TBD"]
        self.has("external_dependencies")

    def test_risk_requires_resolution_when_ipotesi(self):
        self.opt("OPT-01")["risks"][0]["resolution"] = None
        self.has("resolution")

    # TCO
    def test_tco_required_as_object(self):
        del self.opt("OPT-01")["tco"]
        self.has("tco richiesto")

    def test_tco_missing_is_null_with_resolution(self):
        t = self.opt("OPT-01")["tco"]
        self.assertEqual(t["status"], "MANCANTE"); self.assertIsNone(t["value"])
        self.ok()

    def test_tco_value_requires_unit_period_source(self):
        t = self.opt("OPT-01")["tco"]; t["status"] = "DICHIARATO"; t["declared_ref"] = REF; t["value"] = 1000
        self.has("tco: value valorizzato richiede unit"); self.has("tco: value valorizzato richiede source")
        self.assertFalse(any("richiede period" in e for e in self.errs()))  # DICHIARATO: period null ammesso

    def test_tco_verificato_requires_period(self):
        t = self.opt("OPT-02")["tco"]; t["status"] = "VERIFICATO"; t["period"] = None; t["horizon"] = None
        t["evidence"] = [{"source": "Preventivo (sintetico)", "date": "2026-11-30", "type": "documento", "examined": True}]
        self.has("richiede period")

    def test_tco_verificato_with_horizon_ok(self):
        # «su tre anni» senza date: la durata va in horizon (tema 3)
        t = self.opt("OPT-02")["tco"]; t["status"] = "VERIFICATO"; t["period"] = None
        t["horizon"] = {"value": 3, "unit": "anni"}
        t["evidence"] = [{"source": "Preventivo, testo incollato (sintetico)", "date": "2026-11-12", "type": "documento", "examined": True}]
        self.ok()

    def test_horizon_shape_rejected(self):
        for bad in ({"value": 0, "unit": "anni"}, {"value": 3, "unit": "trimestri"}, "tre anni", {"value": "3", "unit": "anni"}):
            self.setUp(); self.opt("OPT-02")["tco"]["horizon"] = bad
            self.has("horizon deve essere null")

    def test_horizon_without_value_rejected(self):
        t = self.opt("OPT-01")["tco"]; t["horizon"] = {"value": 3, "unit": "anni"}
        self.has("horizon ammesso solo con un value")

    def test_duration_in_text_rejected(self):
        self.opt("OPT-02")["tco"]["source"] = "Preventivo su 3 anni"
        self.has("contiene una cifra")

    def test_tco_verificato_with_examined_quote_ok(self):
        t = self.opt("OPT-02")["tco"]; t["status"] = "VERIFICATO"
        t["evidence"] = [{"source": "Preventivo (sintetico)", "date": "2026-11-30", "type": "documento", "examined": True}]
        self.ok()

    def test_tco_zero_without_source_rejected(self):
        t = self.opt("OPT-01")["tco"]; t["value"] = 0; t["status"] = "DICHIARATO"; t["declared_ref"] = REF
        self.has("richiede source")

    def test_tco_period_inverted_rejected(self):
        self.opt("OPT-02")["tco"]["period"] = {"from": "2029", "to": "2027"}
        self.has("successiva")

    def test_tco_text_value_rejected(self):
        self.opt("OPT-02")["tco"]["value"] = "circa 40k"
        self.has("value deve essere un numero")

    # nessuna scelta, nessuna garanzia
    def test_forbidden_keys(self):
        for k in ("garanzia_esito", "conformita_attestata", "guaranteed_roi", "activated", "certificazione", "deployed",
                  "scelta", "selected_option", "recommended", "raccomandazione", "preferred", "fornitore_scelto",
                  "punteggio", "score", "ranking", "classifica", "winner"):
            d = copy.deepcopy(EXAMPLE); find(d, "options", "OPT-01")[k] = True
            self.assertTrue(any("chiave vietata" in e for e in vz.validate(d)), k)

    def test_forbidden_key_at_root_rejected(self):
        self.d["opzione_raccomandata"] = "OPT-02"
        self.has("chiave vietata")

    def test_merit_phrases_rejected_in_option_text(self):
        for phrase in ("Si raccomanda questa strada", "È l'opzione migliore", "Soluzione consigliata", "Scelta ottimale",
                       "È preferibile", "Conviene adottarla", "Soluzione vincente"):
            self.setUp(); self.opt("OPT-01")["description"] = phrase
            self.has("conclusione di merito")

    def test_merit_phrases_rejected_in_notes_risks_assumptions(self):
        self.opt("OPT-01")["criteria_notes"][0]["note"] = "È la migliore sul costo"
        self.has("conclusione di merito")
        self.setUp(); self.opt("OPT-01")["risks"][0]["description"] = "Da adottare comunque"
        self.has("conclusione di merito")
        self.setUp(); self.opt("OPT-01")["assumptions"][0]["description"] = "Si consiglia di procedere"
        self.has("conclusione di merito")

    def test_neutral_comparison_text_allowed(self):
        self.opt("OPT-01")["criteria_notes"][0]["note"] = "Richiede finestre di fermo concordate; il costo è ignoto"
        self.opt("OPT-01")["description"] = "Sviluppo interno sul gestionale attuale; migliorare le interfacce richiede analisi"
        self.ok()

    # scheda
    def test_invalid_review_status(self):
        self.d["review_status"] = "APPROVATA"
        self.has("review_status non valido")

    def test_review_approved_requires_decision_ref(self):
        self.d["review_status"] = "DECISIONE_APPROVATA"
        self.has("decision_ref")

    def test_review_approved_with_decision_ref_ok(self):
        self.d["review_status"] = "DECISIONE_APPROVATA"; self.d["decision_ref"] = REF
        self.ok()

    def test_proposta_requires_pending_decisions(self):
        self.d["pending_decisions"] = []
        self.has("pending_decisions")

    def test_empty_requirements_rejected(self):
        self.d["requirements"] = []
        self.has("requirements")

    def test_options_may_be_empty_when_no_data(self):
        self.d["options"] = []; self.d["gaps"] = []
        self.ok()

    # esito
    def test_non_complete_requires_reason(self):
        self.d["outcome_reason"] = ""
        self.has("outcome_reason")

    def test_placeholder_reason_rejected(self):
        self.d["outcome_reason"] = "n.d."
        self.has("outcome_reason")

    def test_complete_with_unknown_perimeter_rejected(self):
        d = self._complete_doc(); d["perimetro"] = None
        self.assertTrue(any("perimetro ignoto" in e for e in vz.validate(d)))

    def test_complete_with_missing_items_rejected(self):
        self.d["outcome"] = "COMPLETO"
        self.has("MANCANTE")

    def test_complete_with_conflict_rejected(self):
        self.d["outcome"] = "COMPLETO"
        self.has("CONFLITTO_FONTI")

    def test_complete_with_unexamined_evidence_rejected(self):
        d = self._complete_doc(); d["requirements"][0]["evidence"][0]["examined"] = False
        self.assertTrue(any("non esaminate" in e or "VERIFICATO richiede" in e for e in vz.validate(d)))
        d = self._complete_doc(); d["requirements"][0]["status"] = "DICHIARATO"; d["requirements"][0]["declared_ref"] = REF
        d["requirements"][0]["resolution"] = "x"; d["requirements"][0]["evidence"][0]["examined"] = False
        self.assertTrue(any("non esaminate" in e for e in vz.validate(d)))

    def _complete_doc(self):
        d = copy.deepcopy(EXAMPLE)
        d["outcome"] = "COMPLETO"; d["outcome_reason"] = None
        d["requirements"] = [r for r in d["requirements"] if r["id"] in ("REQ-01", "REQ-02")]
        d["gaps"] = []
        d["options"] = [o for o in d["options"] if o["id"] in ("OPT-02", "OPT-03")]
        o = find(d, "options", "OPT-02"); o["gaps_addressed"] = []; o["constraints_refs"] = ["CON-01"]
        d["constraints"] = [c for c in d["constraints"] if c["id"] == "CON-01"]
        d["criteria"] = [c for c in d["criteria"] if c["id"] == "CRI-01"]
        # il TCO è un fatto: per COMPLETO serve il preventivo esaminato e datato (VERIFICATO)
        t = find(d, "options", "OPT-02")["tco"]
        t.update({"status": "VERIFICATO", "declared_ref": None, "resolution": None,
                  "evidence": [{"source": "Preventivo, testo incollato dall'utente (sintetico)", "date": "2026-11-12",
                                "type": "documento", "examined": True}]})
        return d

    def test_complete_with_declared_tco_rejected(self):
        d = self._complete_doc(); d["options"][0]["tco"] = copy.deepcopy(find(EXAMPLE, "options", "OPT-02")["tco"])
        self.assertTrue(any("TCO e lacune sullo stato attuale (fatti)" in e for e in vz.validate(d)))

    def test_complete_with_declared_requirement_ok(self):
        d = self._complete_doc()
        self.assertEqual(find(d, "requirements", "REQ-02")["status"], "DICHIARATO")
        self.assertEqual(vz.validate(d), [])

    def test_complete_with_third_party_requirement_rejected(self):
        d = self._complete_doc(); r = find(d, "requirements", "REQ-02")
        r["declared_ref"]["third_party"] = True; r["value"] = None; r["unit"] = None
        self.assertTrue(any("dichiarazioni di terzi" in e for e in vz.validate(d)))

    def test_complete_accepted_when_all_conditions_met(self):
        self.assertEqual(vz.validate(self._complete_doc()), [])

    def test_complete_remains_proposta(self):
        d = self._complete_doc()
        self.assertEqual(d["review_status"], "PROPOSTA")
        self.assertEqual(vz.validate(d), [])

    def test_complete_with_da_confermare_rejected(self):
        d = self._complete_doc(); find(d, "requirements", "REQ-02")["status"] = "DA_CONFERMARE"
        self.assertTrue(any("DA_CONFERMARE" in e for e in vz.validate(d)))

    def test_complete_with_normative_hypothesis_constraint_ok(self):
        # tema 5: il vincolo normativo IPOTESI con rinvio allo specialista non impedisce COMPLETO
        d = self._complete_doc(); d["constraints"] = [copy.deepcopy(find(EXAMPLE, "constraints", "CON-02"))]
        find(d, "options", "OPT-02")["constraints_refs"] = ["CON-02"]
        self.assertEqual(vz.validate(d), [])

    def test_complete_with_other_hypothesis_rejected(self):
        d = self._complete_doc(); c = copy.deepcopy(find(EXAMPLE, "constraints", "CON-02")); c["category"] = "tecnico"
        d["constraints"] = [c]; find(d, "options", "OPT-02")["constraints_refs"] = ["CON-02"]
        self.assertTrue(any("requisiti e vincoli" in e and "CON-02" in e for e in vz.validate(d)))
        d = self._complete_doc(); r = find(d, "requirements", "REQ-02")
        r.update(status="IPOTESI", declared_ref=None, value=None, unit=None, source=None)
        self.assertTrue(any("requisiti e vincoli" in e and "REQ-02" in e for e in vz.validate(d)))

    def test_complete_without_verification_rejected(self):
        d = self._complete_doc(); find(d, "requirements", "REQ-01")["verification"] = None
        self.assertTrue(any("criterio di verifica" in e for e in vz.validate(d)))

    def test_complete_with_single_option_rejected(self):
        d = self._complete_doc(); d["options"] = [o for o in d["options"] if o["id"] == "OPT-02"]
        self.assertTrue(any("almeno due opzioni" in e for e in vz.validate(d)))

    def test_complete_with_unapproved_criteria_rejected(self):
        d = self._complete_doc(); d["criteria"] = [find(EXAMPLE, "criteria", "CRI-02")]
        self.assertTrue(any("criteri di confronto" in e for e in vz.validate(d)))
        d = self._complete_doc(); d["criteria"] = []
        self.assertTrue(any("criteri di confronto" in e for e in vz.validate(d)))

    def test_complete_with_missing_tco_rejected(self):
        d = self._complete_doc(); find(d, "options", "OPT-02")["tco"] = copy.deepcopy(find(EXAMPLE, "options", "OPT-01")["tco"])
        self.assertTrue(any("MANCANTE" in e for e in vz.validate(d)))

    def test_partial_with_null_perimeter_ok(self):
        self.d["perimetro"] = None
        self.ok()

    def test_bloccato_da_fonti_requires_source_problem(self):
        self.d["outcome"] = "BLOCCATO_DA_FONTI"
        r = self.req("REQ-04"); r["status"] = "MANCANTE"; r["evidence"] = []
        self.has("BLOCCATO_DA_FONTI richiede")

    def _only_conflict(self):
        self.d["requirements"] = [r for r in self.d["requirements"] if r["id"] in ("REQ-03", "REQ-04")]
        self.d["gaps"] = []; self.d["options"] = []

    def test_bloccato_da_fonti_ok_with_conflict(self):
        self._only_conflict(); self.d["outcome"] = "BLOCCATO_DA_FONTI"
        self.ok()

    def test_bloccato_with_requirement_results_rejected(self):
        for oc in ("BLOCCATO_DA_FONTI", "BLOCCATO_DA_DATI"):
            self.d["outcome"] = oc
            self.has("incompatibile con risultati registrati")

    def test_bloccato_da_fonti_with_null_perimeter_rejected(self):
        self._only_conflict(); self.d["outcome"] = "BLOCCATO_DA_FONTI"; self.d["perimetro"] = None
        self.has("BLOCCATO_DA_FONTI con perimetro null")

    def test_partial_without_requirement_results_rejected(self):
        self._only_conflict()
        self.has("richiede almeno un risultato")

    def test_bloccato_da_dati_with_null_perimeter_ok(self):
        self._only_conflict(); self.d["outcome"] = "BLOCCATO_DA_DATI"; self.d["perimetro"] = None
        self.ok()

    def test_bloccato_da_dati_rejected_when_data_complete(self):
        d = self._complete_doc(); d["outcome"] = "BLOCCATO_DA_DATI"; d["outcome_reason"] = "motivo"
        self.assertTrue(any("incompatibile con risultati registrati" in e for e in vz.validate(d)))

    def test_no_data_scenario_single_missing_requirement(self):
        d = {"committente": None, "perimetro": None, "data_riferimento": None, "review_status": "PROPOSTA",
             "decision_ref": None, "outcome": "BLOCCATO_DA_DATI",
             "outcome_reason": "Nessun dato fornito e perimetro ignoto", "pending_decisions": ["Fornire perimetro e requisiti"],
             "requirements": [{"id": "REQ-01", "title": "Requisiti funzionali", "category": "capacita", "description": None,
                               "source": None, "value": None, "unit": None, "status": "MANCANTE", "evidence": [],
                               "declared_ref": None, "resolution": "Elenco delle capacità richieste", "verification": None}],
             "constraints": [], "gaps": [], "criteria": [], "options": []}
        self.assertEqual(vz.validate(d), [])


if __name__ == "__main__":
    unittest.main()
