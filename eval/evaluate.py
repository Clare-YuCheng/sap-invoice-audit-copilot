"""规则引擎评测脚本。

运行：python3 eval/evaluate.py
输出：控制台报告 + eval/report.json
指标：按异常码计算 precision / recall / F1，并给出总体宏平均。
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.models import Invoice  # noqa: E402
from src.rules import anomaly_code_counts, run_rules  # noqa: E402


def _safe_div(numerator: int, denominator: int) -> float:
    return numerator / denominator if denominator else 0.0


def main() -> None:
    invoices = [
        Invoice.from_dict(item)
        for item in json.loads((ROOT / "data/sample_invoices.json").read_text(encoding="utf-8"))["invoices"]
    ]
    labels = {
        item["invoice_id"]: set(item["expected"])
        for item in json.loads((ROOT / "eval/labeled_cases.json").read_text(encoding="utf-8"))["cases"]
    }

    per_code = {
        "AMOUNT_MISMATCH": {"tp": 0, "fp": 0, "fn": 0},
        "TAX_ABNORMAL": {"tp": 0, "fp": 0, "fn": 0},
        "QUANTITY_MISMATCH": {"tp": 0, "fp": 0, "fn": 0},
        "VENDOR_BLOCKED": {"tp": 0, "fp": 0, "fn": 0},
        "DUPLICATE_INVOICE": {"tp": 0, "fp": 0, "fn": 0},
        "UNIT_PRICE_ABNORMAL": {"tp": 0, "fp": 0, "fn": 0},
    }

    for invoice in invoices:
        expected = labels.get(invoice.invoice_id, set())
        predicted = set(anomaly_code_counts(run_rules(invoice, invoices)).keys())
        for code in per_code:
            if code in expected and code in predicted:
                per_code[code]["tp"] += 1
            elif code in predicted and code not in expected:
                per_code[code]["fp"] += 1
            elif code in expected and code not in predicted:
                per_code[code]["fn"] += 1

    report = {}
    print("规则引擎评测报告")
    print("-" * 68)
    print(f"{'异常码':<24}{'TP':>4}{'FP':>4}{'FN':>4}{'Precision':>12}{'Recall':>10}{'F1':>8}")
    print("-" * 68)
    f1_scores = []
    for code, counter in per_code.items():
        tp, fp, fn = counter["tp"], counter["fp"], counter["fn"]
        precision = _safe_div(tp, tp + fp)
        recall = _safe_div(tp, tp + fn)
        f1 = _safe_div(2 * precision * recall, precision + recall)
        f1_scores.append(f1)
        report[code] = {
            **counter,
            "precision": round(precision, 3),
            "recall": round(recall, 3),
            "f1": round(f1, 3),
        }
        print(f"{code:<24}{tp:>4}{fp:>4}{fn:>4}{precision:>12.3f}{recall:>10.3f}{f1:>8.3f}")
    print("-" * 68)
    macro_f1 = sum(f1_scores) / len(f1_scores)
    report["macro_f1"] = round(macro_f1, 3)
    report["sample_count"] = len(invoices)
    print(f"样本数: {len(invoices)}  宏平均 F1: {macro_f1:.3f}")

    out = ROOT / "eval/report.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"报告已写入: {out}")


if __name__ == "__main__":
    main()
