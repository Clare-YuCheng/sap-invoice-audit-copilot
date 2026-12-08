# SAP Invoice Audit Copilot

> 一个给甲方/面试官「点开就能体验」的 ERP AI 作品样板：采购发票三单匹配异常审核助手。规则引擎负责准确判断，AI 负责把异常翻译成财务能用的审核意见。

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Tests](https://img.shields.io/badge/tests-7%20passed-brightgreen)

**在线 Demo**：部署到 Streamlit Cloud 后把链接填入这里。

---

## 30 秒体验

1. 打开在线 Demo 链接（或本地运行 `make run`）。
2. 左侧选择 `INV-2026-0008` —— 这张发票同时命中金额、税额、数量三类异常。
3. 点击「开始审核」，查看风险等级、异常明细、AI 解释与处置建议。
4. 点击「下载审核报告 JSON」，拿到结构化结果。

**无需 API Key**：没有配置密钥时自动使用模板解释，Demo 永远可跑。

---

## 这个作品解决什么问题

在财务共享中心，应付会计要核对采购订单（PO）、收货单（GR）和供应商发票（Invoice）是否一致。差异靠人眼找、解释靠经验写，既慢又难沉淀。

本作品把这件事拆成两层：

| 层次 | 做什么 | 为什么这样做 |
|---|---|---|
| 规则引擎 | 金额、税额、数量、供应商冻结、重复发票、单价六项确定性检查 | 财务判断必须可复现，不能交给大模型自由发挥 |
| AI 解释层 | 把命中的异常翻译成风险摘要、业务解释和下一步动作 | 展示你用 AI 增强 ERP 流程，而不是用 AI 替代业务规则 |

**边界声明**：本作品只读、不回写 SAP、不执行过账或付款。这是企业 AI 落地的基本红线。

---

## 技术架构

```mermaid
graph LR
    A[发票 JSON<br/>模拟 SAP 数据] --> B[规则引擎<br/>6 条确定性规则]
    B --> C[异常集合<br/>code / severity / SAP 表映射]
    C --> D{是否配置模型 Key?}
    D -- 是 --> E[大模型解释<br/>OpenAI 兼容协议]
    D -- 否 --> F[模板解释<br/>保证 Demo 可用]
    E --> G[结构化审核结论]
    F --> G
    G --> H[Streamlit 网页]
    G --> I[JSON 报告下载]
```

核心逻辑只用 Python 标准库；Streamlit 仅负责展示。这意味着面试官即使不装依赖，也能看懂 `src/` 里的业务判断。

---

## 目录结构

```
sap-invoice-audit-copilot/
├─ app/streamlit_app.py        # 网页入口
├─ src/
│  ├─ models.py                # 发票、异常、审核结论数据模型
│  ├─ rules.py                 # 六条规则引擎
│  ├─ llm.py                   # AI 解释层（带无 Key 降级）
│  └─ pipeline.py              # 编排：加载 → 规则 → AI → 结论
├─ data/sample_invoices.json   # 12 张合成发票
├─ data/knowledge/             # 后续做制度文档 RAG 的占位目录
├─ eval/
│  ├─ labeled_cases.json       # 人工标注的预期异常
│  ├─ evaluate.py              # 评测脚本
│  └─ report.json              # 评测报告
├─ tests/test_rules.py         # 7 个单元测试
├─ docs/                       # 架构说明与 SAP 表映射
├─ requirements.txt
├─ Makefile
└─ README.md
```

---

## 六条规则

| 异常码 | 判断逻辑 | 严重度 | SAP 语义 |
|---|---|---|---|
| `AMOUNT_MISMATCH` | 发票金额 vs 订单金额偏差 > 1% | HIGH | EKKO/EKPO vs BKPF/BSEG |
| `TAX_ABNORMAL` | 税额 vs 按 13% 推算偏差 > 0.5% | MEDIUM | BSEG-MWSKZ / BSET |
| `QUANTITY_MISMATCH` | 发票数量 vs 收货数量偏差 > 1% | HIGH | MSEG vs MRM |
| `VENDOR_BLOCKED` | 供应商冻结标识为真 | HIGH | LFB1-SPERM / LFA1 |
| `DUPLICATE_INVOICE` | 同单号，或同供应商+同金额+同日期 | MEDIUM | BKPFF / 发票校验历史 |
| `UNIT_PRICE_ABNORMAL` | 发票单价 vs 订单推算单价偏差 > 2% | MEDIUM | EKPO-NETPR |

完整字段映射见 [`docs/sap_mapping.md`](docs/sap_mapping.md)。

---

## 评测结果

在 12 张**合成标注样本**上运行 `make eval` 的结果：

| 异常码 | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| AMOUNT_MISMATCH | 3 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| TAX_ABNORMAL | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| QUANTITY_MISMATCH | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| VENDOR_BLOCKED | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| DUPLICATE_INVOICE | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| UNIT_PRICE_ABNORMAL | 3 | 0 | 0 | 1.000 | 1.000 | 1.000 |

**宏平均 F1 = 1.000**。

诚实说明：样本量小且为合成数据，这个分数只证明规则实现与标注一致，不代表生产环境效果。真正加分的是你能解释每个阈值怎么定、误报怎么处理、真实数据里会碰到什么脏数据。

---

## 本地运行

```bash
git clone <你的仓库地址>
cd sap-invoice-audit-copilot

python3 -m venv .venv && source .venv/bin/activate
make install
make run
```

浏览器打开终端提示的地址（通常是 `http://localhost:8501`）。

其他命令：

```bash
make test    # 运行 7 个单元测试
make eval    # 重新生成评测报告
```

---

## 部署到 Streamlit Cloud

1. 把仓库推送到 GitHub 并设为 Public。
2. 打开 [share.streamlit.io](https://share.streamlit.io)，用 GitHub 登录。
3. New app → 选择仓库 → Main file 填 `app/streamlit_app.py` → Deploy。
4. 把生成的公开链接填回本 README 顶部。

**密钥处理**：在 Streamlit Cloud 的 App settings → Secrets 里填：

```toml
OPENAI_API_KEY = "sk-..."
OPENAI_BASE_URL = "https://api.openai.com/v1"
AI_MODEL = "gpt-4o-mini"
```

不要提交 `.env` 或 `secrets.toml`。不填也能跑，只是用模板解释。

---

## 配置真实大模型（可选）

本地复制 `.env.example` 为 `.env` 并填写密钥，然后：

```bash
export $(cat .env | xargs)
make run
```

代码会走 `src/llm.py` 里的 OpenAI 兼容 Chat Completions 接口。任何兼容该协议的模型服务都可以接，只要改 `OPENAI_BASE_URL` 和 `AI_MODEL`。网络失败时自动降级为模板解释，不会让 Demo 白屏。

---

## 已知限制与 Roadmap

**已知限制**
- 数据全部合成，没有真实 SAP 连接；
- 重复检测是同批次内存比对，未接入历史凭证表；
- 没有制度文档检索（RAG），解释来自规则与模板/模型常识；
- 没有权限继承演示，真实系统必须按权限对象过滤数据。

**Roadmap**
- [ ] 加入 `data/knowledge/` 下的审批制度文档，做 RAG 引用溯源；
- [ ] 增加 SAP 表字段级映射的自动校验脚本；
- [ ] 用 LangGraph 把「复核 → 补单 → 再审核」做成多步工作流；
- [ ] 增加误报案例集，专门展示失败分析。

---

## 给面试官的 60 秒讲稿

> 我是一个 SAP ABAP 开发者，这个作品是我往 ERP AI 方向转型的第一个样板。我没有做一个通用聊天机器人，而是选了财务共享中心最具体的三单匹配场景。底层六条规则用 Python 标准库写成，每个阈值都能解释，并且都标了对应的 SAP 表。AI 只负责把规则结果翻译成人话——这样既保证财务判断可复现，又能让审核员直接用。我做了 12 条合成标注数据，规则层宏平均 F1 是 1.0。页面用 Streamlit 部署，没有模型密钥也能完整体验，配置密钥后会自动切换成真实大模型解释。下一步我会把审批制度文档接进来做 RAG，让解释能引用条款。

---

MIT License · 用于学习与面试展示，请勿用于真实财务决策。
