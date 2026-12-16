"""Regole del contratto comune (references/digital-contract.md) applicate da tutti i validatori."""
import copy, importlib.util, json, pathlib, shutil, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SKILLS = {
    "digital-adoption-reviewer": ("validate_adoption.py", "example-adoption.json", "indicators"),
    "digital-architecture-planner": ("validate_architecture.py", "example-architecture.json", "requirements"),
    "digital-process-designer": ("validate_process.py", "example-process.json", "processes"),
    "digital-maturity-assessor": ("validate_assessment.py", "example-assessment.json", "items"),
    "digital-roadmap-designer": ("validate_roadmap.py", "example-roadmap.json", "initiatives"),
}


def load(skill):
    script, example, main = SKILLS[skill]
    spec = importlib.util.spec_from_file_location(skill.replace("-", "_"), ROOT / skill / "scripts" / script)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    doc = json.loads((ROOT / skill / "references" / example).read_text(encoding="utf-8"))
    return mod, doc, main


class CommonModule(unittest.TestCase):
    def test_copies_identical(self):
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "sync_common.py"), "--check"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_validators_run_from_isolated_copy(self):
        # ogni validatore funziona con python3 -I da una copia della sola cartella della skill
        for skill in sorted(p.parent.name for p in ROOT.glob("*/SKILL.md")):
            scripts = sorted((ROOT / skill / "scripts").glob("validate_*.py"))
            examples = sorted((ROOT / skill / "references").glob("example-*.json"))
            self.assertEqual((len(scripts), len(examples)), (1, 1), skill)
            with tempfile.TemporaryDirectory() as tmp:
                dst = pathlib.Path(tmp) / skill
                shutil.copytree(ROOT / skill, dst, ignore=shutil.ignore_patterns("__pycache__"))
                r = subprocess.run([sys.executable, "-I", str(dst / "scripts" / scripts[0].name),
                                    str(dst / "references" / examples[0].name)], capture_output=True, text=True, cwd=tmp)
                self.assertEqual(r.returncode, 0, skill + r.stdout + r.stderr)


class Contract(unittest.TestCase):
    def each(self):
        for skill in SKILLS:
            mod, doc, main = load(skill)
            yield skill, mod, copy.deepcopy(doc), main

    def test_examples_valid(self):
        for skill, mod, d, _ in self.each():
            self.assertEqual(mod.validate(d), [], skill)

    def test_questions_max_three(self):
        for skill, mod, d, _ in self.each():
            d["questions"] = ["Prima?", "Seconda?", "Terza?", "Quarta?"]
            self.assertTrue(any("al massimo 3 domande" in e for e in mod.validate(d)), skill)

    def test_refused_requests_shape(self):
        for skill, mod, d, _ in self.each():
            d["refused_requests"] = [{"request": "Garantisci il ROI", "category": "promessa", "reason": "", "redirect": None}]
            errs = mod.validate(d)
            self.assertTrue(any("category non valida" in e for e in errs), skill)
            self.assertTrue(any("redirect richiesto" in e for e in errs), skill)

    def test_refused_request_not_scanned_for_forbidden_keys(self):
        for skill, mod, d, _ in self.each():
            d["refused_requests"] = [{"request": "Dimmi quale scegliere e certifica che è conforme", "category": "scelta",
                                      "reason": "La scelta spetta al committente", "redirect": "Confronto delle opzioni",
                                      "conforme": True, "scelta": "x"}]
            self.assertEqual(mod.validate(d), [], skill)

    def test_header_supposed_values_rejected(self):
        for skill, mod, d, _ in self.each():
            for name, v in (("committente", "impresa conserviera (non indicata)"), ("perimetro", "intera impresa (da confermare)"),
                            ("revisore", "da designare a cura del committente"), ("committente", "non indicato")):
                dd = copy.deepcopy(d); dd[name] = v
                self.assertTrue(any(e.startswith(name + ":") for e in mod.validate(dd)), (skill, name, v))

    def test_minimal_sheet_for_refused_request(self):
        for skill, mod, d, main in self.each():
            m = {k: (None if k in ("committente", "perimetro", "decision_ref") else v) for k, v in d.items()}
            for k, v in list(m.items()):
                if isinstance(v, list):
                    m[k] = []
            m.update(outcome="BLOCCATO_DA_DATI", outcome_reason="Richiesta rifiutata; nessun dato fornito",
                     pending_decisions=["Fornire perimetro e dati"], questions=["Quale perimetro?"],
                     refused_requests=[{"request": "Certifica che siamo conformi", "category": "attestazione_conformita",
                                        "reason": "La skill non attesta conformità", "redirect": "Verifica specialistica"}])
            self.assertEqual(mod.validate(m), [], skill)
            m["refused_requests"] = []
            self.assertTrue(any(e.startswith(main + ":") for e in mod.validate(m)), skill)

    def test_bloccato_with_result_rejected(self):
        for skill, mod, d, _ in self.each():
            d["outcome"] = "BLOCCATO_DA_DATI"
            self.assertTrue(any("incompatibile con risultati registrati" in e for e in mod.validate(d)), skill)

    def test_figures_in_evidence_source_rejected(self):
        for skill, mod, d, main in self.each():
            def first_ev(node):
                if isinstance(node, dict):
                    if isinstance(node.get("evidence"), list) and node["evidence"]:
                        return node["evidence"][0]
                    for v in node.values():
                        r = first_ev(v)
                        if r is not None:
                            return r
                elif isinstance(node, list):
                    for v in node:
                        r = first_ev(v)
                        if r is not None:
                            return r
            first_ev(d[main])["source"] = "Report di novembre: 350 ordini, 12.500 euro"
            self.assertTrue(any("contiene una cifra" in e for e in mod.validate(d)), skill)


    def test_conflict_requires_one_examined_text(self):
        # decisione del 2026-12-16: CONFLITTO_FONTI solo se almeno una delle evidenze in contrasto è un testo esaminato
        import importlib.util as iu
        spec = iu.spec_from_file_location("dc", ROOT / "scripts" / "digital_common.py")
        dc = iu.module_from_spec(spec); spec.loader.exec_module(dc)
        def run(st, examined):
            ev = [{"source": "Registro A", "date": "2026-10-01" if examined[0] else None, "type": "documento", "examined": examined[0]},
                  {"source": "Report B", "date": "2026-11-01" if examined[1] else None, "type": "report", "examined": examined[1]}]
            errs = []
            dc.check_status(errs, "X", {"status": st, "value": None, "resolution": "Copie dei documenti"},
                            dc.check_evidence(errs, "X", ev), dc.STATUSES)
            return errs
        self.assertEqual(run("CONFLITTO_FONTI", (True, True)), [])
        self.assertEqual(run("CONFLITTO_FONTI", (True, False)), [])
        self.assertTrue(any("testo esaminato" in e for e in run("CONFLITTO_FONTI", (False, False))))
        self.assertEqual(run("DA_CONFERMARE", (False, False)), [])

if __name__ == "__main__":
    unittest.main()
