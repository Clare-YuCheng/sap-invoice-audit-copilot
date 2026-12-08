"""审核编排：加载数据 → 规则判断 → AI 解释 → 结构化结论。"""

import json
from pathlib import Path
from typing import List, Optional, Sequence

from .llm import LLMClient
from .models import AuditResult, Invoice
from .rules import risk_level_of, run_rules


def load_invoices(path: str | Path) -> List[Invoice]:
    """从 JSON 文件加载发票列表。"""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        raw = raw.get("invoices", [])
    return [Invoice.from_dict(item) for item in raw]


def audit_invoice(
    invoice: Invoice,
    all_invoices: Optional[Sequence[Invoice]] = None,
    llm_client: Optional[LLMClient] = None,
) -> AuditResult:
    """审核单张发票。"""
    anomalies = run_rules(invoice, list(all_invoices) if all_invoices else None)
    client = llm_client or LLMClient()
    summary, explanation, action, confidence, mode, raw = client.explain(invoice, anomalies)
    return AuditResult(
        invoice_id=invoice.invoice_id,
        risk_level=risk_level_of(anomalies),
        anomalies=anomalies,
        summary=summary,
        explanation=explanation,
        suggested_action=action,
        confidence=confidence,
        mode=mode,
        raw_llm_response=raw,
    )


def audit_all(
    invoices: Sequence[Invoice],
    llm_client: Optional[LLMClient] = None,
) -> List[AuditResult]:
    """批量审核，重复检测会基于整批数据。"""
    client = llm_client or LLMClient()
    return [audit_invoice(invoice, invoices, client) for invoice in invoices]
