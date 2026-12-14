# API 契约 v1（W1 冻结）

> 冻结日期：2026-11-19。任何字段变更先改本文件，再改代码与前端类型。
> 通用约定：
> - 前缀 `/api`；JSON 请求与响应；UTF-8。
> - 金额字段一律 `*_cent: int`；重量 `*_g`；产量 `*_kg: float`。
> - 每个响应带 `X-Trace-Id` 头。
> - 错误体：`{"detail": {"code": "...", "message": "...", "detail": ...}}`
> - 错误码：`not_found` 404 / `validation_failed` 422 / `conflict` 409 / `ai_not_available` 503 / `ai_guard_rejected` 502

---

## 0 系统

### GET /api/health
```json
{
  "status": "ok",
  "app": "众得云田 · 新农人智营台",
  "version": "0.1.0",
  "env": "dev",
  "db_ready": true,
  "table_count": 16,
  "llm_configured": false,
  "ai_strict_mode": true
}
```

### GET /api/meta
返回口径常量：金额单位、等级系数、渠道系数、承诺时效、真实性枚举、占位参数状态、卖点规则键。

---

## 1 建档

### POST /api/farms/parse
一句话 → 档案草稿（AI-A1，schema 校验，失败回问用户，不猜）。

请求：
```json
{ "text": "我家在 XX 村种了 8 亩柑橘，11 月采收" }
```
响应：
```json
{
  "trace_id": "tr_...",
  "draft": {
    "name": "李响的农场",
    "region_name": "XX 村",
    "crop_name": "柑橘",
    "area_mu": 8.0,
    "expected_harvest_month": 11
  },
  "missing": ["region_code", "lng", "lat"],
  "questions": ["请在地图上确认地块位置"]
}
```
- 严格版：LLM 不可用返回 503 `ai_not_available`，不返回模板猜测。

### POST /api/farms
落库建档，返回 `farm`、`plot`、`batch` 三对象 id。

### GET /api/farms/{farm_id}
返回农场档案 + 地块 + 批次 + 站点状态。

---

## 2 模板化农场展示

### GET /api/templates
返回模板列表，每个模板含区块定义：
```json
[{ "id": "tpl-orchard-classic", "name": "果园经典版",
   "blocks": [{"key":"hero","required":true},{"key":"plots","required":true},
              {"key":"trace","required":false},{"key":"contact","required":false}] }]
```

### POST /api/sites/compose
请求：`{ "farm_id": "...", "template_id": "tpl-orchard-classic", "enabled_blocks": ["hero","plots","trace"] }`
响应：`{ "site_id": "...", "status": "published", "snapshot_url": "/site/{farm_id}.html" }`

### PUT /api/sites/{farm_id}/blocks
请求：`{ "enabled_blocks": ["hero","plots"] }`，返回更新后的区块列表与快照时间。

---

## 3 AI 农品包装上架（主线）

### GET /api/supply-skus?farm_id=
按农场作物品类匹配供给库，返回可用 SKU 列表与匹配理由。

### POST /api/listings/batch
请求：
```json
{ "farm_id": "f1", "supply_sku_ids": ["s1","s2"], "channel": "community" }
```
响应：
```json
{ "trace_id": "tr_...", "generated": 2, "skipped": 0,
  "items": [{"supply_sku_id":"s1","listing_id":"l1","status":"generated","reason":null}] }
```
- 每个 listing 的文案必须通过**数字白名单校验**；不通过的 SKU 计入 `skipped` 并给 `reason`。
- 部分失败不整体失败：返回 200 + 明细。

### POST /api/listings/{listing_id}/publish
上架，返回状态与可访问的商品页地址。

### GET /api/listings/{listing_id}
返回商品详情、卖点、槽位快照、AI 留痕 trace。

---

## 4 新农人起号

### POST /api/content/packs
请求：`{ "farm_id": "f1", "days": 7, "channels": ["moments","video_script"] }`
响应：按天返回选题、正文/脚本、引用槽位、可用状态。

### GET /api/content?farm_id=
内容资产列表，含类型、状态、生成时间。

---

## 5 产销履约与品控

### GET /api/ops/board
履约看板：待分拣、在途、延误、售后。

### POST /api/ops/qc/inspect
请求：`{ "batch_id": "b1", "items": [{"item":"sugar_brix","value":12.6}] }`
响应：`{ "grade": "A", "conclusion": "pass", "reasons": [], "trace_id": "tr_..." }`
- **完全确定性**，不调用 LLM。

### POST /api/ops/after-sales/{order_id}/diagnose
响应：`{ "conclusion": "logistics", "confidence_band": "rule", "explanation": null, "trace_id": "..." }`
- 结论由规则算出；`explanation` 由 AI-A5 生成，不可用时为 null 且不报错（结论仍可用）。

### GET /api/trace/{code}
公开溯源页数据，仅返回白名单字段（见 `TRACE_VISIBLE_FIELDS`）。

### GET /api/tasks/daily?farmer_id=
每日任务清单：`priority` 由确定性权重算出，`reason_json` 给结构，AI 只负责把结构翻译成人话。

### GET /api/logs/{trace_id}
决策日志回放：`actor`、`intent`、输入、输出、模型、prompt 哈希、校验结果。

---

## 前端类型生成

W1 起，前端 `web/src/shared/api-types.ts` 手工维护，字段以本文件为准；W5 联调前用 OpenAPI 校验一次差异。