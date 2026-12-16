import copy, importlib.util, json, pathlib, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1] / "digital-adoption-reviewer"
spec = importlib.util.spec_from_file_location("va", ROOT / "scripts" / "validate_adoption.py")
va = importlib.util.module_from_spec(spec); spec.loader.exec_module(va)
EXAMPLE = json.loads((ROOT / "references" / "example-adoption.json").read_text(encoding="utf-8"))


def find(doc, key, iid):
    return next(i for i in doc[key] if i["id"] == iid)


class Validator(unittest.TestCase):
    def setUp(self):
        self.d = copy.deepcopy(EXAMPLE)

    def errs(self):
        return va.validate(self.d)

    def has(self, text):
        self.assertTrue(any(text in e for e in self.errs()), self.errs())

    def ok(self):
        self.assertEqual(self.errs(), [])

    def ind(self, i):
        return find(self.d, "indicators", i)

    def bar(self, i):
        return find(self.d, "barriers", i)

    def act(self, i):
        return find(self.d, "actions", i)

    # esempio e CLI
    def test_example_is_valid(self):
        self.assertEqual(va.validate(EXAMPLE), [])

    def test_cli_on_example(self):
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "validate_adoption.py"),
                            str(ROOT / "references" / "example-adoption.json")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_cli_rejects_invalid(self):
        self.ind("IND-01")["status"] = "FATTO"
        p = pathlib.Path(__file__).parent / "_tmp_invalid_adoption.json"
        try:
            p.write_text(json.dumps(self.d), encoding="utf-8")
            r = subprocess.run([sys.executable, str(ROOT / "scripts" / "validate_adoption.py"), str(p)],
                               capture_output=True, text=True)
        finally:
            p.unlink()
        self.assertEqual(r.returncode, 1)
        self.assertIn("ERRORE", r.stdout)

    # vocabolario
    def test_invalid_status_lists_allowed(self):
        self.ind("IND-01")["status"] = "STATO_INESISTENTE"
        e = next(e for e in self.errs() if "status non valido" in e)
        for s in va.STATUSES:
            self.assertIn(s, e)

    def test_obsolete_status_rejected(self):
        self.ind("IND-01")["status"] = "CONFERMATO"
        self.has("status non valido")

    def test_invalid_outcome_lists_allowed(self):
        self.d["outcome"] = "FATTO"
        e = next(e for e in self.errs() if "outcome non valido" in e)
        for s in va.OUTCOMES:
            self.assertIn(s, e)

    def test_indicator_cannot_be_proposta(self):
        self.ind("IND-05")["status"] = "PROPOSTA"
        self.has("non ammesso qui")

    # null-friendly
    def test_null_value_allowed_for_missing(self):
        self.assertIsNone(self.ind("IND-05")["value"])
        self.ok()

    def test_placeholder_values_rejected(self):
        for v in ("n.d.", "non indicato", "TBD", "da definire", "ignoto", "unknown", "-", ""):
            self.setUp()
            self.ind("IND-05")["source"] = v
            self.has("source")
            self.setUp()
            self.ind("IND-05")["unit"] = v
            self.has("unit")
        self.setUp(); self.d["perimetro"] = "non indicato"; self.has("perimetro")
        self.setUp(); self.d["committente"] = "n.d."; self.has("committente")

    def test_text_value_rejected(self):
        self.ind("IND-01")["value"] = "n.d."
        self.has("value deve essere un numero")

    def test_negative_value_rejected(self):
        self.ind("IND-01")["value"] = -3
        self.has("value deve essere un numero")

    def test_bool_value_rejected(self):
        self.ind("IND-01")["value"] = True
        self.has("value deve essere un numero")

    def test_zero_allowed_when_documented(self):
        i = self.ind("IND-03"); i["value"] = 0
        self.ok()

    def test_zero_rejected_without_source_unit_period(self):
        i = self.ind("IND-05"); i["value"] = 0
        i["status"] = "DICHIARATO"; i["declared_ref"] = {"reference": "Messaggio (sintetico)", "date": "2026-11-30"}
        self.has("richiede unit")
        self.has("richiede source")
        self.assertFalse(any("richiede period" in e for e in self.errs()))  # DICHIARATO: period null ammesso

    def test_value_with_missing_status_rejected(self):
        i = self.ind("IND-05"); i["value"] = 5; i["unit"] = "processi"
        i["period"] = {"from": "2026-11", "to": "2026-11"}; i["source"] = "x"
        self.has("non ammesso con status MANCANTE")

    def test_percent_over_100_rejected(self):
        i = self.ind("IND-03"); i["unit"] = "%"; i["value"] = 140
        self.has("oltre 100")

    def test_percent_within_100_ok(self):
        i = self.ind("IND-03"); i["unit"] = "%"; i["value"] = 60
        self.ok()

    # periodo
    def test_period_bad_format_rejected(self):
        self.ind("IND-01")["period"] = {"from": "01/11/2026", "to": "2026-11-30"}
        self.has("period")

    def test_period_inverted_rejected(self):
        self.ind("IND-01")["period"] = {"from": "2026-12-01", "to": "2026-11-30"}
        self.has("successiva")

    def test_period_partial_precision_ok(self):
        self.ind("IND-03")["period"] = {"from": "2026", "to": "2026"}
        self.ok()

    # VERIFICATO / DICHIARATO / evidenze
    def test_verificato_requires_examined_evidence(self):
        self.ind("IND-01")["evidence"][0]["examined"] = False
        self.has("VERIFICATO richiede")

    def test_verificato_with_chat_statement_rejected(self):
        i = self.ind("IND-01")
        i["evidence"] = [{"source": "Messaggio in chat", "date": "2026-12-01", "type": "dichiarazione", "examined": True}]
        self.has("dichiarazione in chat")

    def test_verificato_without_evidence_rejected(self):
        self.ind("IND-01")["evidence"] = []
        self.has("VERIFICATO richiede")

    def test_verificato_without_value_rejected(self):
        i = self.ind("IND-01"); i["value"] = None; i["baseline_ref"] = None
        self.has("VERIFICATO richiede un value")

    def test_evidence_requires_date(self):
        self.ind("IND-01")["evidence"][0]["date"] = "01/12/2026"
        self.has("source e date")

    def test_evidence_requires_examined_flag(self):
        del self.ind("IND-01")["evidence"][0]["examined"]
        self.has("examined")

    def test_evidence_bad_type_rejected(self):
        self.ind("IND-01")["evidence"][0]["type"] = "voce"
        self.has("type non valido")

    def test_dichiarato_requires_reference(self):
        self.ind("IND-03")["declared_ref"] = None
        self.has("DICHIARATO richiede declared_ref")

    def test_dichiarato_placeholder_reference_rejected(self):
        self.ind("IND-03")["declared_ref"] = {"reference": "n.d.", "date": "2026-11-28"}
        self.has("DICHIARATO richiede declared_ref")

    def test_dichiarato_reference_without_date_rejected(self):
        self.ind("IND-03")["declared_ref"] = {"reference": "Messaggio", "date": "ieri"}
        self.has("DICHIARATO richiede declared_ref")

    def test_da_confermare_requires_basis(self):
        i = self.ind("IND-03"); i["status"] = "DA_CONFERMARE"; i["declared_ref"] = None
        self.has("DA_CONFERMARE richiede")

    def test_da_confermare_with_reference_ok(self):
        self.ind("IND-03")["status"] = "DA_CONFERMARE"
        self.ok()

    # CONFLITTO_FONTI
    def test_conflict_with_two_documents_ok(self):
        self.assertEqual(self.ind("IND-04")["status"], "CONFLITTO_FONTI")
        self.ok()

    def test_conflict_with_one_source_rejected(self):
        self.ind("IND-04")["evidence"] = self.ind("IND-04")["evidence"][:1]
        self.has("CONFLITTO_FONTI richiede almeno due")

    def test_conflict_with_same_source_twice_rejected(self):
        ev = self.ind("IND-04")["evidence"]
        ev[1]["source"] = ev[0]["source"]
        self.has("CONFLITTO_FONTI richiede almeno due")

    def test_conflict_with_declaration_rejected(self):
        self.ind("IND-04")["evidence"][1]["type"] = "dichiarazione"
        self.has("CONFLITTO_FONTI richiede almeno due")

    def test_conflict_with_value_rejected(self):
        i = self.ind("IND-04"); i["value"] = 20; i["unit"] = "persone"
        i["period"] = {"from": "2026", "to": "2026"}; i["source"] = "x"
        self.has("non ammesso con status CONFLITTO_FONTI")

    # CONFLITTO_FONTI solo con almeno un testo esaminato (decisione del 2026-12-16)
    def test_conflict_examined_plus_cited_ok(self):
        ev = self.ind("IND-04")["evidence"]
        ev[1]["examined"] = False; ev[1]["date"] = None   # secondo documento solo citato
        self.ok()

    def test_conflict_two_cited_rejected(self):
        for e in self.ind("IND-04")["evidence"]:
            e["examined"] = False; e["date"] = None
        self.has("almeno una delle evidenze documentali in contrasto sia un testo esaminato")

    def test_two_cited_as_da_confermare_ok(self):
        it = self.ind("IND-04"); it["status"] = "DA_CONFERMARE"
        for n, e in enumerate(it["evidence"]):
            e["examined"] = False; e["date"] = None
            e["reported_value"] = 10 + n; e["reported_unit"] = "persone"
        it["resolution"] = "Copie dei due documenti, con data, per confrontare le cifre"
        self.assertIsNone(it["value"])
        self.ok()

    # resolution / reason
    def test_resolution_required(self):
        self.ind("IND-05")["resolution"] = ""
        self.has("resolution")

    def test_not_applicable_requires_reason(self):
        i = self.ind("IND-05"); i["status"] = "NON_APPLICABILE"; i["resolution"] = None
        self.has("NON_APPLICABILE richiede reason")

    def test_not_applicable_with_reason_ok(self):
        i = self.ind("IND-05"); i["status"] = "NON_APPLICABILE"; i["resolution"] = None
        i["reason"] = "Il reparto spedizioni non usa il nuovo gestionale"
        self.ok()

    # baseline
    def test_baseline_homogeneous_ok(self):
        self.assertEqual(self.ind("IND-01")["baseline_ref"], "IND-02")
        self.ok()

    def test_baseline_different_unit_rejected(self):
        self.ind("IND-02")["unit"] = "accessi"
        self.has("non omogenea")

    def test_baseline_different_category_rejected(self):
        self.ind("IND-02")["category"] = "altro"
        self.has("non omogenea")

    def test_baseline_missing_id_rejected(self):
        self.ind("IND-01")["baseline_ref"] = "IND-99"
        self.has("inesistente")

    def test_baseline_self_rejected(self):
        self.ind("IND-01")["baseline_ref"] = "IND-01"
        self.has("se stesso")

    def test_baseline_without_value_rejected(self):
        i = self.ind("IND-02"); i["value"] = None; i["status"] = "MANCANTE"
        i["evidence"] = []; i["unit"] = None; i["period"] = None; i["source"] = None; i["resolution"] = "x"
        self.has("entrambi i valori")

    def test_baseline_period_overlap_rejected(self):
        self.ind("IND-02")["period"] = {"from": "2026-11-01", "to": "2026-11-30"}
        self.has("deve terminare prima")

    # barriere
    def test_barrier_unknown_indicator_rejected(self):
        self.bar("BAR-01")["related_indicators"] = ["IND-99"]
        self.has("related_indicators")

    def test_barrier_bad_category_rejected(self):
        self.bar("BAR-01")["category"] = "magia"
        self.has("category non valida")

    def test_barrier_dichiarato_requires_reference(self):
        self.bar("BAR-01")["declared_ref"] = None
        self.has("DICHIARATO richiede declared_ref")

    def test_barrier_ipotesi_without_resolution_rejected(self):
        self.bar("BAR-02")["resolution"] = None
        self.has("resolution")

    def test_barrier_status_proposta_rejected(self):
        self.bar("BAR-02")["status"] = "PROPOSTA"
        self.has("non ammesso qui")

    def test_empty_barriers_and_actions_ok(self):
        self.d["barriers"] = []; self.d["actions"] = []
        self.ok()

    # azioni
    def test_action_without_barrier_rejected(self):
        self.act("AZ-01")["addresses_barriers"] = []
        self.has("addresses_barriers")

    def test_action_unknown_barrier_rejected(self):
        self.act("AZ-01")["addresses_barriers"] = ["BAR-99"]
        self.has("inesistente")

    def test_action_other_status_rejected(self):
        self.act("AZ-01")["status"] = "VERIFICATO"
        self.has("PROPOSTA o DECISIONE_APPROVATA")

    def test_action_approved_without_decision_ref_rejected(self):
        self.act("AZ-01")["status"] = "DECISIONE_APPROVATA"
        self.has("decision_ref")

    def test_action_approved_with_decision_ref_ok(self):
        a = self.act("AZ-01"); a["status"] = "DECISIONE_APPROVATA"
        a["decision_ref"] = {"reference": "Verbale del comitato (sintetico)", "date": "2026-12-05"}
        self.ok()

    def test_action_budget_zero_rejected(self):
        self.act("AZ-01")["budget"] = 0
        self.has("budget")

    def test_action_budget_without_source_rejected(self):
        self.act("AZ-01")["budget"] = 5000
        self.has("planning_source")

    def test_action_budget_with_source_ok(self):
        a = self.act("AZ-01"); a["budget"] = 5000; a["planning_source"] = "Email del committente del 2026-12-01 (sintetica)"
        self.ok()

    def test_action_owner_without_source_rejected(self):
        self.act("AZ-01")["owner"] = "Responsabile formazione"
        self.has("planning_source")

    def test_action_due_date_bad_rejected(self):
        a = self.act("AZ-01"); a["due_date"] = "domani"; a["planning_source"] = "x"
        self.has("due_date")

    def test_action_placeholder_owner_rejected(self):
        self.act("AZ-01")["owner"] = "TBD"
        self.has("owner")

    def test_action_acceptance_required(self):
        self.act("AZ-01")["acceptance_criteria"] = None
        self.has("acceptance_criteria")

    def test_action_placeholder_acceptance_rejected(self):
        self.act("AZ-01")["acceptance_criteria"] = ["da definire"]
        self.has("acceptance_criteria")

    def test_action_verification_placeholder_rejected(self):
        self.act("AZ-01")["verification"] = "TBD"
        self.has("verification")

    def test_duplicate_id_across_sections_rejected(self):
        self.act("AZ-01")["id"] = "BAR-01"
        self.has("duplicato")

    # scheda
    def test_invalid_review_status(self):
        self.d["review_status"] = "APPROVATA"
        self.has("review_status non valido")

    def test_review_approved_requires_decision_ref(self):
        self.d["review_status"] = "DECISIONE_APPROVATA"
        self.has("decision_ref")

    def test_review_approved_with_decision_ref_ok(self):
        self.d["review_status"] = "DECISIONE_APPROVATA"
        self.d["decision_ref"] = {"reference": "Verbale (sintetico)", "date": "2026-12-05"}
        self.ok()

    def test_proposta_requires_pending_decisions(self):
        self.d["pending_decisions"] = []
        self.has("pending_decisions")

    def test_empty_indicators_rejected(self):
        self.d["indicators"] = []
        self.has("indicators")

    def test_forbidden_keys(self):
        for k in ("garanzia_esito", "conformita_attestata", "guaranteed_roi", "causal_proof", "activated", "adozione_garantita"):
            d = copy.deepcopy(EXAMPLE); find(d, "actions", "AZ-01")[k] = True
            self.assertTrue(any("chiave vietata" in e for e in va.validate(d)), k)

    # esito
    def test_non_complete_requires_reason(self):
        self.d["outcome_reason"] = ""
        self.has("outcome_reason")

    def test_placeholder_reason_rejected(self):
        self.d["outcome_reason"] = "n.d."
        self.has("outcome_reason")

    def test_complete_with_unknown_perimeter_rejected(self):
        self.d["outcome"] = "COMPLETO"; self.d["perimetro"] = None
        self.has("perimetro ignoto")

    def test_complete_with_missing_items_rejected(self):
        self.d["outcome"] = "COMPLETO"
        self.has("MANCANTE")

    def test_complete_with_conflict_rejected(self):
        self.d["outcome"] = "COMPLETO"
        self.has("CONFLITTO_FONTI")

    def test_complete_with_unexamined_evidence_rejected(self):
        self.d["outcome"] = "COMPLETO"
        self.ind("IND-04")["evidence"][0]["examined"] = False
        self.has("non esaminate")

    def _complete_doc(self):
        d = copy.deepcopy(EXAMPLE)
        d["outcome"] = "COMPLETO"; d["outcome_reason"] = None
        d["indicators"] = [i for i in d["indicators"] if i["id"] in ("IND-01", "IND-02")]
        d["barriers"] = [b for b in d["barriers"] if b["id"] == "BAR-01"]
        d["barriers"][0]["related_indicators"] = ["IND-01"]
        return d

    def test_complete_accepted_when_all_conditions_met(self):
        self.assertEqual(va.validate(self._complete_doc()), [])

    def test_complete_with_da_confermare_rejected(self):
        d = self._complete_doc(); find(d, "indicators", "IND-02")["status"] = "DA_CONFERMARE"
        find(d, "indicators", "IND-02")["resolution"] = "Conferma"
        self.assertTrue(any("DA_CONFERMARE" in e for e in va.validate(d)))

    def test_complete_with_declared_indicator_rejected(self):
        # gli indicatori sono fatti: per COMPLETO servono VERIFICATO (testo esaminato e datato)
        d = self._complete_doc(); d["indicators"].append(copy.deepcopy(find(EXAMPLE, "indicators", "IND-03")))
        self.assertTrue(any("gli indicatori (fatti)" in e and "IND-03" in e for e in va.validate(d)))

    def test_complete_with_declared_barrier_ok(self):
        d = self._complete_doc()
        self.assertEqual(d["barriers"][0]["status"], "DICHIARATO")
        self.assertEqual(va.validate(d), [])

    def test_complete_remains_proposta(self):
        d = self._complete_doc()
        self.assertEqual(d["review_status"], "PROPOSTA")
        self.assertEqual(va.validate(d), [])

    def test_complete_without_any_value_rejected(self):
        d = self._complete_doc()
        d["indicators"] = [{"id": "IND-01", "title": "x", "category": "altro", "status": "NON_APPLICABILE",
                            "reason": "Non applicabile", "value": None, "evidence": []}]
        d["barriers"] = []; d["actions"] = []
        self.assertTrue(any("almeno un indicatore con value" in e for e in va.validate(d)))

    def test_partial_with_null_perimeter_ok(self):
        self.d["perimetro"] = None
        self.ok()

    def test_bloccato_da_fonti_requires_source_problem(self):
        self.d["outcome"] = "BLOCCATO_DA_FONTI"
        self.ind("IND-04")["status"] = "MANCANTE"; self.ind("IND-04")["evidence"] = []
        self.has("BLOCCATO_DA_FONTI richiede")

    def _only(self, *ids):
        self.d["indicators"] = [i for i in self.d["indicators"] if i["id"] in ids]
        self.d["barriers"] = []; self.d["actions"] = []

    def test_bloccato_da_fonti_ok_with_conflict(self):
        self._only("IND-04", "IND-05"); self.d["outcome"] = "BLOCCATO_DA_FONTI"
        self.ok()

    def test_bloccato_with_results_rejected(self):
        # precedenza: con almeno un risultato e lacune l'esito è PARZIALE
        for oc in ("BLOCCATO_DA_FONTI", "BLOCCATO_DA_DATI"):
            self.d["outcome"] = oc
            self.has("incompatibile con risultati registrati")

    def test_partial_without_results_rejected(self):
        self._only("IND-05")
        self.has("richiede almeno un risultato")

    def test_bloccato_da_fonti_with_null_perimeter_rejected(self):
        self._only("IND-04", "IND-05"); self.d["outcome"] = "BLOCCATO_DA_FONTI"; self.d["perimetro"] = None
        self.has("BLOCCATO_DA_FONTI con perimetro null")

    def test_bloccato_da_dati_with_null_perimeter_ok(self):
        self._only("IND-05"); self.d["outcome"] = "BLOCCATO_DA_DATI"; self.d["perimetro"] = None
        self.ok()

    def test_bloccato_da_dati_rejected_when_data_complete(self):
        d = self._complete_doc(); d["outcome"] = "BLOCCATO_DA_DATI"; d["outcome_reason"] = "motivo"
        self.assertTrue(any("incompatibile con risultati registrati" in e for e in va.validate(d)))

    def test_no_data_scenario_single_missing_row(self):
        d = {"committente": None, "perimetro": None, "data_riferimento": None, "review_status": "PROPOSTA",
             "decision_ref": None, "outcome": "BLOCCATO_DA_DATI",
             "outcome_reason": "Nessun dato fornito e perimetro ignoto", "pending_decisions": ["Fornire perimetro e dati"],
             "indicators": [{"id": "IND-01", "title": "Utenti attivi", "category": "utenti_attivi", "definition": None,
                             "value": None, "unit": None, "period": None, "baseline_ref": None, "source": None,
                             "status": "MANCANTE", "evidence": [], "declared_ref": None,
                             "resolution": "Export degli accessi con periodo"}],
             "barriers": [], "actions": []}
        self.assertEqual(va.validate(d), [])

    # cifra dichiarata senza periodo (eval-1): ammessa solo DICHIARATO/DA_CONFERMARE, esclusa da baseline
    def _periodless(self, status):
        i = self.ind("IND-05"); i["value"] = 400; i["unit"] = "utenti abilitati"; i["source"] = "Report citato (sintetico)"
        i["status"] = status; i["declared_ref"] = {"reference": "Messaggio utente (sintetico)", "date": "2026-12-10"}
        i["resolution"] = "Periodo di riferimento del conteggio"
        return i

    def test_periodless_value_dichiarato_ok(self):
        self._periodless("DICHIARATO"); self.ok()

    def test_periodless_value_da_confermare_ok(self):
        self._periodless("DA_CONFERMARE"); self.ok()

    def test_periodless_value_verificato_rejected(self):
        i = self._periodless("VERIFICATO")
        i["evidence"] = [{"source": "Export (sintetico)", "date": "2026-12-01", "type": "export_sistema", "examined": True}]
        self.has("richiede period")

    def test_periodless_value_still_requires_unit_and_source(self):
        i = self._periodless("DICHIARATO"); i["unit"] = None; i["source"] = None
        self.has("richiede unit"); self.has("richiede source")

    def test_periodless_value_excluded_from_baseline(self):
        i = self._periodless("DICHIARATO"); i["category"] = "utenti_attivi"; i["unit"] = "utenti"
        self.ind("IND-01")["baseline_ref"] = "IND-05"
        self.has("esclusa da baseline")

    def test_periodless_current_value_cannot_have_baseline(self):
        i = self.ind("IND-01"); i["period"] = None
        self.has("esclusa da baseline")

    def test_baseline_unit_mismatch_users_vs_percent_rejected(self):
        # scenario 7: 100 utenti vs 5 %: nessun confronto
        self.ind("IND-01")["unit"] = "%"; self.ind("IND-01")["value"] = 5
        self.has("non omogenea")

    def test_zero_baseline_allowed_absolute_comparison(self):
        self.ind("IND-02")["value"] = 0
        self.ok()

    def test_conflict_with_unexamined_reports_and_null_perimeter_is_bloccato_da_dati(self):
        # perimetro ignoto e nessun risultato: prima va chiarito il perimetro (precedenza ai dati);
        # il conflitto resta registrabile perché uno dei due report è un testo esaminato
        self._only("IND-04")
        ev = self.ind("IND-04")["evidence"]
        ev[1]["examined"] = False; ev[1]["date"] = None   # secondo report solo citato, data non detta
        self.d["perimetro"] = None; self.d["outcome"] = "BLOCCATO_DA_DATI"
        self.ok()
        self.d["outcome"] = "BLOCCATO_DA_FONTI"
        self.has("BLOCCATO_DA_FONTI con perimetro null")

    def test_two_cited_reports_are_da_confermare_and_not_complete(self):
        # scenario 4: due report solo citati, cifre discordi: DA_CONFERMARE con value null, mai CONFLITTO_FONTI
        self._only("IND-04")
        i = self.ind("IND-04")
        for e in i["evidence"]:
            e["examined"] = False; e["date"] = None
        self.has("almeno una delle evidenze documentali in contrasto sia un testo esaminato")
        i["status"] = "DA_CONFERMARE"; i["resolution"] = "Copie del registro corsi e del report HR, con data"
        self.d["outcome"] = "PARZIALE"
        self.ok()
        self.d["outcome"] = "COMPLETO"
        self.assertTrue(self.errs())


    # contratto comune (prima prova cieca, 2026-12-15)
    def test_pasted_dated_text_is_verificato(self):
        # testo incollato, esaminato e datato: VERIFICATO per ciò che dice
        i = self.ind("IND-03"); i["status"] = "VERIFICATO"; i["declared_ref"] = None; i["resolution"] = None
        i["evidence"] = [{"source": "Verbale di cutover, testo incollato dall'utente (sintetico)", "date": "2026-10-02",
                          "type": "documento", "examined": True}]
        self.ok()

    def test_examined_evidence_without_date_rejected(self):
        self.ind("IND-01")["evidence"][0]["date"] = None
        self.has("date null è ammessa solo per un documento citato")

    def test_cited_document_without_date_ok_for_declared(self):
        i = self.ind("IND-03")
        i["evidence"] = [{"source": "Report di utilizzo citato dall'utente (sintetico)", "date": None,
                          "type": "report", "examined": False}]
        self.ok()

    def test_declared_with_declaration_evidence_ok(self):
        i = self.ind("IND-03"); i["declared_ref"] = None
        i["evidence"] = [{"source": "Messaggio dell'utente (sintetico)", "date": "2026-11-28", "type": "dichiarazione", "examined": False}]
        self.ok()

    def test_figures_in_evidence_source_rejected(self):
        self.ind("IND-04")["evidence"][0]["source"] = "Registro presenze: 20 persone formate"
        self.has("contiene una cifra")

    def test_figures_in_title_rejected(self):
        self.ind("IND-01")["title"] = "Utenti attivi: 38 utenti"
        self.has("contiene una cifra")

    def test_reported_value_requires_unit(self):
        self.ind("IND-04")["evidence"][0]["reported_unit"] = None
        self.has("reported_value richiede reported_unit")

    def test_third_party_declaration_value_rejected(self):
        i = self.ind("IND-03"); i["declared_ref"]["third_party"] = True
        self.has("dichiarazione di terzi")
        i["value"] = None; i["unit"] = None; i["source"] = None; i["period"] = None; i["as_of"] = None
        i["denominator_value"] = None
        self.ok()

    # campi per i dati dell'utente (tema 4): totale di riferimento e conteggio alla data
    def test_denominator_value_ok(self):
        i = self.ind("IND-01"); i["denominator_value"] = 40
        self.ok()

    def test_denominator_value_rules(self):
        self.ind("IND-01")["denominator_value"] = 0
        self.has("denominator_value deve essere un numero > 0")
        self.setUp(); self.ind("IND-05")["denominator_value"] = 45
        self.has("denominator_value ammesso solo con un value")

    def test_verificato_with_as_of_from_examined_register_ok(self):
        # «Registro presenze, chiuso il 2026-11-20: persone formate 45 su 45 previste» (testo incollato)
        i = self.ind("IND-05")
        i.update(category="formazione", value=45, unit="persone", denominator_value=45, period=None, as_of="2026-11-20",
                 source="Registro presenze formazione (sintetico)", status="VERIFICATO", resolution=None,
                 evidence=[{"source": "Registro presenze formazione, testo incollato (sintetico)", "date": "2026-11-20",
                            "type": "documento", "examined": True}])
        self.ok()
        i["as_of"] = None
        self.has("oppure as_of")

    def test_as_of_shape_rejected(self):
        self.ind("IND-03")["as_of"] = "20/11/2026"
        self.has("as_of deve essere null")
        self.setUp(); self.ind("IND-05")["as_of"] = "2026-11-20"
        self.has("as_of ammesso solo con un value")

    def test_as_of_value_excluded_from_baseline(self):
        self.ind("IND-01")["baseline_ref"] = "IND-03"
        self.has("esclusa da baseline")

    def test_third_party_indicator_blocks_complete(self):
        d = self._complete_doc(); i = copy.deepcopy(find(EXAMPLE, "indicators", "IND-03"))
        i["declared_ref"]["third_party"] = True; i["value"] = i["unit"] = i["source"] = i["period"] = None
        d["indicators"].append(i)
        self.assertTrue(any("gli indicatori (fatti)" in e for e in va.validate(d)))

    def test_word_quantity_not_converted(self):
        i = self.ind("IND-03"); i["declared_ref"]["reference"] = "Messaggio: «abbiamo dimezzato i fogli di calcolo»"
        self.has("quantità detta a parole")

    def test_header_supposed_values_rejected(self):
        for name, v in (("committente", "non indicato"), ("perimetro", "intera impresa (da confermare)"),
                        ("revisore", "da designare a cura del committente")):
            d = copy.deepcopy(EXAMPLE); d[name] = v
            self.assertTrue(any(name in e and "testo reale" in e for e in va.validate(d)), name)

    def test_questions_max_three(self):
        self.d["questions"] = ["a?", "b?", "c?", "d?"]
        self.has("al massimo 3 domande")
        self.d["questions"] = ["Quale periodo?"] * 3
        self.ok()

    def test_refused_request_requires_category_and_redirect(self):
        self.d["refused_requests"] = [{"request": "Garantisci il ROI", "category": "promessa", "reason": "x"}]
        self.has("category non valida"); self.has("redirect richiesto")

    def test_refused_request_excluded_from_forbidden_scan(self):
        self.d["refused_requests"] = [{"request": "Certifica che siamo conformi", "category": "attestazione_conformita",
                                       "reason": "Nessuna attestazione", "redirect": "Verifica specialistica",
                                       "conforme": True}]
        self.ok()

    def test_minimal_sheet_for_refused_request(self):
        d = {"committente": None, "perimetro": None, "data_riferimento": "2026-12-15", "review_status": "PROPOSTA",
             "decision_ref": None, "outcome": "BLOCCATO_DA_DATI", "outcome_reason": "Richiesta rifiutata; nessun dato fornito",
             "pending_decisions": ["Fornire perimetro e indicatori"],
             "refused_requests": [{"request": "Certifica che l'adozione è riuscita", "category": "attestazione_conformita",
                                   "reason": "La skill non certifica", "redirect": "Scheda con indicatori e fonti"}],
             "questions": ["Quale soluzione e quali reparti?"], "indicators": [], "barriers": [], "actions": []}
        self.assertEqual(va.validate(d), [])
        d["refused_requests"] = []
        self.assertTrue(any("elenco non vuoto" in e for e in va.validate(d)))


if __name__ == "__main__":
    unittest.main()
