# SAP 业务语义映射

这张表是给甲方/面试官看的：证明作品里的字段不是随便编的，而是对应真实 SAP  objects。

| 作品字段 | 业务含义 | 典型 SAP 表/字段 | 说明 |
|---|---|---|---|
| `po_number` | 采购订单号 | EKKO-EBELN | 采购订单抬头 |
| `po_amount` | 订单金额 | EKPO-NETWR / EKKO | 示例中按含税同口径简化 |
| `po_quantity` | 订单数量 | EKPO-MENGE | 订单行项目数量 |
| `gr_number` | 收货单号 | MSEG-BELNR | 物料凭证 |
| `gr_quantity` | 收货数量 | MSEG-MENGE | 实际入库数量 |
| `invoice_id` | 发票号 | BKPF-BELNR（发票校验凭证） | 示例中用业务发票号 |
| `invoice_amount` | 发票金额 | BSEG-DMBTR | 本位币金额 |
| `tax_amount` | 税额 | BSET-KBETR / BSEG-MWSKZ | 税码与税额明细 |
| `vendor_id` | 供应商编号 | LFA1-LIFNR | 供应商主数据 |
| `vendor_name` | 供应商名称 | LFA1-NAME1 | 供应商主数据 |
| `vendor_blocked` | 冻结标识 | LFB1-SPERM / LFA1-SPERR | 付款冻结/采购冻结 |
| `unit_price` | 发票单价 | EKPO-NETPR / EININFO | 采购信息记录价格 |

## 简化说明

为了保持 MVP 最小，本作品做了如下简化，讲稿里要主动说明：

1. `po_amount` 与 `invoice_amount` 统一按含税同口径比较，真实项目要区分净额/税额/含税额。
2. 税率固定为 13%，真实项目应从税码 BSET 动态读取。
3. 容差（1% / 0.5% / 2%）写死在规则里，真实项目应做成可配置参数。
4. 重复发票只比对当前批次，真实项目要查历史发票校验凭证。
5. 多币种场景未处理汇率，真实项目需引入汇率与日期口径。

主动承认简化，比假装完美更能建立信任。
