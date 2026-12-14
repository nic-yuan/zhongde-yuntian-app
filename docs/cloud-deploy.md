# 公网部署（把产品变成可点链接）

> 目标：评委打开一个 URL 就能用完整产品（含后端与数据库），不是截图。
> 前置：项目已有 `Dockerfile`（python:3.11-slim + 后端 + 前端 dist + 数据），无需改动。

---

## 为什么不能直接放 GitHub Pages

Pages 只能托管静态文件。本项目跑的是 **FastAPI + SQLite + 前端 dist**，必须有进程。所以有三条路：

| 方案 | 需要什么 | 出链接时间 | URL 稳定性 |
|---|---|---|---|
| **A · Render / Railway（推荐）** | GitHub 账号（已有）+ 连仓库 | 约 5 分钟 | 固定 |
| **B · Cloudflare 命名隧道** | Cloudflare 账号 + 本机常开 | 3 分钟 | 固定，但依赖本机 |
| **C · 云服务器 ECS** | 一台服务器 | 30 分钟 | 固定 |

匿名隧道（`cloudflared --url`、localhost.run、pinggy）**不可用**：Cloudflare 对本机 IP 持续返回 429，另两家在非交互环境下不分配 URL；且随笔记本休眠即失效，不适合交付。

---

## 方案 A · Render（推荐，5 分钟）

1. 把本项目推到 GitHub（本地已是 git 仓库，`git remote add` 后 push）
2. Render → New → **Web Service** → 选该仓库
3. Render 自动识别 `Dockerfile`，直接 Deploy
4. 拿到 `https://<name>.onrender.com`

注意两点：

- **免费实例会休眠**：15 分钟无访问即挂起，首次打开约 30 秒唤醒。演示前先点一次预热。
- **数据库是容器内 SQLite**：每次重新部署会回到镜像里的种子库。演示够用；要持久化需挂 Disk（免费版不支持）。

环境变量（可选）：

| 变量 | 说明 |
|---|---|
| `ZY_ENV` | 已在 Dockerfile 设成 `prod` |
| `ZY_DB_PATH` | 默认 `data/app.db`，无需改 |
| `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL` | 配了才能用「AI 文案」；不配则严格报错（不是假装成功） |

---

## 方案 B · Cloudflare 命名隧道（3 分钟，需要本机常开）

```bash
cloudflared tunnel login                 # 浏览器授权一次
cloudflared tunnel create zy-demo
cloudflared tunnel route dns zy-demo demo.yourdomain.com
cloudflared tunnel run --url http://127.0.0.1:8000 zy-demo
```

有域名就能固定访问；没域名可跳过 `route dns`，用 `cloudflared tunnel info` 给的 `*.cfargotunnel.com`。

优点：本机数据实时；缺点：本机不关机才在线。

---

## 方案 C · 云服务器（30 分钟，最稳）

```bash
# 服务器上
git clone <repo> && cd <repo>
docker build -t zy .
docker run -d -p 80:8000 --name zy zy
```

再配 Nginx 反代 + 证书即可。适合评委多、访问量大的场合。

---

## 部署后必须验证的 5 项

```bash
BASE=https://<你的地址>

curl -s -o /dev/null -w "%{http_code}\n" $BASE/                    # 200
curl -s $BASE/api/health | head -c 200                              # db_ready=true, table_count=17
curl -s -X POST $BASE/api/compliance/check \
  -H "Content-Type: application/json" \
  -d '{"text":"全网最好吃的有机脐橙"}'                              # passed=false，三类违规
curl -s -o /dev/null -w "%{http_code}\n" $BASE/favicon.svg          # 200
curl -s $BASE/api/certificates                                      # []
```

五项都对，才算"公网可用"。

---

## 交付物清单

| 交付物 | 形态 | 地址 |
|---|---|---|
| **产品展示台** | 静态单文件站 | https://nic-yuan.github.io/zhongde-yuntian/ |
| **完整产品** | 容器 / 隧道 | 按上表选一条 |
| 需求对照表 | `docs/competition-plan.md` + 展示台第六节 | — |
| 演示脚本 | 三处高光拦截 | 见展示台第七节 |
