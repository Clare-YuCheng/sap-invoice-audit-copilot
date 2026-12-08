"""AI 解释层。

关键设计：无 API Key 时自动降级为模板解释。
这样面试官点开在线 Demo，不需要任何密钥也能看到完整流程；
你在 README 里再说明"配置 Key 后会切换为真实模型解释"，作品就既稳又有想象力。
"""

import json
import os
import urllib.request
from typing import List, Optional, Tuple

from .models import Anomaly, Invoice


class LLMClient:
    """兼容 OpenAI Chat Completions 协议的轻量客户端，只用标准库。"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: int = 20,
    ) -> None:
        self.api_key = api_key if api_key is not None else os.getenv("OPENAI_API_KEY", "")
        self.base_url = (base_url or os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
        self.model = model or os.getenv("AI_MODEL") or "gpt-4o-mini"
        self.timeout = timeout

    def explain(self, invoice: Invoice, anomalies: List[Anomaly]) -> Tuple[str, str, str, float, str, Optional[str]]:
        """返回 (摘要, 解释, 建议动作, 置信度, 模式, 原始响应)。"""
        if not self.api_key:
            return self._template_explanation(invoice, anomalies)
        try:
            return self._call_model(invoice, anomalies)
        except Exception as exc:  # 网络、配额、格式问题都不应该让 Demo 崩掉
            summary, explanation, action, confidence, _, _ = self._template_explanation(invoice, anomalies)
            return summary, explanation, action, confidence, "template_fallback", f"模型调用失败：{exc}"

    def _build_prompt(self, invoice: Invoice, anomalies: List[Anomaly]) -> str:
        anomaly_payload = [a.to_dict() for a in anomalies]
        return (
            "你是企业 ERP 财务审核助手。请基于给定的发票数据和规则引擎命中的异常，"
            "输出中文 JSON，且只输出 JSON，不要 Markdown 代码块。\n"
            "JSON 字段：summary(一句话风险摘要), explanation(逐条解释异常的业务含义), "
            "suggested_action(下一步人工处理建议), confidence(0~1 的数字)。\n"
            "注意：只做解释和建议，不要声称已过账或已付款。\n\n"
            f"发票数据：{json.dumps(invoice.to_dict(), ensure_ascii=False)}\n"
            f"规则异常：{json.dumps(anomaly_payload, ensure_ascii=False)}\n"
        )

    def _call_model(self, invoice: Invoice, anomalies: List[Anomaly]) -> Tuple[str, str, str, float, str, Optional[str]]:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "你是严谨的企业财务审核助手，回答要可审计、可追溯。"},
                {"role": "user", "content": self._build_prompt(invoice, anomalies)},
            ],
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
        }
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            data = json.load(response)
        content = data["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        return (
            str(parsed.get("summary", "")).strip(),
            str(parsed.get("explanation", "")).strip(),
            str(parsed.get("suggested_action", "")).strip(),
            float(parsed.get("confidence", 0.85)),
            "llm",
            content,
        )

    @staticmethod
    def _template_explanation(invoice: Invoice, anomalies: List[Anomaly]) -> Tuple[str, str, str, float, str, Optional[str]]:
        """无 Key 时的确定性解释，保证 Demo 永远可用。"""
        if not anomalies:
            return (
                "未发现规则异常，建议按正常流程进入人工确认。",
                f"发票 {invoice.invoice_id} 在金额、税额、数量、供应商状态与重复检查上均通过规则校验。",
                "可进入正常付款流程；本 Demo 不会执行任何写回 SAP 的操作。",
                0.95,
                "template",
                None,
            )

        high = sum(1 for a in anomalies if a.severity == "HIGH")
        medium = sum(1 for a in anomalies if a.severity == "MEDIUM")
        summary = f"共发现 {len(anomalies)} 项异常：高风险 {high} 项、中风险 {medium} 项，建议人工复核后再决定付款。"
        explanation = "；".join(a.message for a in anomalies) + "。以上结论来自确定性规则引擎，未调用大模型。"
        if high:
            action = "先冻结该发票，要求业务确认订单/收货差异并更正发票；复核通过前禁止付款。"
        else:
            action = "转人工复核：核对税额与重复发票情况，确认无误后再进入付款流程。"
        return summary, explanation, action, 0.90, "template", None
