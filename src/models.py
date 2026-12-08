"""数据模型。

设计原则：
1. 只用 Python 标准库，clone 下来就能跑，不依赖任何第三方包；
2. 字段名刻意贴近 SAP 业务语义，方便向甲方解释你懂底层数据；
3. 所有输出都能直接序列化为 JSON，便于网页展示和报告下载。
"""

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class Invoice:
    """一张采购发票，字段按 SAP 三单匹配场景抽象。"""

    invoice_id: str
    vendor_id: str
    vendor_name: str
    po_number: str
    gr_number: str
    invoice_date: str
    invoice_amount: float
    tax_amount: float
    quantity: float
    unit_price: float
    po_amount: float
    po_quantity: float
    gr_quantity: float
    currency: str = "CNY"
    vendor_blocked: bool = False

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "Invoice":
        """从字典安全地构造发票对象，缺字段时给出明确报错。"""
        required = [
            "invoice_id", "vendor_id", "vendor_name", "po_number", "gr_number",
            "invoice_date", "invoice_amount", "tax_amount", "quantity",
            "unit_price", "po_amount", "po_quantity", "gr_quantity",
        ]
        missing = [key for key in required if key not in raw]
        if missing:
            raise ValueError(f"发票数据缺少字段：{', '.join(missing)}")

        return cls(
            invoice_id=str(raw["invoice_id"]),
            vendor_id=str(raw["vendor_id"]),
            vendor_name=str(raw["vendor_name"]),
            po_number=str(raw["po_number"]),
            gr_number=str(raw["gr_number"]),
            invoice_date=str(raw["invoice_date"]),
            invoice_amount=float(raw["invoice_amount"]),
            tax_amount=float(raw["tax_amount"]),
            quantity=float(raw["quantity"]),
            unit_price=float(raw["unit_price"]),
            po_amount=float(raw["po_amount"]),
            po_quantity=float(raw["po_quantity"]),
            gr_quantity=float(raw["gr_quantity"]),
            currency=str(raw.get("currency", "CNY")),
            vendor_blocked=bool(raw.get("vendor_blocked", False)),
        )

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Anomaly:
    """一条审核异常。sap_hint 告诉面试官这条规则对应 SAP 里的哪张表。"""

    code: str
    severity: str
    field: str
    message: str
    expected: str
    actual: str
    sap_hint: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class AuditResult:
    """一张发票的完整审核结论。"""

    invoice_id: str
    risk_level: str
    anomalies: List[Anomaly] = field(default_factory=list)
    summary: str = ""
    explanation: str = ""
    suggested_action: str = ""
    confidence: float = 0.0
    mode: str = "template"
    raw_llm_response: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
