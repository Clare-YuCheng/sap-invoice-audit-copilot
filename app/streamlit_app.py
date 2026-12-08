"""Streamlit 演示页面。

运行方式（在项目根目录）：
    streamlit run app/streamlit_app.py

设计目标：面试官不需要 Python 环境，只要打开一个链接就能：
1. 选一张模拟发票；
2. 看到规则命中了什么异常；
3. 看到 AI 给出的业务解释和处置建议；
4. 下载结构化审核报告。
"""

import json
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.llm import LLMClient  # noqa: E402
from src.models import Invoice  # noqa: E402
from src.pipeline import audit_all, audit_invoice, load_invoices  # noqa: E402

DATA_PATH = ROOT / "data" / "sample_invoices.json"
RISK_LABEL = {"HIGH": "高风险", "MEDIUM": "中风险", "LOW": "低风险"}


def build_client() -> LLMClient:
    """优先读 Streamlit Secrets，其次读环境变量；都没有则用模板降级。"""
    api_key = None
    try:
        api_key = st.secrets.get("OPENAI_API_KEY")
    except Exception:
        pass
    return LLMClient(api_key=api_key)


def render_uploaded_invoice(uploaded) -> Invoice:
    """解析面试官上传的 JSON，支持单张发票或发票列表。"""
    raw = json.loads(uploaded.read().decode("utf-8"))
    if isinstance(raw, dict) and "invoices" in raw:
        raw = raw["invoices"]
    if isinstance(raw, list):
        if not raw:
            raise ValueError("上传的发票列表为空")
        raw = raw[0]
    return Invoice.from_dict(raw)


def main() -> None:
    st.set_page_config(page_title="ERP 发票智能审核 Copilot", layout="wide")
    st.title("ERP 发票智能审核 Copilot")
    st.caption("SAP ABAP 开发者转型作品样板 · 规则引擎 + AI 解释 · 只读演示，不回写 ERP")

    st.markdown(
        "**你正在看什么**：一张采购发票进来，系统先做确定性的三单匹配规则检查，"
        "再把异常交给 AI 翻译成财务人员能直接用的审核意见。"
    )

    all_invoices = load_invoices(DATA_PATH)
    by_id = {inv.invoice_id: inv for inv in all_invoices}

    with st.sidebar:
        st.header("选择一张发票")
        source = st.radio("数据来源", ["内置示例", "上传 JSON"], horizontal=True)
        if source == "内置示例":
            selected_id = st.selectbox("发票编号", list(by_id.keys()))
            invoice = by_id[selected_id]
        else:
            uploaded = st.file_uploader("上传发票 JSON", type=["json"])
            invoice = None
            if uploaded is not None:
                try:
                    invoice = render_uploaded_invoice(uploaded)
                    st.success("上传成功")
                except Exception as exc:
                    st.error(f"解析失败：{exc}")

        st.divider()
        st.subheader("这张发票")
        if invoice is not None:
            st.write(f"供应商：**{invoice.vendor_name}**（{invoice.vendor_id}）")
            st.write(f"发票金额：{invoice.invoice_amount:,.2f} {invoice.currency}")
            st.write(f"采购订单：{invoice.po_number} / 收货单：{invoice.gr_number}")
            st.write(f"冻结状态：{'已冻结' if invoice.vendor_blocked else '正常'}")

    if invoice is None:
        st.info("请在左侧选择内置示例，或上传一张发票 JSON 开始体验。")
        return

    if st.button("开始审核", type="primary"):
        client = build_client()
        result = audit_invoice(invoice, all_invoices, client)

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("风险等级", RISK_LABEL[result.risk_level])
        col2.metric("异常数量", len(result.anomalies))
        col3.metric("解释模式", "真实模型" if result.mode == "llm" else "模板降级")
        col4.metric("置信度", f"{result.confidence:.0%}")

        st.subheader("审核结论")
        st.write(result.summary)

        if result.anomalies:
            st.subheader("规则命中明细")
            rows = [a.to_dict() for a in result.anomalies]
            st.dataframe(
                rows,
                column_config={
                    "code": "异常码",
                    "severity": "严重度",
                    "field": "涉及字段",
                    "message": "说明",
                    "expected": "期望值",
                    "actual": "实际值",
                    "sap_hint": "SAP 表映射",
                },
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.success("规则引擎未发现异常。")

        with st.expander("AI 解释与处置建议", expanded=True):
            st.markdown("**解释**")
            st.write(result.explanation)
            st.markdown("**建议动作**")
            st.write(result.suggested_action)
            if result.mode != "llm":
                st.caption("当前未配置模型密钥，使用模板解释。配置后可切换为真实大模型。")

        st.download_button(
            "下载审核报告 JSON",
            data=json.dumps(result.to_dict(), ensure_ascii=False, indent=2),
            file_name=f"{result.invoice_id}_audit_result.json",
            mime="application/json",
        )

    with st.expander("附：12 张示例发票的批量审核总览"):
        overview = audit_all(all_invoices, LLMClient())
        st.dataframe(
            [
                {
                    "invoice_id": r.invoice_id,
                    "risk": RISK_LABEL[r.risk_level],
                    "anomaly_count": len(r.anomalies),
                    "codes": ", ".join(a.code for a in r.anomalies) or "-",
                }
                for r in overview
            ],
            use_container_width=True,
            hide_index=True,
        )


if __name__ == "__main__":
    main()
