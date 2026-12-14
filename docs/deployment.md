# 部署说明

> 目标：换一台机器，解压后三条命令内看到界面；断网也能演示。

---

## 一、环境要求

| 项 | 版本 | 说明 |
|---|---|---|
| Python | 3.11+ | 运行后端与计算链路 |
| Node.js | 18+ | **仅在需要重新构建前端时使用**；交付包已带 `web/dist`，现场不必装 Node |

---

## 二、一键启动（推荐）

```bash
pip install -r requirements.txt
python scripts/run_all.py
```

打开：

- 界面：http://127.0.0.1:8000/
- 接口文档：http://127.0.0.1:8000/docs
- 健康检查：http://127.0.0.1:8000/api/health

首次运行若 `data/raw/weather_ganzhou.csv` 不存在，先执行：

```bash
python scripts/fetch_weather.py --city ganzhou --start 2023-01 --end 2025-11
python scripts/seed_demo.py --reset
```

---

## 三、数据准备顺序

```bash
# 1. 抓取真实气象（境外源不可用，走国内可达源）
python scripts/fetch_weather.py

# 2. 补抓缺失月份（可选，脚本自带重试）
python scripts/patch_weather.py --months 2023-06,2023-09

# 3. 生成演示数据（农场 / 供给库 / 品控 / 订单）
python scripts/seed_demo.py --reset

# 4. 接口冒烟（12 项）
python scripts/smoke_api.py
```

---

## 四、前端构建（可选）

```bash
cd web
npm install --registry=https://registry.npmmirror.com
npm run build
```

产物在 `web/dist`，后端启动时自动托管。修改前端后必须重新构建，否则界面还是旧版本。

---

## 五、Docker 部署（云上）

```bash
docker build -t zhongde-yuntian .
docker run -d -p 8000:8000 zhongde-yuntian
```

镜像内已包含 `web/dist` 与演示数据。若要把真实数据带进镜像，确保 `data/raw/weather_ganzhou.csv` 在构建上下文中（它被 `.gitignore` 忽略，但 Docker COPY 不受影响）。

---

## 六、环境变量

复制 `.env.example` 为 `.env`：

| 变量 | 用途 |
|---|---|
| `ZY_ENV` | 运行环境标识 |
| `ZY_DB_PATH` | SQLite 文件路径 |
| `ZY_LLM_BASE_URL` | ModelArts Studio endpoint（OpenAI 兼容） |
| `ZY_LLM_API_KEY` | 密钥，仅本机保存，禁止提交 |
| `ZY_LLM_MODEL` | 模型名 |
| `ZY_LLM_TIMEOUT_S` | 超时秒数，默认 15 |
| `ZY_LLM_MAX_RETRY` | 重试次数，默认 1 |

未配置 LLM 时：`/api/health` 返回 `llm_configured=false`，AI 文案请求会明确失败（`ai_not_available`），**不会**偷偷回退成模板文案。

---

## 七、演示前的检查清单

1. `python scripts/smoke_api.py` 全 PASS
2. 打开首页，角色切换「新农人 / 平台运营」都能渲染
3. 上架页默认 `规则文案`，生成 3 个商品成功
4. 溯源页查 `TR-DEMO0001` 有结果
5. 断网后刷新首页仍可打开（静态资源本地化）

---

## 八、常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| 首页 404 | 未构建前端 | `cd web && npm run build` |
| 建档报「缺少天气数据文件」 | 未抓取气象 | 运行 `scripts/fetch_weather.py` |
| 上架全部跳过「批次尚无品控等级」 | 未执行品控 | 先调 `/api/ops/qc/inspect` 或重跑 `seed_demo.py` |
| AI 文案全部跳过 `ai_not_available` | 未配置 `.env` | 配置凭证，或切到「规则文案」模式 |
| 端口占用 | 8000 被占 | `python scripts/run_all.py --port 8080` |