# 众得云田 · 新农人智营台

> 众得园「AI 新农人数字农场与农产品产销智能运营系统」
> 2026-12-12 现场路演

---

## 快速开始

```bash
pip install -r requirements.txt
python scripts/run_all.py
```

打开 http://127.0.0.1:8000/ ，右上角切换「新农人 / 平台运营」两种角色。

演示数据准备（首次运行）：

```bash
python scripts/fetch_weather.py
python scripts/seed_demo.py --reset
python scripts/smoke_api.py
```

---

## 这个项目是什么

让一个不会经营的人，10 分钟拥有一个专业、卖得出去、后台有平台兜底的农产品店铺。

| 步 | 能力 | 完成度 |
|---|---|---|
| 1 | 一键数字农场建档（零代码） | 通 |
| 2 | 模板化农场展示（模板 + 区块开关） | 通 |
| 3 | AI 农品智能包装上架（数据即卖点） | 深 |
| 4 | 新农人快速经营起号（七天内容包） | 通 |
| 5 | 产销履约托管（品控分级 + 溯源 + 归因） | 深 |

---

## 技术铁律

- **确定性主干不出现 LLM，AI 节点不出现数字。**
- 金额、等级、时效、产量全部由代码计算，可复算、可回放。
- AI 输出必须通过**数字白名单**：文案里每个数字与日期都要能在槽位表找到出处。
- 未配置 LLM 时显式报错，不偷偷回退模板冒充 AI。

---

## 验收状态

| 项 | 结果 |
|---|---|
| 单元测试 | 64 条通过 |
| 端到端冒烟 | 12 项全 PASS |
| 气象数据 | 1064 天（2023-01-01 ~ 2025-11-30，缺 1 天） |
| 生长期积温 | 3910.0 ℃ → 推算采收 2025-10-29 |
| 供给库 | 20 个 SKU |
| 前端构建 | 90 modules，dist 可直接由后端托管 |

---

## 文档索引

| 文档 | 内容 |
|---|---|
| [docs/product-analysis.md](docs/product-analysis.md) | 题目本质、痛点解构、产品定义、对象模型、需求-功能对照表 |
| [docs/engineering-plan.md](docs/engineering-plan.md) | 工程判断、技术选型、六层架构、16 表模型、W1–W7 波次 |
| [docs/api-contract.md](docs/api-contract.md) | 接口契约 v1 |
| [docs/data-map.md](docs/data-map.md) | 数据源实测、三层拼装、D4 降级说明 |
| [docs/roadmap.md](docs/roadmap.md) | 阶段计划与判据 |
| [docs/pitch-storyline.md](docs/pitch-storyline.md) | 12 分钟路演脚本、风险预案、答辩六问 |
| [docs/business-model.md](docs/business-model.md) | 收入模型、测算、复制路径 |
| [docs/project-manual.md](docs/project-manual.md) | 项目说明书（需求理解 / 技术方案 / 功能 / 数据声明） |
| [docs/deployment.md](docs/deployment.md) | 部署与演示前检查清单 |
| [docs/open-issues.md](docs/open-issues.md) | 待处理问题登记 |
| [docs/w1-report.md](docs/w1-report.md) | W1 复盘 |
| [docs/w2-report.md](docs/w2-report.md) | W2 复盘 |
| [docs/w3-report.md](docs/w3-report.md) | W3 复盘 |

---

## 目录

```
app/        后端：core / domain / ingestion / services / ai / api / repos
web/        前端：React + Vite + TS + Tailwind（dist 由后端托管）
data/       raw 原始数据 · seed 模板 · app.db 演示库
scripts/    fetch_weather / seed_demo / smoke_api / package / run_all
tests/      64 条单元与契约测试
docs/       方案与复盘文档
```

---

## 约定

- 文档与路径一律小写 kebab-case。
- 数据真实性三分法：`real / derived / simulated`，界面逐项标注。
- 不编造成效数字；不承诺完全替代人。