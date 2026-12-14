# release/ · 交付物

> 这里放的是**可直接提交/发送的材料**，不是源码。
> 源码在上一级目录（`app/`、`web/`、`scripts/`、`tests/`）。

## 内容

| 文件 | 说明 |
|---|---|
| `袁文同+18001067587+356830175@qq.com+07+1.0.zip` | **提交用压缩包**，按赛事命名规则「姓名+电话+邮箱+赛题序号+版本号」 |
| `材料/01-项目说明书.docx` | 可编辑版说明书（12 页、21 张表） |
| `材料/01-项目说明书.pdf` | 提交用 PDF |
| `材料/02-路演PPT.pptx` | 17 页路演 PPT（8 分钟陈述结构） |
| `材料/02-路演PPT.pdf` | 提交用 PDF |
| `材料/03-部署与访问说明.md` | 公网/本地/容器三条路径 + 5 分钟自查命令 |
| `材料/README-材料清单.txt` | 清单与联系方式 |

## 怎么重新生成

材料全部由脚本生成，**改完源文件重跑即可**，不要手工改这里的东西（会被覆盖）：

```powershell
cd C:\Work\Projects\众得云田-门店AI店长

# 1. 改内容：docs/project-manual.md（说明书）、scripts/build_deck.py（PPT 文案）
# 2. 重新生成 PPT
python scripts/build_deck.py
# 3. 重新打包（生成 docx、转 PDF、打 zip）
python scripts/build_submission.py
# 4. 把新包复制到本目录
```

> 注意：`build_submission.py` 默认输出到 `C:\Work\交付\`，复制过来时**保持赛事命名**。

## 为什么 release/ 不进 git

压缩包和 PDF 合计约 10 MB，每次改材料都会重新生成。提交进仓库会让仓库迅速膨胀（每版 +10 MB），所以 `.gitignore` 排除了本目录，只保留这份说明。

需要版本化时，把 zip 上传到 Releases（GitHub 的发布附件），而不是提交到代码历史里。

## 当前的公网地址

| 用途 | 地址 |
|---|---|
| 产品（可运行） | https://zhongde-yuntian.onrender.com |
| 展示台（静态） | https://nic-yuan.github.io/zhongde-yuntian/ |
| 代码仓库 | https://github.com/nic-yuan/zhongde-yuntian-app |

> 免费实例休眠后首次打开约 30 秒，评审前先预热一次。
