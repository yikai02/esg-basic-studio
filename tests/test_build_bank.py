"""Integrity tests for ESG Basic Exam question bank, guide JSON & GoodNotes PDF."""

from __future__ import annotations

import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
BANK_PATH = ROOT / "public" / "data" / "bank.cleaned.json"
AUDIT_PATH = ROOT / "public" / "data" / "audit_report.json"
GUIDE_PATH = ROOT / "public" / "data" / "guide.json"
PDF_PATH = ROOT / "public" / "docs" / "永續發展基礎能力測驗_零基礎完整講義.pdf"

VALID_DOMAINS = {"C1", "C2", "C3", "C4"}
VALID_SECTIONS = {
    "C101", "C102", "C103", "C104",
    "C201", "C202", "C203",
    "C301", "C302", "C303", "C304",
    "C401", "C402", "C403", "C404", "C405", "C406",
}
VALID_LETTERS = {"A", "B", "C", "D"}


class TestBuildBank(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bank = json.loads(BANK_PATH.read_text(encoding="utf-8"))
        cls.audit = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
        cls.guide = json.loads(GUIDE_PATH.read_text(encoding="utf-8"))

    def test_papers_and_total_count(self) -> None:
        self.assertEqual(len(self.bank["papers"]), 10)
        self.assertEqual(len(self.bank["questions"]), 800)
        by_pid: dict[str, int] = {}
        for q in self.bank["questions"]:
            by_pid[q["pid"]] = by_pid.get(q["pid"], 0) + 1
        for p in self.bank["papers"]:
            self.assertEqual(by_pid.get(p["id"]), 80, f"Paper {p['id']} should have 80 questions")

    def test_question_schema_and_taxonomy(self) -> None:
        seen_keys = set()
        seen_sections = set()
        for q in self.bank["questions"]:
            self.assertNotIn(q["k"], seen_keys)
            seen_keys.add(q["k"])
            self.assertTrue(q["q"].strip(), f"Empty stem: {q['k']}")
            self.assertEqual(len(q["o"]), 4, f"Expected 4 options: {q['k']}")
            for opt in q["o"]:
                self.assertTrue(opt.strip(), f"Empty option in {q['k']}")
            self.assertIn(q["a"], VALID_LETTERS)
            self.assertTrue(len(q["va"]) >= 1 and set(q["va"]).issubset(VALID_LETTERS))
            self.assertIn(q["sj"], VALID_DOMAINS)
            sec_code = q["tp"].split(" ")[0]
            self.assertIn(sec_code, VALID_SECTIONS)
            self.assertTrue(sec_code.startswith(q["sj"]), f"Domain/section mismatch: {q['k']} {q['sj']} vs {q['tp']}")
            seen_sections.add(sec_code)
        self.assertEqual(seen_sections, VALID_SECTIONS, "All 17 official sections must be populated")

    def test_dedup_symmetry_and_explanations(self) -> None:
        by_key = {q["k"]: q for q in self.bank["questions"]}
        canon_count = 0
        for q in self.bank["questions"]:
            if q["canonical"]:
                canon_count += 1
                ex = q.get("ex", "").strip()
                self.assertGreaterEqual(len(ex), 25, f"Missing/short explanation for {q['k']}: {ex!r}")
                self.assertNotIn("本題正確答案為", ex, f"Banned filler in {q['k']}")
            for pk in q["dupPeers"]:
                self.assertIn(pk, by_key)
                self.assertIn(q["k"], by_key[pk]["dupPeers"])
                self.assertEqual(q["dedupGroup"], by_key[pk]["dedupGroup"])
        self.assertEqual(canon_count, self.bank["meta"]["canonicalQuestions"])
        self.assertEqual(canon_count, self.audit["summary"]["explanationsCovered"])

    def test_guide_and_pdf_integrity(self) -> None:
        chapters = self.guide["chapters"]
        self.assertEqual(len(chapters), 9)
        for ch in chapters:
            self.assertIn("<svg", ch["diagramSvg"])
            self.assertTrue(len(ch["sections"]) >= 2)
        self.assertTrue(PDF_PATH.exists(), "GoodNotes guide PDF must exist")
        self.assertGreater(PDF_PATH.stat().st_size, 150_000)
        self.assertEqual(PDF_PATH.read_bytes()[:5], b"%PDF-")


if __name__ == "__main__":
    unittest.main()
