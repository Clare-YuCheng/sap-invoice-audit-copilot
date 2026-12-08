# 架构说明

```mermaid
graph TD
    U[面试官浏览器] --> S[Streamlit 页面<br/>app/streamlit_app.py]
    S --> P[编排层<br/>src/pipeline.py]
    P --> R[规则引擎<br/>src/rules.py]
    P --> L[解释层<br/>src/llm.py]
    R --> M[数据模型<br/>src/models.py]
    L --> M
    D[(data/sample_invoices.json)] --> P
    P --> O[结构化审核结论<br/>AuditResult]
    O --> S
    O --> J[JSON 报告下载]
```

## 分层职责

| 层 | 文件 | 职责 | 为什么独立 |
|---|---|---|---|
| 展示层 | `app/streamlit_app.py` | 选发票、显示结果、下载报告 | 换 Gradio 或企业内部前端不影响核心 |
| 编排层 | `src/pipeline.py` | 串起加载、规则、解释、结论 | 唯一业务入口，便于测试 |
| 规则层 | `src/rules.py` | 六条确定性检查 | 可复现、可审计、可单测 |
| 解释层 | `src/llm.py` | 调模型或模板降级 | 密钥/网络问题不影响主流程 |
| 模型层 | `src/models.py` | 数据结构与序列化 | 前后端契约稳定 |

## 数据流

1. `load_invoices()` 读取 12 张合成发票。
2. `run_rules()` 对目标发票执行六条规则，返回 `Anomaly` 列表。
3. `risk_level_of()` 根据最高严重度得出 HIGH / MEDIUM / LOW。
4. `LLMClient.explain()` 在有 Key 时调用模型；无 Key 或失败时返回模板解释。
5. `AuditResult` 汇总所有信息，页面展示并允许下载 JSON。

## 扩展点

- 接真实 SAP：把 `load_invoices()` 换成 OData/BAPI 客户端，保持 `Invoice.from_dict()` 契约不变。
- 加制度 RAG：在 `src/` 下新增 `rag.py`，在 `pipeline.py` 里把检索到的条款注入 `LLMClient` 的 prompt。
- 加权限：在 `load_invoices()` 阶段按用户权限过滤数据，AI 层永远看不到越权数据。
- 加写操作：单独做 `approval.py`，必须有人审批确认后才调用 BAPI，绝不由模型直接触发。
