"""规则引擎单元测试：python3 -m unittest discover -s tests -v"""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.models import Invoice  # noqa: E402
from src.rules import run_rules  # noqa: E402


class RuleEngineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = json.loads((ROOT / "data/sample_invoices.json").read_text(encoding="utf-8"))["invoices"]
        cls.invoices = [Invoice.from_dict(item) for item in raw]
        cls.by_id = {inv.invoice_id: inv for inv in cls.invoices}

    def codes(self, invoice_id):
        invoice = self.by_id[invoice_id]
        return {a.code for a in run_rules(invoice, self.invoices)}

    def test_normal_invoice_has_no_anomaly(self):
        self.assertEqual(self.codes("INV-2026-0009"), set())

    def test_amount_mismatch(self):
        self.assertIn("AMOUNT_MISMATCH", self.codes("INV-2026-0002"))

    def test_tax_abnormal(self):
        self.assertIn("TAX_ABNORMAL", self.codes("INV-2026-0003"))

    def test_quantity_mismatch(self):
        self.assertIn("QUANTITY_MISMATCH", self.codes("INV-2026-0004"))

    def test_vendor_blocked(self):
        self.assertIn("VENDOR_BLOCKED", self.codes("INV-2026-0005"))

    def test_duplicate_detected_on_both_invoices(self):
        self.assertIn("DUPLICATE_INVOICE", self.codes("INV-2026-0001"))
        self.assertIn("DUPLICATE_INVOICE", self.codes("INV-2026-0006"))

    def test_combined_anomalies(self):
        codes = self.codes("INV-2026-0008")
        self.assertEqual(
            codes,
            {"AMOUNT_MISMATCH", "TAX_ABNORMAL", "QUANTITY_MISMATCH"},
        )


if __name__ == "__main__":
    unittest.main()
