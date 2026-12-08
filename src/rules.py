"""确定性规则引擎。

为什么先写规则再接大模型？
- 金额、税额、数量这类判断必须可复现，不能交给模型自由发挥；
- 面试官最看重的是"你懂业务约束"，规则代码就是最好的证据；
- 大模型只负责把规则结果翻译成人话，责任边界清晰。
"""

from typing import Dict, List, Optional

from .models import Anomaly, Invoice

SEVERITY_ORDER = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}


def _diff_rate(actual: float, expected: float) -> float:
    """计算相对偏差；expected 为 0 时返回 1。"""
    if expected == 0:
        return 1.0
    return abs(actual - expected) / abs(expected)


def check_amount_match(invoice: Invoice, tolerance: float = 0.01) -> List[Anomaly]:
    """规则 1：发票金额与采购订单金额是否一致（容差 1%）。"""
    if _diff_rate(invoice.invoice_amount, invoice.po_amount) <= tolerance:
        return []
    return [Anomaly(
        code="AMOUNT_MISMATCH",
        severity="HIGH",
        field="invoice_amount / po_amount",
        message="发票金额与采购订单金额偏差超过 1%",
        expected=f"{invoice.po_amount:,.2f} {invoice.currency}",
        actual=f"{invoice.invoice_amount:,.2f} {invoice.currency}",
        sap_hint="EKKO/EKPO 采购订单金额 vs BKPF/BSEG 发票凭证金额",
    )]


def check_tax_reasonable(invoice: Invoice, tax_rate: float = 0.13, tolerance: float = 0.005) -> List[Anomaly]:
    """规则 2：税额是否接近发票金额的 13%（容差 0.5%）。"""
    expected_tax = invoice.invoice_amount * tax_rate
    if _diff_rate(invoice.tax_amount, expected_tax) <= tolerance:
        return []
    return [Anomaly(
        code="TAX_ABNORMAL",
        severity="MEDIUM",
        field="tax_amount",
        message="税额与按 13% 税率推算的金额不符",
        expected=f"{expected_tax:,.2f} {invoice.currency}",
        actual=f"{invoice.tax_amount:,.2f} {invoice.currency}",
        sap_hint="BSEG.MWSKZ 税码与 BSET 税项明细",
    )]


def check_quantity_match(invoice: Invoice, tolerance: float = 0.01) -> List[Anomaly]:
    """规则 3：发票数量与收货数量是否一致（容差 1%）。"""
    if _diff_rate(invoice.quantity, invoice.gr_quantity) <= tolerance:
        return []
    return [Anomaly(
        code="QUANTITY_MISMATCH",
        severity="HIGH",
        field="quantity / gr_quantity",
        message="发票数量与收货单数量偏差超过 1%",
        expected=f"{invoice.gr_quantity:,.2f}",
        actual=f"{invoice.quantity:,.2f}",
        sap_hint="MSEG 物料凭证收货数量 vs RSEC/MRM 发票校验数量",
    )]


def check_vendor_blocked(invoice: Invoice) -> List[Anomaly]:
    """规则 4：供应商是否处于冻结/黑名单状态。"""
    if not invoice.vendor_blocked:
        return []
    return [Anomaly(
        code="VENDOR_BLOCKED",
        severity="HIGH",
        field="vendor_blocked",
        message="供应商已被冻结，禁止自动付款",
        expected="未冻结",
        actual="已冻结",
        sap_hint="LFB1.LFB1-SPERM / LFA1 供应商主数据冻结标识",
    )]


def check_duplicate_invoice(invoice: Invoice, all_invoices: Optional[List[Invoice]] = None) -> List[Anomaly]:
    """规则 5：重复发票检测（同单号，或同供应商+同金额+同日期）。"""
    if not all_invoices:
        return []
    for other in all_invoices:
        if other is invoice:
            continue
        same_id = other.invoice_id == invoice.invoice_id
        same_business_key = (
            other.vendor_id == invoice.vendor_id
            and abs(other.invoice_amount - invoice.invoice_amount) < 0.01
            and other.invoice_date == invoice.invoice_date
        )
        if same_id or same_business_key:
            return [Anomaly(
                code="DUPLICATE_INVOICE",
                severity="MEDIUM",
                field="invoice_id",
                message=f"疑似重复发票，与 {other.invoice_id} 的业务要素一致",
                expected="唯一发票",
                actual=f"命中 {other.invoice_id}",
                sap_hint="BKPFF/BSEG 凭证重复检查与发票校验历史",
            )]
    return []


def check_unit_price(invoice: Invoice, tolerance: float = 0.02) -> List[Anomaly]:
    """规则 6：发票单价与订单推算单价是否一致（容差 2%）。"""
    expected_unit = invoice.po_amount / invoice.po_quantity if invoice.po_quantity else 0.0
    if _diff_rate(invoice.unit_price, expected_unit) <= tolerance:
        return []
    return [Anomaly(
        code="UNIT_PRICE_ABNORMAL",
        severity="MEDIUM",
        field="unit_price",
        message="发票单价与订单推算单价偏差超过 2%",
        expected=f"{expected_unit:,.2f}",
        actual=f"{invoice.unit_price:,.2f}",
        sap_hint="EKPO.NETPR / EKPO-BRTWR 采购信息记录价格",
    )]


def run_rules(invoice: Invoice, all_invoices: Optional[List[Invoice]] = None) -> List[Anomaly]:
    """执行全部规则，并按严重程度排序。"""
    anomalies: List[Anomaly] = []
    anomalies += check_amount_match(invoice)
    anomalies += check_tax_reasonable(invoice)
    anomalies += check_quantity_match(invoice)
    anomalies += check_vendor_blocked(invoice)
    anomalies += check_duplicate_invoice(invoice, all_invoices)
    anomalies += check_unit_price(invoice)
    return sorted(anomalies, key=lambda a: SEVERITY_ORDER.get(a.severity, 99))


def risk_level_of(anomalies: List[Anomaly]) -> str:
    """根据异常集合推导整体风险等级。"""
    severities = {a.severity for a in anomalies}
    if "HIGH" in severities:
        return "HIGH"
    if "MEDIUM" in severities:
        return "MEDIUM"
    return "LOW"


def anomaly_code_counts(anomalies: List[Anomaly]) -> Dict[str, int]:
    """统计各规则命中次数，供评测脚本使用。"""
    counts: Dict[str, int] = {}
    for anomaly in anomalies:
        counts[anomaly.code] = counts.get(anomaly.code, 0) + 1
    return counts
