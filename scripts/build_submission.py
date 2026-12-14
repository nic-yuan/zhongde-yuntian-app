# -*- coding: utf-8 -*-
"""打包初赛提交材料。

产出目录：C:\\Work\\交付\\海客松-FDE-赛题07-袁文同-v1.0\\
  01-项目说明书.docx / .pdf
  02-路演PPT.pptx / .pdf
  03-部署与访问说明.md
  README-材料清单.txt
  海客松-FDE-赛题07-袁文同-v1.0.zip

说明书的 PDF 依赖本机 Word（COM）；缺失时跳过 PDF 并在清单里注明。
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANUAL_MD = ROOT / "docs" / "project-manual.md"
DECK = ROOT / "ppt" / "zhongde-yuntian-deck-v2.pptx"
OUT_DIR = Path(r"C:\Work\交付") / "海客松-FDE-赛题07-袁文同-v1.0"

AUTHOR = "袁文同"
PHONE = "18001067587"
EMAIL = "356830175@qq.com"
TOPIC = "7"
VERSION = "v1.0"


# ---------------------------------------------------------------- md -> docx

def _set_cjk_font(run, name: str = "微软雅黑") -> None:
    from docx.oxml.ns import qn

    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)


def _add_rich_text(paragraph, text: str) -> None:
    """处理 **加粗** 与 `代码`，其余按普通文本。"""
    pattern = re.compile(r"(\*\*.+?\*\*|`.+?`)")
    for piece in pattern.split(text):
        if not piece:
            continue
        if piece.startswith("**") and piece.endswith("**"):
            run = paragraph.add_run(piece[2:-2])
            run.bold = True
        elif piece.startswith("`") and piece.endswith("`"):
            run = paragraph.add_run(piece[1:-1])
            run.font.name = "Consolas"
        else:
            run = paragraph.add_run(piece)
        _set_cjk_font(run)


def _parse_table_row(line: str) -> list[str]:
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    return cells


def md_to_docx(md_path: Path, docx_path: Path) -> Path:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Pt, RGBColor

    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.size = Pt(10.5)
    _set_cjk_font(normal.element.rPr and doc.styles["Normal"].runs or None) if False else None

    lines = md_path.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.rstrip()

        # 代码块
        if line.strip().startswith("```"):
            i += 1
            block = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block.append(lines[i])
                i += 1
            i += 1
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Pt(12)
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(8)
            run = p.add_run("\n".join(block))
            run.font.name = "Consolas"
            run.font.size = Pt(9)
            continue

        # 表格
        if line.strip().startswith("|") and i + 1 < len(lines) and re.match(
            r"^\|[\s:\-|]+\|$", lines[i + 1].strip()
        ):
            header = _parse_table_row(line)
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(_parse_table_row(lines[i]))
                i += 1
            table = doc.add_table(rows=1, cols=len(header))
            table.style = "Light Grid Accent 1"
            for j, cell in enumerate(header):
                table.rows[0].cells[j].text = cell
                for paragraph in table.rows[0].cells[j].paragraphs:
                    for run in paragraph.runs:
                        run.bold = True
                        run.font.size = Pt(9.5)
                        _set_cjk_font(run)
            for row in rows:
                cells = table.add_row().cells
                for j in range(min(len(row), len(header))):
                    cells[j].text = row[j]
                    for paragraph in cells[j].paragraphs:
                        for run in paragraph.runs:
                            run.font.size = Pt(9.5)
                            _set_cjk_font(run)
            doc.add_paragraph()
            continue

        # 标题
        m = re.match(r"^(#{1,4})\s+(.*)$", line)
        if m:
            level = len(m.group(1))
            text = m.group(2).strip()
            heading = doc.add_heading(level=min(level, 4))
            run = heading.add_run(text)
            _set_cjk_font(run)
            run.font.color.rgb = RGBColor(0x1D, 0x6B, 0x4A)
            i += 1
            continue

        # 分隔线
        if line.strip() in ("---", "***"):
            i += 1
            continue

        # 引用
        if line.startswith(">"):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Pt(14)
            _add_rich_text(p, line.lstrip("> ").strip())
            for run in p.runs:
                run.italic = True
                run.font.color.rgb = RGBColor(0x5C, 0x55, 0x4C)
            i += 1
            continue

        # 列表
        m = re.match(r"^(\s*)[-*]\s+(.*)$", raw)
        if m:
            p = doc.add_paragraph(style="List Bullet")
            _add_rich_text(p, m.group(2).strip())
            i += 1
            continue

        # 有序列表
        m = re.match(r"^\s*\d+\.\s+(.*)$", raw)
        if m:
            p = doc.add_paragraph(style="List Number")
            _add_rich_text(p, m.group(1).strip())
            i += 1
            continue

        # 空行
        if not line.strip():
            i += 1
            continue

        # 普通段落
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(6)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        _add_rich_text(p, line.strip())
        i += 1

    docx_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(docx_path))
    return docx_path


# ---------------------------------------------------------------- PDF 转换

def docx_to_pdf(docx_path: Path) -> Path | None:
    pdf = docx_path.with_suffix(".pdf")
    try:
        import win32com.client  # type: ignore
    except ImportError:
        return _docx_to_pdf_powershell(docx_path, pdf)
    try:
        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False
        doc = word.Documents.Open(str(docx_path))
        doc.SaveAs(str(pdf), FileFormat=17)  # wdFormatPDF
        doc.Close()
        word.Quit()
        return pdf if pdf.exists() else None
    except Exception:
        return _docx_to_pdf_powershell(docx_path, pdf)


def _docx_to_pdf_powershell(docx_path: Path, pdf: Path) -> Path | None:
    script = (
        "$w = New-Object -ComObject Word.Application; $w.Visible = $false;"
        f"$d = $w.Documents.Open('{docx_path}', $false, $true);"
        f"$d.SaveAs('{pdf}', 17); $d.Close(); $w.Quit()"
    )
    result = subprocess.run(
        ["powershell", "-NoProfile", "-Command", script], capture_output=True, text=True
    )
    return pdf if pdf.exists() else None


def pptx_to_pdf(pptx_path: Path) -> Path | None:
    pdf = pptx_path.with_suffix(".pdf")
    script = (
        "$p = New-Object -ComObject PowerPoint.Application;"
        f"$pres = $p.Presentations.Open('{pptx_path}', $true, $false, $false);"
        f"$pres.SaveAs('{pdf}', 32); $pres.Close(); $p.Quit()"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", script], capture_output=True, text=True)
    return pdf if pdf.exists() else None


# ---------------------------------------------------------------- 部署说明

DEPLOY_MD = f"""# 部署与访问说明

> 作品：众得云田 · 新农人智营台　｜　赛题序号 {TOPIC}　｜　参赛人 {AUTHOR}　｜　版本 {VERSION}
> 联系：{PHONE}　{EMAIL}

## 一、公网访问（推荐，无需安装）

**地址：https://zhongde-yuntian.onrender.com**

| 事项 | 说明 |
|---|---|
| 运行形态 | Docker 容器 + 容器内 SQLite，已部署在 Render |
| 冷启动 | 免费实例 15 分钟无访问会休眠，**首次打开约 30 秒**，请提前预热 |
| 是否需要账号 | 不需要。打开即用，右上角切换「新农人 / 平台运营」 |
| 数据状态 | 每次重新部署重置为种子数据：1 个农场、4 个商品、3 条农事记录、1 张演示证书 |
| AI 能力 | 已配置 DeepSeek；未配置时会**显式报错**，不会假装成功 |

### 五分钟自查（复制即可）

```bash
B=https://zhongde-yuntian.onrender.com

curl -s $B/api/health
# 期望：{{"status":"ok","db_ready":true,"table_count":18,"llm_configured":true}}

curl -s -X POST $B/api/compliance/check -H "Content-Type: application/json" -d '{{"text":"全网最好吃的有机脐橙"}}'
# 期望：passed=false，命中 absolute / efficacy / qualification 三类

curl -s $B/api/trace/TR-DEMO0001
# 期望：含 qc_items（3 项检测）与 farm_logs（3 条农事记录）
```

## 二、本地运行

```bash
pip install -r requirements.txt
python scripts/run_all.py
# 打开 http://127.0.0.1:8000/
```

首次启动会自动建库并灌种子数据。

## 三、容器运行

```bash
docker build -t zy .
docker run -p 8000:8000 zy
```

`scripts/docker_start.py` 会在启动时判断：库为空则自动灌种子，再起服务。

## 四、现场演示路径（约 5 分钟）

1. 首页 → 右上角切换「新农人」
2. **我的农场** → 填 4 个字段 → 建档（自动出积温、采收日、估产）
3. **农事记录** → 选「打药」+ 写一句话 + 传一张照片 → 提交
4. **溯源查询** → 输入 `TR-DEMO0001` → 看到检测、物流、以及刚记的农事
5. **商品上架** → 查看任一商品 → 合规预检 + 四项确认
6. 让评委给一个违规词（如「有机」「最好」）→ **当场被拒并说明缺哪张证书**
7. 只勾一项确认就点上架 → 按钮为灰，提示四项确认未完成
8. 切到「平台运营」→ 供给库 / 品控台 / 履约调度

## 五、常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| 打开要等 30 秒 | 免费实例休眠 | 属正常，预热一次即可 |
| 上传照片失败 | 超过 5 MB 或不是图片 | 压缩后重传，支持 JPG/PNG/WebP |
| AI 文案报错 | 未配置或额度用尽 | 演示可只用规则文案，不影响其它功能 |
| 重新部署后数据变回种子 | 容器内 SQLite | 演示当天不要改代码 |
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for old in OUT_DIR.iterdir():
        if old.is_file():
            old.unlink()

    print("[*] 说明书 md → docx")
    docx = md_to_docx(MANUAL_MD, OUT_DIR / "01-项目说明书.docx")
    print("    %s (%.1f KB)" % (docx.name, docx.stat().st_size / 1024))

    print("[*] 说明书 docx → pdf")
    manual_pdf = docx_to_pdf(docx)
    print("    %s" % ("成功：" + manual_pdf.name if manual_pdf else "跳过（未检测到 Word）"))

    print("[*] 复制 PPT")
    pptx_dst = OUT_DIR / "02-路演PPT.pptx"
    shutil.copyfile(DECK, pptx_dst)
    print("    %s (%.1f KB)" % (pptx_dst.name, pptx_dst.stat().st_size / 1024))

    print("[*] PPT → pdf")
    deck_pdf = pptx_to_pdf(pptx_dst)
    print("    %s" % ("成功：" + deck_pdf.name if deck_pdf else "跳过"))

    print("[*] 写部署说明")
    (OUT_DIR / "03-部署与访问说明.md").write_text(DEPLOY_MD, encoding="utf-8")

    files = sorted(f for f in OUT_DIR.iterdir() if f.is_file())
    manifest = [
        "「海客松」FDE 应用场景开发赛 · 初赛提交材料",
        "",
        f"赛题序号：{TOPIC}",
        f"参赛人：{AUTHOR}",
        f"联系电话：{PHONE}",
        f"联系邮箱：{EMAIL}",
        f"版本号：{VERSION}",
        "材料日期：2026-12-14",
        "",
        "一、材料清单",
        *[f"  {name}" for name in [f.name for f in files]],
        "",
        "二、可运行作品",
        "  公网地址：https://zhongde-yuntian.onrender.com",
        "  访问方式：见《03-部署与访问说明》",
        "  代码仓库：https://github.com/nic-yuan/zhongde-yuntian-app",
        "",
        "三、说明",
        "  1. 免费实例冷启动约 30 秒，建议评审前先打开预热一次。",
        "  2. 使用到的开源组件与许可类型已在说明书第五章逐条标注。",
        "  3. 未完成的功能在说明书第三章如实标注，未写成完成。",
    ]
    (OUT_DIR / "README-材料清单.txt").write_text("\n".join(manifest), encoding="utf-8")

    zip_path = OUT_DIR.parent / (OUT_DIR.name + ".zip")
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for file in sorted(OUT_DIR.iterdir()):
            if file.is_file():
                zf.write(file, f"{OUT_DIR.name}/{file.name}")

    print("\n[✓] 打包完成")
    print("    目录：%s" % OUT_DIR)
    print("    压缩包：%s（%.1f MB）" % (zip_path, zip_path.stat().st_size / 1024 / 1024))
    for file in sorted(OUT_DIR.iterdir()):
        if file.is_file():
            print("      %-32s %8.1f KB" % (file.name, file.stat().st_size / 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main())
