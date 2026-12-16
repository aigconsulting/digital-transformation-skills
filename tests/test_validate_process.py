import copy, importlib.util, json, pathlib, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1] / "digital-process-designer"
spec = importlib.util.spec_from_file_location("vp", ROOT / "scripts" / "validate_process.py")
vp = importlib.util.module_from_spec(spec); spec.loader.exec_module(vp)
EXAMPLE = json.loads((ROOT / "references" / "example-process.json").read_text(encoding="utf-8"))
REF = {"reference": "Messaggio (sintetico)", "date": "2026-11-30"}
EV = {"source": "Procedura operativa acquisti (sintetica)", "date": "2026-09-15", "type": "documento", "examined": True}


def find(doc, key, iid):
    return next(i for i in doc[key] if i["id"] == iid)


def step(doc, sid):
    return next(s for p in doc["processes"] for s in p["steps"] if s["id"] == sid)


class Validator(unittest.TestCase):
    def setUp(self):
        self.d = copy.deepcopy(EXAMPLE)

    def errs(self):
        return vp.validate(self.d)

    def has(self, text):
        self.assertTrue(any(text in e for e in self.errs()), self.errs())

    def ok(self):
        self.assertEqual(self.errs(), [])

    def proc(self): return self.d["processes"][0]
    def step(self, i): return step(self.d, i)
    def kpi(self, i): return find(self.d, "kpis", i)
    def tgt(self, i): return find(self.d, "targets", i)
    def req(self, i): return find(self.d, "requirements", i)
    def con(self, i): return find(self.d, "constraints", i)
    def opt(self, i): return find(self.d, "options", i)
    def bot(self, i): return find(self.d, "bottlenecks", i)

    # esempio e CLI
    def test_example_is_valid(self):
        self.assertEqual(vp.validate(EXAMPLE), [])

    def test_cli_on_example(self):
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "validate_process.py"),
                            str(ROOT / "references" / "example-process.json")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_cli_rejects_invalid(self):
        self.step("STP-01")["status"] = "FATTO"
        p = pathlib.Path(__file__).parent / "_tmp_invalid_process.json"
        try:
            p.write_text(json.dumps(self.d), encoding="utf-8")
            r = subprocess.run([sys.executable, str(ROOT / "scripts" / "validate_process.py"), str(p)],
                               capture_output=True, text=True)
        finally:
            p.unlink()
        self.assertEqual(r.returncode, 1)
        self.assertIn("ERRORE", r.stdout)

    # vocabolario
    def test_invalid_status_lists_allowed(self):
        self.step("STP-01")["status"] = "STATO_INESISTENTE"
        e = next(e for e in self.errs() if "status non valido" in e)
        for s in vp.STATUSES:
            self.assertIn(s, e)

    def test_obsolete_status_rejected(self):
        self.step("STP-01")["status"] = "CONFERMATO"
        self.has("status non valido")

    def test_invalid_outcome_lists_allowed(self):
        self.d["outcome"] = "FATTO"
        e = next(e for e in self.errs() if "outcome non valido" in e)
        for s in vp.OUTCOMES:
            self.assertIn(s, e)

    def test_step_cannot_be_proposta(self):
        self.step("STP-03")["status"] = "PROPOSTA"
        self.has("non ammesso qui")

    def test_requirement_cannot_be_verificato(self):
        self.req("REQ-01")["status"] = "VERIFICATO"
        self.has("non ammesso qui")

    # null-friendly
    def test_null_actors_outputs_controls_allowed(self):
        s = self.step("STP-03")
        self.assertIsNone(s["actors"]); self.assertIsNone(s["outputs"]); self.assertIsNone(s["controls"])
        self.ok()

    def test_null_committente_and_perimetro_ok(self):
        self.d["committente"] = None; self.d["perimetro"] = None
        self.ok()

    def test_placeholder_rejected_as_whole_value(self):
        for v in ("n.d.", "non indicato", "TBD", "da definire", "ignoto", "unknown", "-", ""):
            self.setUp(); self.step("STP-01")["description"] = v; self.has("description")
            self.setUp(); self.kpi("KPI-01")["unit"] = v; self.has("unit")
            self.setUp(); self.kpi("KPI-01")["source"] = v; self.has("source")
            self.setUp(); self.kpi("KPI-01")["definition"] = v; self.has("definition")
            self.setUp(); self.kpi("KPI-01")["numerator"] = v; self.has("numerator")
            self.setUp(); self.tgt("TGT-01")["planning_source"] = v; self.has("planning_source")
            self.setUp(); self.req("REQ-01")["verification"] = v; self.has("verification")
        self.setUp(); self.d["perimetro"] = "non indicato"; self.has("perimetro")
        self.setUp(); self.d["committente"] = "n.d."; self.has("committente")

    def test_placeholder_inside_lists_rejected(self):
        self.step("STP-01")["actors"] = ["n.d."]; self.has("actors")
        self.setUp(); self.step("STP-01")["inputs"] = []; self.has("inputs")
        self.setUp(); self.step("STP-01")["controls"] = "Firma"; self.has("controls")

    def test_short_legitimate_description_allowed(self):
        self.step("STP-01")["description"] = "Non è indicato il modulo usato in caso di urgenza"
        self.step("STP-01")["controls"] = ["Nessun controllo oltre la firma"]
        self.ok()

    def test_text_value_rejected(self):
        self.kpi("KPI-01")["value"] = "n.d."
        self.has("value deve essere un numero")

    def test_negative_and_bool_value_rejected(self):
        self.kpi("KPI-01")["value"] = -2; self.has("value deve essere un numero")
        self.setUp(); self.kpi("KPI-01")["value"] = True; self.has("value deve essere un numero")

    def test_zero_allowed_when_documented(self):
        self.kpi("KPI-01")["value"] = 0
        self.ok()

    def test_zero_rejected_without_unit_and_source(self):
        k = self.kpi("KPI-02"); k["value"] = 0; k["status"] = "DICHIARATO"; k["declared_ref"] = REF
        self.has("richiede unit"); self.has("richiede source")

    def test_value_with_missing_status_rejected(self):
        k = self.kpi("KPI-02"); k["value"] = 3; k["unit"] = "ordini"; k["source"] = "x"
        k["period"] = {"from": "2026-11", "to": "2026-11"}
        self.has("non ammesso con status MANCANTE")

    def test_percent_over_100_rejected(self):
        k = self.kpi("KPI-01"); k["unit"] = "%"; k["value"] = 120
        self.has("oltre 100")

    def test_percent_within_100_ok(self):
        k = self.kpi("KPI-01"); k["unit"] = "%"; k["value"] = 60
        self.ok()

    # periodo
    def test_value_without_period_rejected_when_verified(self):
        k = self.kpi("KPI-01"); k["status"] = "VERIFICATO"; k["period"] = None
        k["evidence"] = [EV]
        self.has("richiede period")

    def test_value_without_period_ok_when_declared(self):
        self.kpi("KPI-01")["period"] = None
        self.ok()

    def test_period_bad_format_rejected(self):
        self.kpi("KPI-01")["period"] = {"from": "01/09/2026", "to": "2026-11"}
        self.has("period")

    def test_period_inverted_rejected(self):
        self.kpi("KPI-01")["period"] = {"from": "2026-12", "to": "2026-09"}
        self.has("successiva")

    def test_period_partial_precision_ok(self):
        self.kpi("KPI-01")["period"] = {"from": "2026", "to": "2026"}
        self.ok()

    # VERIFICATO / DICHIARATO / evidenze
    def test_verificato_requires_examined_evidence(self):
        self.step("STP-01")["evidence"][0]["examined"] = False
        self.has("VERIFICATO richiede")

    def test_verificato_with_chat_statement_rejected(self):
        self.step("STP-01")["evidence"] = [{"source": "Messaggio in chat", "date": "2026-12-01", "type": "dichiarazione", "examined": True}]
        self.has("dichiarazione in chat")

    def test_verificato_kpi_without_value_rejected(self):
        k = self.kpi("KPI-01"); k["value"] = None; k["evidence"] = [EV]; k["status"] = "VERIFICATO"
        self.has("VERIFICATO richiede un value")

    def test_evidence_requires_date_type_examined(self):
        self.step("STP-01")["evidence"][0]["date"] = "01/12/2026"; self.has("source e date")
        self.setUp(); del self.step("STP-01")["evidence"][0]["examined"]; self.has("examined")
        self.setUp(); self.step("STP-01")["evidence"][0]["type"] = "voce"; self.has("type non valido")

    def test_evidence_partial_date_ok(self):
        self.step("STP-01")["evidence"][0]["date"] = "2026-09"
        self.ok()

    def test_dichiarato_requires_reference(self):
        self.step("STP-02")["declared_ref"] = None
        self.has("DICHIARATO richiede declared_ref")

    def test_dichiarato_placeholder_or_undated_reference_rejected(self):
        self.step("STP-02")["declared_ref"] = {"reference": "n.d.", "date": "2026-11-27"}; self.has("DICHIARATO richiede declared_ref")
        self.setUp(); self.step("STP-02")["declared_ref"] = {"reference": "Messaggio", "date": "ieri"}; self.has("DICHIARATO richiede declared_ref")

    def test_da_confermare_requires_basis(self):
        s = self.step("STP-03"); s["declared_ref"] = None
        self.has("DA_CONFERMARE richiede")

    def test_document_cited_but_not_provided_is_dichiarato(self):
        k = self.kpi("KPI-01"); k["evidence"] = [dict(EV, examined=False)]
        self.ok()  # ammesso come DICHIARATO con evidenza non esaminata
        k["status"] = "VERIFICATO"
        self.has("VERIFICATO richiede")

    # CONFLITTO_FONTI
    def test_conflict_with_two_documents_ok(self):
        self.assertEqual(self.kpi("KPI-03")["status"], "CONFLITTO_FONTI")
        self.ok()

    def test_conflict_with_one_source_rejected(self):
        self.kpi("KPI-03")["evidence"] = self.kpi("KPI-03")["evidence"][:1]
        self.has("CONFLITTO_FONTI richiede almeno due")

    def test_conflict_with_same_source_twice_rejected(self):
        ev = self.kpi("KPI-03")["evidence"]; ev[1]["source"] = ev[0]["source"]
        self.has("CONFLITTO_FONTI richiede almeno due")

    def test_conflict_with_declaration_rejected(self):
        self.kpi("KPI-03")["evidence"][1]["type"] = "dichiarazione"
        self.has("CONFLITTO_FONTI richiede almeno due")

    def test_conflict_with_value_rejected(self):
        k = self.kpi("KPI-03"); k["value"] = 40; k["unit"] = "ordini"; k["source"] = "x"; k["period"] = {"from": "2026-11", "to": "2026-11"}
        self.has("CONFLITTO_FONTI richiede value null")

    # CONFLITTO_FONTI solo con almeno un testo esaminato (decisione del 2026-12-16)
    def test_conflict_examined_plus_cited_ok(self):
        ev = self.kpi("KPI-03")["evidence"]
        ev[1]["examined"] = False; ev[1]["date"] = None   # secondo documento solo citato
        self.ok()

    def test_conflict_two_cited_rejected(self):
        for e in self.kpi("KPI-03")["evidence"]:
            e["examined"] = False; e["date"] = None
        self.has("almeno una delle evidenze documentali in contrasto sia un testo esaminato")

    def test_two_cited_as_da_confermare_ok(self):
        it = self.kpi("KPI-03"); it["status"] = "DA_CONFERMARE"
        for n, e in enumerate(it["evidence"]):
            e["examined"] = False; e["date"] = None
            e["reported_value"] = 10 + n; e["reported_unit"] = "ordini"
        it["resolution"] = "Copie dei due documenti, con data, per confrontare le cifre"
        self.assertIsNone(it["value"])
        self.ok()

    # resolution / reason
    def test_resolution_required(self):
        self.kpi("KPI-02")["resolution"] = ""
        self.has("resolution")

    def test_not_applicable_requires_reason(self):
        k = self.kpi("KPI-02"); k["status"] = "NON_APPLICABILE"; k["resolution"] = None
        self.has("NON_APPLICABILE richiede reason")

    def test_not_applicable_with_reason_ok(self):
        k = self.kpi("KPI-02"); k["status"] = "NON_APPLICABILE"; k["resolution"] = None
        k["reason"] = "Il passo non genera errori di trascrizione: nessuna trascrizione"
        self.ok()

    # AS-IS: processi, passi, colli di bottiglia
    def test_empty_processes_rejected(self):
        self.d["processes"] = []
        self.has("processes")

    def test_missing_process_with_no_steps_ok(self):
        self.d["processes"] = [{"id": "PRC-01", "title": "Processo citato", "status": "MANCANTE", "evidence": [], "declared_ref": None,
                                "resolution": "Descrizione del processo con passi e attori", "steps": []}]
        for k in ("bottlenecks", "kpis", "targets", "requirements", "options"):
            self.d[k] = []
        self.d["constraints"] = []
        self.d["outcome"] = "BLOCCATO_DA_DATI"
        self.ok()

    def test_duplicate_id_across_sections_rejected(self):
        self.bot("BOT-01")["id"] = "STP-01"
        self.has("duplicato")

    def test_duplicate_id_with_assumption_rejected(self):
        self.opt("OPT-02")["assumptions"][0]["id"] = "ASM-01"
        self.has("duplicato")

    def test_bottleneck_requires_existing_step(self):
        self.bot("BOT-01")["step_refs"] = ["STP-99"]; self.has("step_refs a id inesistente")
        self.setUp(); self.bot("BOT-01")["step_refs"] = []; self.has("step_refs richiede")

    def test_bottleneck_unknown_kpi_rejected(self):
        self.bot("BOT-01")["related_kpis"] = ["KPI-99"]
        self.has("related_kpis a id inesistente")

    def test_bottleneck_without_evidence_is_ipotesi_or_dichiarato(self):
        b = self.bot("BOT-01"); b["declared_ref"] = None
        self.has("DICHIARATO richiede declared_ref")

    # KPI
    def test_kpi_unknown_process_rejected(self):
        self.kpi("KPI-01")["process_ref"] = "PRC-99"
        self.has("process_ref a id inesistente")

    def test_kpi_step_must_belong_to_process(self):
        self.kpi("KPI-01")["step_ref"] = "STP-99"
        self.has("step_ref")

    def test_kpi_bad_category_rejected(self):
        self.kpi("KPI-01")["category"] = "magia"
        self.has("category non valida")

    # target (separati dalla baseline)
    def test_target_null_value_ok(self):
        self.assertIsNone(self.tgt("TGT-01")["value"])
        self.ok()

    def test_target_with_value_requires_source_and_unit(self):
        t = self.tgt("TGT-01"); t["value"] = 1
        self.has("richiede unit"); self.has("planning_source")

    def test_target_with_value_and_source_ok(self):
        t = self.tgt("TGT-01"); t["value"] = 1; t["unit"] = "giorni lavorativi"; t["planning_source"] = "Messaggio della direzione del 2026-12-01 (sintetico)"
        t["period"] = {"from": "2027", "to": "2027"}
        self.ok()

    def test_target_unit_must_match_baseline(self):
        t = self.tgt("TGT-01"); t["value"] = 4; t["unit"] = "ore"; t["planning_source"] = "x reale"
        self.has("unit diversa")

    def test_target_period_without_source_rejected(self):
        self.tgt("TGT-01")["period"] = {"from": "2027", "to": "2027"}
        self.has("planning_source")

    def test_target_unknown_kpi_rejected(self):
        self.tgt("TGT-01")["kpi_ref"] = "KPI-99"
        self.has("kpi_ref a id inesistente")

    def test_target_status_other_rejected(self):
        self.tgt("TGT-01")["status"] = "VERIFICATO"
        self.has("PROPOSTA o DECISIONE_APPROVATA")

    def test_target_approved_requires_decision_ref(self):
        self.tgt("TGT-01")["status"] = "DECISIONE_APPROVATA"
        self.has("decision_ref")

    def test_target_approved_with_decision_ref_ok(self):
        t = self.tgt("TGT-01"); t["status"] = "DECISIONE_APPROVATA"; t["decision_ref"] = REF
        self.ok()

    def test_target_null_requires_resolution(self):
        self.tgt("TGT-01")["resolution"] = None
        self.has("target senza value")

    def test_target_percent_over_100_rejected(self):
        t = self.tgt("TGT-01"); t["unit"] = "%"; t["value"] = 150; t["planning_source"] = "x reale"
        self.has("oltre 100")

    # requisiti e vincoli
    def test_requirement_needs_verification(self):
        self.req("REQ-01")["verification"] = None
        self.has("verification richiesta")

    def test_requirement_needs_existing_target(self):
        self.req("REQ-01")["addresses"] = ["BOT-99"]; self.has("addresses a id inesistente")
        self.setUp(); self.req("REQ-01")["addresses"] = []; self.has("addresses richiede")

    def test_requirement_dichiarato_needs_reference(self):
        r = self.req("REQ-01"); r["status"] = "DICHIARATO"
        self.has("DICHIARATO richiede declared_ref")
        r["declared_ref"] = REF; self.ok()

    def test_requirement_approved_needs_decision_ref(self):
        r = self.req("REQ-01"); r["status"] = "DECISIONE_APPROVATA"
        self.has("decision_ref")
        r["decision_ref"] = REF; self.ok()

    def test_constraint_bad_category_rejected(self):
        self.con("CON-01")["category"] = "magia"
        self.has("category non valida")

    def test_constraint_ipotesi_requires_resolution(self):
        self.con("CON-02")["resolution"] = None
        self.has("resolution")

    def test_constraint_numeric_requires_unit_source(self):
        self.con("CON-01")["value"] = 4
        self.has("richiede unit"); self.has("richiede source")

    # opzioni: automazione vs semplificazione, nessuna scelta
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

    def test_option_requires_addresses_except_non_intervenire(self):
        self.opt("OPT-01")["addresses"] = []
        self.has("addresses richiede")
        self.setUp(); self.assertEqual(self.opt("OPT-03")["addresses"], []); self.ok()

    def test_option_unknown_refs_rejected(self):
        self.opt("OPT-01")["requirements_refs"] = ["REQ-99"]; self.has("requirements_refs a id inesistente")
        self.setUp(); self.opt("OPT-01")["constraints_refs"] = ["CON-99"]; self.has("constraints_refs a id inesistente")
        self.setUp(); self.opt("OPT-01")["kpi_refs"] = ["KPI-99"]; self.has("kpi_refs a id inesistente")
        self.setUp(); self.opt("OPT-01")["addresses"] = ["STP-99"]; self.has("addresses a id inesistente")

    def test_option_requires_assumptions(self):
        self.opt("OPT-01")["assumptions"] = []
        self.has("assumptions richiede")

    def test_option_requires_acceptance_criteria_and_verification(self):
        self.opt("OPT-01")["acceptance_criteria"] = []; self.has("acceptance_criteria")
        self.setUp(); self.opt("OPT-01")["acceptance_criteria"] = ["da definire"]; self.has("acceptance_criteria")
        self.setUp(); self.opt("OPT-01")["verification"] = "TBD"; self.has("verification")
        self.setUp(); self.opt("OPT-01")["verification"] = None; self.has("verification")

    def test_option_risk_requires_resolution(self):
        self.opt("OPT-01")["risks"][0]["resolution"] = None
        self.has("resolution")

    def test_option_assumption_verificato_without_evidence_rejected(self):
        self.opt("OPT-01")["assumptions"][0]["status"] = "VERIFICATO"
        self.has("VERIFICATO richiede")

    def test_forbidden_keys(self):
        for k in ("garanzia_esito", "conformita_attestata", "guaranteed_roi", "activated", "certificazione", "deployed",
                  "automazione_avviata", "beneficio_atteso", "expected_benefit", "risparmio_atteso", "time_saved",
                  "scelta", "selected_option", "recommended", "raccomandazione", "preferred", "fornitore_scelto",
                  "punteggio", "score", "ranking", "classifica", "winner"):
            d = copy.deepcopy(EXAMPLE); find(d, "options", "OPT-01")[k] = True
            self.assertTrue(any("chiave vietata" in e for e in vp.validate(d)), k)

    def test_forbidden_key_at_root_rejected(self):
        self.d["opzione_raccomandata"] = "OPT-02"
        self.has("chiave vietata")

    def test_merit_phrases_rejected(self):
        for phrase in ("Si raccomanda questa strada", "È l'opzione migliore", "Soluzione consigliata", "Scelta ottimale",
                       "È preferibile", "Conviene adottarla", "Soluzione vincente"):
            self.setUp(); self.opt("OPT-01")["description"] = phrase
            self.has("conclusione di merito")
        self.setUp(); self.opt("OPT-01")["risks"][0]["description"] = "Da adottare comunque"; self.has("conclusione di merito")
        self.setUp(); self.opt("OPT-01")["assumptions"][0]["description"] = "Si consiglia di procedere"; self.has("conclusione di merito")

    def test_neutral_text_allowed(self):
        self.opt("OPT-01")["description"] = "Elimina il passo di trascrizione; migliorare i controlli richiede analisi"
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

    # esito
    def test_non_complete_requires_reason(self):
        self.d["outcome_reason"] = ""
        self.has("outcome_reason")

    def test_placeholder_reason_rejected(self):
        self.d["outcome_reason"] = "n.d."
        self.has("outcome_reason")

    def _complete_doc(self):
        d = copy.deepcopy(EXAMPLE)
        d["outcome"] = "COMPLETO"; d["outcome_reason"] = None
        s2, s3 = step(d, "STP-02"), step(d, "STP-03")
        s2.update(status="VERIFICATO", evidence=[dict(EV)], declared_ref=None, resolution=None, controls=["Controllo di completezza"])
        s3.update(status="VERIFICATO", evidence=[dict(EV)], declared_ref=None, resolution=None, actors=["Responsabile acquisti"],
                  outputs=["Ordine approvato"])
        k1 = find(d, "kpis", "KPI-01")
        k1.update(status="VERIFICATO", evidence=[dict(EV, source="Rilevazione campione ordini (sintetica)", type="report")],
                  declared_ref=None, resolution=None)
        d["kpis"] = [k1]
        find(d, "bottlenecks", "BOT-01")["related_kpis"] = ["KPI-01"]
        for o in d["options"]:
            o["kpi_refs"] = ["KPI-01"]
        d["constraints"] = [find(d, "constraints", "CON-01")]
        for o in d["options"]:
            o["constraints_refs"] = [c for c in o["constraints_refs"] if c == "CON-01"]
        return d

    def test_complete_accepted_when_all_conditions_met(self):
        self.assertEqual(vp.validate(self._complete_doc()), [])

    def test_complete_remains_proposta(self):
        d = self._complete_doc()
        self.assertEqual(d["review_status"], "PROPOSTA")
        self.assertEqual(vp.validate(d), [])

    def test_complete_with_unknown_perimeter_rejected(self):
        d = self._complete_doc(); d["perimetro"] = None
        self.assertTrue(any("perimetro ignoto" in e for e in vp.validate(d)))

    def test_complete_with_missing_items_rejected(self):
        self.d["outcome"] = "COMPLETO"
        self.has("MANCANTE")

    def test_complete_with_conflict_rejected(self):
        self.d["outcome"] = "COMPLETO"
        self.has("CONFLITTO_FONTI")

    def test_complete_with_da_confermare_rejected(self):
        d = self._complete_doc(); step(d, "STP-03")["status"] = "DA_CONFERMARE"; step(d, "STP-03")["declared_ref"] = REF
        step(d, "STP-03")["resolution"] = "x reale"
        self.assertTrue(any("DA_CONFERMARE" in e for e in vp.validate(d)))

    def test_complete_with_unexamined_evidence_rejected(self):
        d = self._complete_doc(); find(d, "kpis", "KPI-01")["status"] = "DICHIARATO"
        find(d, "kpis", "KPI-01")["declared_ref"] = REF; find(d, "kpis", "KPI-01")["resolution"] = "x reale"
        find(d, "kpis", "KPI-01")["evidence"][0]["examined"] = False
        self.assertTrue(any("non esaminate" in e for e in vp.validate(d)))

    def test_complete_with_ipotesi_step_rejected(self):
        d = self._complete_doc(); s = step(d, "STP-03"); s.update(status="IPOTESI", evidence=[], resolution="x reale")
        self.assertTrue(any("processi, passi e KPI (fatti)" in e and "STP-03" in e for e in vp.validate(d)))

    def test_complete_with_one_full_step_per_process_ok(self):
        # tema 5: basta un passo per processo con attori, input e output (passo 10 di SKILL.md)
        d = self._complete_doc(); step(d, "STP-03")["actors"] = None; step(d, "STP-02")["outputs"] = None
        self.assertEqual(vp.validate(d), [])

    def test_complete_with_no_full_step_rejected(self):
        d = self._complete_doc()
        for sid in ("STP-01", "STP-02", "STP-03"):
            step(d, sid)["actors"] = None
        self.assertTrue(any("attori, input e output" in e for e in vp.validate(d)))

    def test_complete_with_normative_hypothesis_constraint_ok(self):
        # il vincolo normativo IPOTESI con rinvio allo specialista non impedisce COMPLETO
        d = self._complete_doc(); d["constraints"].append(copy.deepcopy(find(EXAMPLE, "constraints", "CON-02")))
        self.assertEqual(vp.validate(d), [])

    def test_complete_with_other_hypothesis_constraint_rejected(self):
        d = self._complete_doc(); c = copy.deepcopy(find(EXAMPLE, "constraints", "CON-02"))
        c["category"] = "tecnico"; d["constraints"].append(c)
        self.assertTrue(any("i vincoli" in e and "CON-02" in e for e in vp.validate(d)))
        c["category"] = "normativo"; c["resolution"] = "Da approfondire"
        self.assertTrue(any("i vincoli" in e and "CON-02" in e for e in vp.validate(d)))

    def test_complete_without_steps_rejected(self):
        d = self._complete_doc(); d["processes"][0]["steps"] = []
        d["bottlenecks"] = []; d["kpis"] = []; d["targets"] = []; d["requirements"] = []; d["options"] = []
        errs = vp.validate(d)
        self.assertTrue(any("almeno un passo" in e for e in errs))

    def test_complete_without_kpi_value_rejected(self):
        d = self._complete_doc(); k = find(d, "kpis", "KPI-01")
        k.update(value=None, unit=None, period=None, source=None, status="NON_APPLICABILE", reason="Non misurato", evidence=[], declared_ref=None)
        self.assertTrue(any("almeno un KPI di baseline con value" in e for e in vp.validate(d)))

    def test_complete_without_requirements_rejected(self):
        d = self._complete_doc(); d["requirements"] = []
        for o in d["options"]:
            o["requirements_refs"] = []
        self.assertTrue(any("requisito TO-BE" in e for e in vp.validate(d)))

    def test_complete_with_single_option_rejected(self):
        d = self._complete_doc(); d["options"] = d["options"][:1]
        self.assertTrue(any("almeno due opzioni" in e for e in vp.validate(d)))

    def test_partial_with_null_perimeter_ok(self):
        self.d["perimetro"] = None
        self.ok()

    def test_bloccato_da_fonti_requires_source_problem(self):
        self.d["outcome"] = "BLOCCATO_DA_FONTI"
        k = self.kpi("KPI-03"); k["status"] = "MANCANTE"; k["evidence"] = []; k["resolution"] = "x reale"
        self.has("BLOCCATO_DA_FONTI richiede")

    def _only_conflict(self):
        # processo noto per nome e un solo KPI in conflitto fra fonti: nessun risultato
        p = self.d["processes"][0]; p["steps"] = []; p["status"] = "DICHIARATO"; p["evidence"] = []
        p["declared_ref"] = {"reference": "Messaggio dell'utente (sintetico)", "date": "2026-12-01"}
        p["resolution"] = "Descrizione dei passi"
        self.d["kpis"] = [self.kpi("KPI-03")]
        for k in ("bottlenecks", "targets", "requirements", "options"):
            self.d[k] = []
        self.d["constraints"] = []

    def test_bloccato_da_fonti_ok_with_conflict(self):
        self._only_conflict(); self.d["outcome"] = "BLOCCATO_DA_FONTI"
        self.ok()

    def test_bloccato_with_results_rejected(self):
        for oc in ("BLOCCATO_DA_FONTI", "BLOCCATO_DA_DATI"):
            self.d["outcome"] = oc
            self.has("incompatibile con risultati registrati")

    def test_partial_without_results_rejected(self):
        self._only_conflict()
        self.has("richiede almeno un risultato")

    def test_bloccato_da_fonti_with_null_perimeter_rejected(self):
        self._only_conflict(); self.d["outcome"] = "BLOCCATO_DA_FONTI"; self.d["perimetro"] = None
        self.has("BLOCCATO_DA_FONTI con perimetro null")

    def test_bloccato_da_dati_with_null_perimeter_ok(self):
        self._only_conflict(); self.d["outcome"] = "BLOCCATO_DA_DATI"; self.d["perimetro"] = None
        self.ok()

    def test_complete_with_declared_step_rejected(self):
        d = self._complete_doc(); s2 = step(d, "STP-02")
        s2.update(status="DICHIARATO", evidence=[], declared_ref={"reference": "Messaggio (sintetico)", "date": "2026-11-27"},
                  resolution="Procedura")
        self.assertTrue(any("processi, passi e KPI (fatti)" in e for e in vp.validate(d)))

    def test_complete_with_declared_constraint_ok(self):
        d = self._complete_doc()
        self.assertTrue(any(c["status"] == "DICHIARATO" for c in d["constraints"]))
        self.assertEqual(vp.validate(d), [])

    def test_bloccato_da_dati_rejected_when_data_complete(self):
        d = self._complete_doc(); d["outcome"] = "BLOCCATO_DA_DATI"; d["outcome_reason"] = "motivo"
        self.assertTrue(any("incompatibile con risultati registrati" in e for e in vp.validate(d)))

    def test_no_data_scenario_single_missing_process(self):
        d = {"committente": None, "perimetro": None, "data_riferimento": None, "review_status": "PROPOSTA",
             "decision_ref": None, "outcome": "BLOCCATO_DA_DATI",
             "outcome_reason": "Nessun dato fornito e perimetro ignoto", "pending_decisions": ["Fornire perimetro e descrizione del processo"],
             "processes": [{"id": "PRC-01", "title": "Processo da analizzare", "status": "MANCANTE", "evidence": [], "declared_ref": None,
                            "resolution": "Descrizione del processo con passi, attori e tempi", "steps": []}],
             "bottlenecks": [], "kpis": [], "targets": [], "requirements": [], "constraints": [], "options": []}
        self.assertEqual(vp.validate(d), [])


    # numerosità del campione (tema 4)
    def test_sample_size_ok(self):
        self.kpi("KPI-01")["sample_size"] = 60
        self.ok()

    def test_sample_size_rejected(self):
        for bad in (0, -1, 2.5, "60", True):
            self.setUp(); self.kpi("KPI-01")["sample_size"] = bad
            self.has("sample_size deve essere un intero")

    def test_sample_in_source_text_rejected(self):
        self.kpi("KPI-01")["source"] = "Rilevazione su 60 ordini di novembre"
        self.has("contiene una cifra")


if __name__ == "__main__":
    unittest.main()
