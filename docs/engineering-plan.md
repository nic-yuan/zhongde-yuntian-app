# 工程路数（Engineering Plan）

> 版本：v1.0（2026-11-19）
> 目标：把五步闭环落成 22 天内可运行、可演示、可复算的完整系统
> 上游：`product-analysis.md`（产品定义）、`data-map.md`（数据）、`roadmap.md`（阶段）

---

## 一、三个前置工程判断

### 判断一：五步闭环不是五个功能，是同一份数据的五个视图

```
建档     → 写 farm / plot / batch
模板站   → 读 farm / plot / batch，写 site 配置
上架     → 读 batch / monitor / supply_sku，写 listing / content
起号     → 读 farm / batch / listing，写 content
履约品控 → 读 listing / batch，写 order / fulfillment / qc_event / trace
```

**推论：先冻对象模型与数据契约，再写任何界面。** 五步各自建一套数据，是这类产品最常见的崩盘方式——后台改了、前台不认、溯源断链。

### 判断二：AI 必须是「槽位 + 规则 + 受限生成」三段式，不能是自由生成

自由生成的文案不可复现、不可校验、答辩一问「这句卖点哪来的」就答不上。

三段式：
1. **槽位**：确定性层把可用事实列成键值对（积温 2870℃、糖度 12.3、pH 6.4、采收 11-08）
2. **规则**：每个品类有卖点模板（`{积温}℃ 生长期` / `{土壤pH} 微酸性土壤`），槽位缺失则该句不生成
3. **受限生成**：LLM 只做语言组织，输出经**数字白名单校验器**——文案中每个数字必须能在槽位表命中，否则整条重试，二次失败则该 SKU 不出文案

这条校验器是本项目的技术亮点，也是「和通用文案工具的区别」的硬证据。

### 判断三：双边共用一套 API 与一份数据，后台不是第二套系统

众得园后台只做四件事：维护供给库、执行品控、调度履约、查看新农人。它读写的表与新农人端完全相同，只是权限与视图不同。

**推论：不做两套后端、不做两套数据库、不做数据同步。** 现场演示「后台改分级标准 → 前台卖点立刻变化」靠的就是同源，这是最有说服力的双边叙事。

---

## 二、技术选型

| 层 | 选型 | 理由 | 明确不用 |
|---|---|---|---|
| 后端 | Python 3.11+ / FastAPI | 确定性计算与 pandas 同栈；异步够用；OpenAPI 自动出契约 | Django（重）、Flask（无类型契约） |
| 计算 | pandas + 纯函数 service | 可单测、可复算、可回放 | 在业务层写 SQL 大杂烩 |
| 存储 | SQLite（业务）+ Parquet/CSV（派生物） | 零部署、单文件、现场拷走就能跑 | PostgreSQL/MySQL（要装服务）、Redis |
| 调度 | 启动时批算 + 一个轻量定时线程 | 演示规模不需要任务队列 | Celery / Airflow / Kafka |
| 前端 | React 18 + Vite + TS + ECharts | 旧项目已验证；构建快；图表够用 | Next.js（SSR 无收益）、Vue |
| 样式 | Tailwind + 少量自研组件 | 22 天工期，组件库定制成本高于自研 | Ant Design 全量（体积与风格） |
| 状态 | TanStack Query + 局部 useState | 数据请求即状态，别上 Redux | Redux / MobX |
| LLM | 统一 gateway，后端调用 | 密钥不出后端；可切换供应商；可留痕 | 前端直连模型 |
| 部署 | 一键脚本（uvicorn + 静态包）+ Docker 可选 | 断网可跑是第一优先 | K8s / 微服务 |

---

## 三、系统架构（六层）

```
┌─────────────────────────────────────────────┐
│ L6 交付层   一键启动 / 静态前端 / 快照兜底      │
├─────────────────────────────────────────────┤
│ L5 接口层   FastAPI 路由（按五步分 5 组 + 2 组）│
├─────────────────────────────────────────────┤
│ L4 AI 层    5 个受限调用点 + 数字白名单校验器   │
├─────────────────────────────────────────────┤
│ L3 服务层   5 条确定性链路（纯函数，可单测）     │
├─────────────────────────────────────────────┤
│ L2 领域层   对象模型 / 口径常量 / 规则表         │
├─────────────────────────────────────────────┤
│ L1 数据层   接入(真实源) → 推算 → 仿真 → SQLite │
└─────────────────────────────────────────────┘
```

**依赖方向只能向下。L4 可以调 L3，L3 绝不调 L4。**

---

## 四、代码目录

```
zhongde-yuntian-20261212/
├─ app/
│  ├─ core/           配置、日志、错误、trace_id、decision_log
│  ├─ domain/         pydantic 模型、口径常量、分级规则表
│  ├─ ingestion/      数据源接入（气象/土壤/营养/价格/履约）+ 推算法
│  ├─ services/
│  │   ├─ farm_builder.py      1 建档结构化
│  │   ├─ site_composer.py     2 模板站组装
│  │   ├─ listing_engine.py    3 卖点与上架
│  │   ├─ content_studio.py    4 内容包生成
│  │   └─ fulfillment_ops.py   5 品控 / 履约 / 归因
│  ├─ ai/
│  │   ├─ gateway.py           供应商适配 + 超时 + 重试 + 留痕
│  │   ├─ prompts/             5 个调用点的受控模板
│  │   └─ validators.py        数字白名单校验、合规词校验
│  ├─ api/             路由（farms / sites / listings / content / ops / tasks / logs）
│  ├─ repos/           SQLite 仓储（每表一个 repo）
│  └─ jobs/            批算任务（每日任务清单、履约状态推进）
├─ web/
│  └─ src/
│     ├─ apps/farmer/    6 页：档案/主页/上架/内容/履约/溯源
│     ├─ apps/platform/  4 页：供给库/品控/履约调度/新农人
│     └─ shared/         组件、api client、图表封装、真实性标签
├─ data/
│  ├─ raw/        原始抓取（不进交付包）
│  ├─ derived/    推算与仿真产物
│  └─ seed/       演示种子数据
├─ tests/         单测 + 契约测试 + 端到端脚本
├─ scripts/       fetch_data.py / run_all.py / package.py
└─ docs/          本目录
```

---

## 五、数据模型（核心 16 张表）

| 表 | 关键字段 | 说明 |
|---|---|---|
| `region` | code, name, level, parent_code | 行政区划，建档地址标准化 |
| `new_farmer` | id, name, phone_masked, village_code, level, status | 新农人主体 |
| `farm` | id, farmer_id, name, region_code, lng, lat, total_mu, template_id, site_status | 农场 |
| `plot` | id, farm_id, name, crop_variety_id, area_mu, lng, lat, plant_date | 地块 / 种养单元 |
| `batch` | id, plot_id, batch_no, sow_date, harvest_date, est_yield_kg, grade, status | **溯源与品控锚点** |
| `monitor_daily` | plot_id, date, temp_avg, precip_mm, solar_mj, gdd, soil_ph, soil_oc | 真实气象/土壤 |
| `crop_variety` | id, name, category, cycle_days, gdd_required, grade_rules_json, point_rules_json | 品种参数 = 可复制性的载体 |
| `supply_sku` | id, name, category, spec, origin_region, base_price, grade_std, shelf_life_days, cold_chain | 众得园供给库 |
| `listing` | id, farm_id, batch_id, supply_sku_id, title, price, stock, status | 上架商品 |
| `content_asset` | id, listing_id, type, body_json, slot_refs_json, ai_trace_id, status | 文案与内容 |
| `trace_code` | code, batch_id, qc_ids_json, fulfillment_id, verify_count | 溯源码 |
| `order` | id, listing_id, qty, amount, status, created_at, promised_at | 订单 |
| `fulfillment` | id, order_id, warehouse, pick_at, ship_at, carrier, arrive_at, delay_reason | 履约 |
| `qc_event` | id, batch_id, order_id, type, item, value, std, grade, conclusion | 品控与售后 |
| `task` | id, farmer_id, biz_date, type, priority, status, reason_json | 每日任务清单（确定性排序，AI 只解释） |
| `decision_log` | id, trace_id, actor, intent, inputs_json, outputs_json, model, prompt_hash, validation | AI 与规则的决策留痕，支持回放 |

**`trace_code` 不用独立表也可用视图生成，但演示「扫码下钻」时独立表更好查。**

---

## 六、API 契约（按五步分组）

| 组 | 端点 | 用途 |
|---|---|---|
| 1 建档 | `POST /api/farms/parse` | 一句话 → 档案草稿（AI-A1，带 schema 校验） |
| | `POST /api/farms` / `GET /api/farms/{id}` | 落库 / 查询 |
| 2 模板站 | `GET /api/templates` | 模板列表（含区块定义） |
| | `POST /api/sites/compose` / `PUT /api/sites/{id}/blocks` | 组装 / 开关区块 |
| 3 上架 | `GET /api/supply-skus?farm_id=` | 按农场作物匹配供给库 |
| | `POST /api/listings/batch` | 批量生成（AI-A2/A3 + 白名单校验） |
| | `POST /api/listings/{id}/publish` | 上架 |
| 4 起号 | `POST /api/content/packs` | 一周内容包（AI-A4） |
| 5 履约 | `GET /api/ops/board` | 履约看板 |
| | `POST /api/ops/qc/inspect` | 品控分级（确定性） |
| | `POST /api/ops/after-sales/{id}/diagnose` | 售后归因（确定性 + AI-A5 解释） |
| | `GET /api/trace/{code}` | 溯源下钻（公开页） |
| 通用 | `GET /api/tasks/daily` | 每日任务清单（确定性排序 + AI 解释） |
| | `GET /api/logs/{trace_id}` | 决策日志回放 |

**契约纪律：先写 `docs/api-contract.md`，前后端并行开发以它为准，任何字段变更先改契约。**

---

## 七、五步的端到端数据流

### 步 1 建档（薄）

```
输入自由文本/表单
 → AI-A1 抽取 {作物, 面积, 村, 采收期}  ← schema 校验，缺字段回问用户
 → 地址标准化(region) → 取气象(plot 经纬度) → 算积温 gdd
 → 生成 farm + plot + batch(草稿)
 → 输出：农场空间 URL
```

### 步 2 模板站（点通）

```
选模板 → 区块开关( hero/地块/批次/溯源/联系 )
 → 区块内容由 farm/plot/batch 自动填充
 → 生成静态页快照（断网可看）
```

### 步 3 上架（深，主打）

```
选 20 个 supply_sku
 → 按 batch 匹配可用事实 → 槽位表 {积温, 光照, pH, 糖度, 采收期, 等级, 产地}
 → 规则模板筛选可用卖点句 → LLM 组织语言 → 白名单校验 → 通过才入 content_asset
 → 生成 listing（价格 = 供给库基准价 × 等级系数 × 渠道系数）
 → 批量上架
```

### 步 4 起号（点通）

```
读 farm/batch/listing → 节气日历 → 选 7 天选题
 → AI-A4 生成脚本/朋友圈/话术 → 人工可编辑后入库
```

### 步 5 履约品控（深，主打）

```
订单 → 匹配最近仓 → 承诺时效(来自履约分布) → 分拣
 → 品控检测 → 分级(规则表) → 生成 trace_code
 → 发货/签收 → 异常(延迟/客诉) → 归因(确定性规则) → AI-A5 解释
```

---

## 八、AI 调用点清单（共 5 个，全部受限）

| 编号 | 位置 | 输入 | 输出 | 失败策略 | 可复现要求 |
|---|---|---|---|---|---|
| A1 | 建档 | 自由文本 | JSON 档案 | schema 不过 → 回问用户 | 记录输入与抽取结果 |
| A2 | 上架 | 槽位表 + 规则句 | 卖点文案 | 白名单不过 → 重试 1 次 → 不出文案 | 同槽位 + 同温度 = 同文案 |
| A3 | 上架 | 槽位表 + 产地 | 产地故事 | 同上 | 同上 |
| A4 | 起号 | 农场画像 + 节气 | 内容包 | 失败 → 只给模板框架 | 记录选题与生成 |
| A5 | 履约 | 确定性结论 | 自然语言解释 | 失败 → 只显示结构化结论 | 结论来自日志 |

**统一网关规则**：超时 15s、失败最多 1 次重试、每次调用落 `decision_log`（模型、prompt 哈希、槽位快照、输出、校验结果）。

**AI 不可用时的产品行为（严格版）**：显式提示「AI 能力不可用」并展示结构化结果，**不悄悄回退成模板文案冒充 AI**。

---

## 九、开发波次（W1–W7，与 P1–P6 对齐）

| 波次 | 时间 | 内容 | 独立验收判据 |
|---|---|---|---|
| W1 地基 | 11-20 ~ 11-21 | 仓库、配置、SQLite、16 张表、pydantic 模型、API 契约、CI（pytest + ruff） | 建库脚本跑通；契约测试通过；`run_all.py` 起得来空壳 |
| W2 数据 | 11-21 ~ 11-23 | 6 项数据实测接入 + 推算层 + 仿真层 + 数据字典回填 | D1–D6 有结果；一致性校验脚本通过 |
| W3 主干 | 11-23 ~ 11-27 | 5 条确定性链路 + 规则表 + 单测 | 同一快照重放结果一致；核心分支覆盖率 ≥ 80% |
| W4 前台 | 11-27 ~ 12-02 | 新农人 6 页 + 联调 | 建档→上架→看履约 8 分钟无断点 |
| W5 后台 | 12-02 ~ 12-05 | 众得园 4 页 + 同源验证 | 后台改规则，前台卖点即时变化 |
| W6 AI 层 | 12-05 ~ 12-07 | 网关 + 5 调用点 + 校验器 + 留痕 + 码道证据归档 | 5 个调用点各有成功/失败/超时演示；日志可回放 |
| W7 交付 | 12-07 ~ 12-11 | 一键启动、Docker、说明书、PPT、彩排 | 换机解压可跑；彩排 2 次 ≤ 10 分钟 |

**并行策略**：W4 前端可在 W3 契约冻结后先行 mock；W5 与 W6 可并行，但 W6 必须先于彩排完成。

---

## 十、质量保障

| 项 | 做法 |
|---|---|
| 单测 | 5 条链路纯函数单测；规则表快照测试 |
| 契约测试 | API schema 与前端 client 类型一致性 |
| 复算测试 | 固定 seed 重放，结果哈希一致 |
| 端到端 | 一条脚本从建档跑到签收 |
| 性能 | 20 SKU 批量生成 ≤ 30s（含 AI），履约看板首屏 ≤ 1.5s |
| 安全 | 密钥仅后端环境变量；手机号脱敏；地理坐标展示脱敏到村 |
| 断网 | 前端静态资源本地化；快照页不依赖后端 |

---

## 十一、交付物（路演赛要求）

| 要求 | 我们的产出 |
|---|---|
| 可运行作品 + 部署说明 | `scripts/run_all.py` 一键；`docs/deployment.md`；可选 Docker |
| 项目说明书 | 需求理解（对照表）/ 技术方案 / 功能清单 / 数据来源与真实性声明 |
| 路演 PPT | 12 页，见 `pitch-storyline.md` |
| 原创合规 | 数据集许可逐项登记（见 `data-map.md` 第四节） |
| 码道留痕 | 每波次归档 Prompt 记录 + 关键截图 + 排错过程 |

---

## 十二、风险登记册

| # | 风险 | 影响 | 触发信号 | 应对 |
|---|---|---|---|---|
| R1 | 真实数据源不可用/限流 | 数据即卖点失效 | W2 第 2 天仍无稳定取数 | 切离线快照 + 标注为「已采集示例」 |
| R2 | AI 生成含未授权数字 | 答辩致命 | 校验器拦截率 > 30% | 提高槽位覆盖 + 缩短句长 |
| R3 | 双边 10 页做不完 | 完成度崩 | W4 第 4 天前台 < 4 页 | 启动砍单顺序 |
| R4 | 现场网络/设备故障 | 演示中断 | 彩排出现 | 本地一键 + 录屏兜底 |
| R5 | 模板站被做成拖拽引擎 | 工期黑洞 | W4 出现自由布局需求 | 冻结为区块开关 |
| R6 | 码道证据补不齐 | 合规失分 | W6 结束仍缺模块记录 | 每日归档，不后补 |

---

## 十三、工程决策冻结记录（2026-11-19）

| # | 决策 | 结论 | 约束 |
|---|---|---|---|
| E1 | LLM 供应 | 华为云 ModelArts Studio（盘古 / DeepSeek） | 密钥仅后端环境变量；严格版，AI 不可用即显式报错，不回退模板冒充 |
| E2 | 前端 UI | Tailwind + 少量自研组件 | 两套应用共用设计变量；不引入组件库 |
| E3 | 演示部署 | 本地一键启动 + 云上地址，两者都要 | 本地为主，云上为备；两者共用同一份代码与数据 |
| E4 | 角色与登录 | 无登录，顶部切换「新农人 / 平台运营」 | 不做鉴权与多租户；接口不做用户隔离，但表结构保留 farmer_id |

**以上四项冻结，后续不再变更。**

### 补充风险（因 E1 产生）

ModelArts Studio 的连通性必须在 **W2** 做一次冒烟验证，不能拖到 W6。若 W2 发现凭证或模型不可用，立即切换到备选模型并留出额外 2 天。W6 才发现不可用，等于没有兜底时间。