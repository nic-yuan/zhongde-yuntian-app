# -*- coding: utf-8 -*-
"""生成路演 PPT（16 页，8 分钟陈述结构）。

设计：16:9，米白底 + 深绿主色 + 砖红强调，与产品界面同一套视觉语言。
结构按赛事评审顺序排：场景理解 → 解决方案 → 技术路径 → 交付 → 团队。

用法：
    python scripts/build_deck.py
    -> ppt/zhongde-yuntian-deck-v2.pptx
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "ppt" / "zhongde-yuntian-deck-v2.pptx"

# ---------------- 设计变量 ----------------
CREAM = RGBColor(0xFB, 0xF9, 0xF4)
INK = RGBColor(0x1A, 0x17, 0x14)
MUTED = RGBColor(0x5C, 0x55, 0x4C)
SUB = RGBColor(0x8C, 0x84, 0x78)
LEAF = RGBColor(0x1D, 0x6B, 0x4A)
BRICK = RGBColor(0x9A, 0x34, 0x12)
LINE = RGBColor(0xE3, 0xDC, 0xCF)
SOFT = RGBColor(0xF1, 0xED, 0xE4)

W, H = Inches(13.333), Inches(7.5)
MARGIN = Inches(0.95)
BODY_W = W - MARGIN * 2

FONT = "Microsoft YaHei"


def _tx(slide, left, top, width, height, text, *, size=14, color=INK, bold=False,
        font=FONT, align=PP_ALIGN.LEFT, spacing=1.0, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    lines = text.split("\n")
    for i, line in enumerate(lines):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align
        para.line_spacing = spacing
        run = para.add_run()
        run.text = line
        run.font.size = Pt(size)
        run.font.color.rgb = color
        run.font.bold = bold
        run.font.name = font
    return box


def _rule(slide, top, width=BODY_W, color=LINE, thick=Pt(1)):
    bar = slide.shapes.add_shape(1, MARGIN, top, width, Emu(int(thick)))
    bar.fill.solid()
    bar.fill.fore_color.rgb = color
    bar.line.fill.background()


def _bg(slide):
    rect = slide.shapes.add_shape(1, 0, 0, W, H)
    rect.fill.solid()
    rect.fill.fore_color.rgb = CREAM
    rect.line.fill.background()
    # 移到最底层
    sp = rect._element
    sp.getparent().remove(sp)
    slide.shapes._spTree.insert(2, sp)


def _page(slide, no: int, total: int = 16):
    _tx(slide, MARGIN, H - Inches(0.62), Inches(6), Inches(0.3),
        "众得云田 · 新农人智营台    ｜    「海客松」FDE 应用场景开发赛",
        size=9, color=SUB)
    _tx(slide, W - MARGIN - Inches(1), H - Inches(0.62), Inches(1), Inches(0.3),
        f"{no:02d} / {total}", size=9, color=SUB, align=PP_ALIGN.RIGHT)


def content(prs, kicker: str, title: str, bullets: list[str], *, note: str | None = None,
            no: int = 1, total: int = 16, big: str | None = None):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _bg(slide)
    _tx(slide, MARGIN, Inches(0.72), BODY_W, Inches(0.3), kicker, size=11, color=BRICK)
    _tx(slide, MARGIN, Inches(1.05), BODY_W, Inches(1.1), title, size=30, color=LEAF, spacing=1.12)
    _rule(slide, Inches(2.22))
    _tx(slide, MARGIN, Inches(2.55), Inches(7.9), Inches(3.9),
        "\n".join(f"· {b}" for b in bullets), size=14.5, color=MUTED, spacing=1.62)

    if big:
        _tx(slide, Inches(9.35), Inches(2.45), Inches(3.05), Inches(1.5), big,
            size=44, color=BRICK, bold=True, align=PP_ALIGN.CENTER)
    if note:
        _tx(slide, MARGIN, H - Inches(1.25), BODY_W, Inches(0.42), note,
            size=10.5, color=SUB)
    _page(slide, no, total)
    return slide


def kpi_strip(slide, items: list[tuple[str, str]], top=Inches(5.55)):
    """一行大数字证据。items = [(数字, 说明)]"""
    n = len(items)
    gap = Inches(0.18)
    cw = (BODY_W - gap * (n - 1)) / n
    for i, (value, label) in enumerate(items):
        left = MARGIN + (cw + gap) * i
        _tx(slide, left, top, cw, Inches(0.62), value, size=30, color=LEAF, bold=True)
        _tx(slide, left, top + Inches(0.66), cw, Inches(0.5), label, size=11, color=SUB, spacing=1.25)


def table_slide(prs, kicker, title, head, rows, *, no=1, total=16, note=None):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _bg(slide)
    _tx(slide, MARGIN, Inches(0.72), BODY_W, Inches(0.3), kicker, size=11, color=BRICK)
    _tx(slide, MARGIN, Inches(1.05), BODY_W, Inches(0.9), title, size=28, color=LEAF)
    _rule(slide, Inches(2.02))

    rows_n = len(rows) + 1
    shape = slide.shapes.add_table(rows_n, len(head), MARGIN, Inches(2.35), BODY_W,
                                   Inches(0.42) * rows_n)
    table = shape.table
    for j, h in enumerate(head):
        cell = table.cell(0, j)
        cell.text = h
        p = cell.text_frame.paragraphs[0]
        p.runs[0].font.size = Pt(11)
        p.runs[0].font.bold = True
        p.runs[0].font.color.rgb = MUTED
        p.runs[0].font.name = FONT
        cell.fill.solid()
        cell.fill.fore_color.rgb = SOFT
    for i, row in enumerate(rows, start=1):
        for j, value in enumerate(row):
            cell = table.cell(i, j)
            cell.text = str(value)
            p = cell.text_frame.paragraphs[0]
            p.runs[0].font.size = Pt(11)
            p.runs[0].font.color.rgb = INK
            p.runs[0].font.name = FONT
            cell.fill.solid()
            cell.fill.fore_color.rgb = CREAM
    if note:
        _tx(slide, MARGIN, H - Inches(1.2), BODY_W, Inches(0.4), note, size=10.5, color=SUB)
    _page(slide, no, total)
    return slide


def build() -> Path:
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H
    TOTAL = 17

    # ---------- 1 封面 ----------
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _bg(s)
    _tx(s, MARGIN, Inches(1.35), BODY_W, Inches(0.35),
        "「海客松」FDE 应用场景开发赛 ｜ FDE 应用场景赛道", size=12, color=BRICK)
    _tx(s, MARGIN, Inches(1.85), BODY_W, Inches(1.4),
        "众得云田 · 新农人智营台", size=44, color=LEAF, bold=True)
    _tx(s, MARGIN, Inches(3.15), Inches(9.4), Inches(1.1),
        "把一个不会经营的人，\n变成会卖货的新农人", size=24, color=MUTED, spacing=1.35)
    _rule(s, Inches(4.62))
    _tx(s, MARGIN, Inches(4.92), Inches(6.6), Inches(1.5),
        "命题方：众得园\n"
        "AI 新农人数字农场与农产品产销智能运营系统\n"
        "路演：2026 年 12 月 25–26 日 · 海口 Opiece OPC 社区",
        size=12, color=MUTED, spacing=1.5)
    _tx(s, MARGIN, Inches(6.32), BODY_W, Inches(0.34),
        "参赛人 袁文同　｜　赛题序号 7　｜　v1.0　｜　18001067587　｜　356830175@qq.com",
        size=10.5, color=MUTED)
    _tx(s, MARGIN, Inches(6.68), BODY_W, Inches(0.34),
        "可运行作品：https://zhongde-yuntian.onrender.com", size=11, color=BRICK)
    _page(s, 1, TOTAL)

    # ---------- 2 场景理解：一个人 ----------
    content(prs, "01 · 场景理解", "李响，32 岁，返乡两年，八亩柑橘",
            ["会种，不会卖：去年一斤 1.2 元，隔壁做电商的卖 6 元",
             "不知道自家货好在哪，写不出卖点",
             "不知道今天该干什么，也没有渠道",
             "买家不信他的货好，复购起不来"],
            note="这不是不努力，是中间三段全是专业活：建档、写商品、开店。",
            no=2, total=TOTAL)

    # ---------- 3 场景理解：平台能力 vs 农户 ----------
    slide = content(prs, "02 · 场景理解", "平台有能力，农户没有按钮",
                    ["众得园已有：基地数字化、田间监测、近百家合作社、上千 SKU、20 万单产销、品控售后",
                     "新农人拿不到：不会建档、不会写文案、不会开店、不敢接单",
                     "要做的不是农业版建站工具，是把平台能力做成每个新农人都能按的按钮",
                     "双边结构：新农人前台 + 众得园后台，同一份数据、同一套 API"],
                    no=3, total=TOTAL)
    kpi_strip(slide, [("40 → 4", "建档字段"), ("3 套", "店铺模板"),
                      ("7 天", "内容选题"), ("1 个", "溯源码管到底")])

    # ---------- 4 方案总览：九场景 ----------
    table_slide(prs, "03 · 解决方案",
                "五个环节，九个场景，逐个落地",
                ["环节", "场景", "我们的解法"],
                [["基地管理", "S1 建档 / S2 数字农场 / S3 溯源", "4 字段建档 · 农事记录拍照留痕 · 批次级溯源码"],
                 ["数字农场", "S4 模板商城", "3 套模板 + 5 个区块开关，不做拖拽引擎"],
                 ["内容宣传", "S5 AI 内容与上架 / S6 内容助手", "数字白名单 + 合规预检（无证书的资质说法直接拦）"],
                 ["产销对接", "S7 订单与对接", "订单流水与履约绑定（询价报价进行中）"],
                 ["品控履约", "S8 履约托管", "品控分级 · 规则时效 · 延误归因 · 售后判定"],
                 ["平台运营", "S9 运营后台", "供给库 · 品控台 · 调度 · 农场清单"]],
                note="每一行都能在可运行作品里点开验证；未完成的部分我们在说明书里如实标注。",
                no=4, total=TOTAL)

    # ---------- 5 建档 ----------
    slide = content(prs, "04 · 解决方案 · S1", "他不需要懂数据，只要会说话",
                    ["输入四个字段：农户名、农场名、面积、生长期起点",
                     "系统自己取气象、算积温、推采收期、估产量",
                     "真实气象 1064 天（2023-01 ~ 2025-11），积温 3910℃ → 采收 2025-10-29",
                     "数据不足就返回空，不外推、不猜"],
                    no=5, total=TOTAL)
    kpi_strip(slide, [("1064 天", "真实气象"), ("3910℃", "生长期积温"),
                      ("2025-10-29", "推算采收日"), ("8000 kg", "估产")])

    # ---------- 6 农事记录（新增） ----------
    slide = content(prs, "05 · 解决方案 · S2", "拍张照，说一句话",
                    ["六类农事：施肥 / 打药 / 灌溉 / 修剪 / 采收 / 其他",
                     "一句话写清用量配比，照片留证——农户点两下就记完",
                     "对外是一张会生长的名片，对内是一本能查的账",
                     "记录直接进溯源页：扫码的人能看到这块地做过什么"],
                    note="这条不是「能存文字」：有真实上传接口，照片落盘可访问，接口与页面都能验。",
                    no=6, total=TOTAL)
    kpi_strip(slide, [("3 条", "演示已录"), ("6 类", "农事类型"),
                      ("≤5 MB", "单张照片"), ("扫码即见", "进溯源")])

    # ---------- 7 上架 + 合规（核心） ----------
    table_slide(prs, "06 · 解决方案 · S5",
                "AI 会写，但更重要的是它会被拦",
                ["文案写法", "系统反应", "依据"],
                [["全网最好吃的有机脐橙", "拒绝：绝对化用语「最好」", "广告法，无证书可豁免"],
                 ["能降血压、增强免疫", "拒绝：功效宣称属医疗用语", "食品不得声称疗效"],
                 ["有机脐橙（无证书）", "拒绝：缺有机认证证书", "需求底线 3"],
                 ["有机脐橙（有有效证书）", "放行，并显示证书编号与有效期", "证书兜底"],
                 ["只勾「价格」就上架", "拒绝：四项人工确认未完成", "需求底线 2"]],
                note="价格 / 库存 / 资质宣称 / 检测结论四项必须人工逐项确认——AI 只能建议，不能代填。",
                no=7, total=TOTAL)

    # ---------- 8 溯源 ----------
    content(prs, "07 · 解决方案 · S3", "扫一下，看到这一箱的前半生",
            ["一个产品对应一个批次，一个批次生成一个溯源码",
             "扫码可见：批次、采收日、分级、三项检测、物流状态、农事记录",
             "只展示白名单字段，地块坐标与农户电话不外露",
             "溯源锚点是批次，不是订单——订单只是它的一次流转"],
            no=8, total=TOTAL)

    # ---------- 9 履约 ----------
    content(prs, "08 · 解决方案 · S8", "平台兜底的不是口号，是能查到底的链路",
            ["一笔订单：分拣 → 品控 → 发货 → 签收，每步有时间戳",
             "一次客诉：规则先归因（品质 / 物流 / 描述不符），AI 只翻译成人话",
             "只用规则时效，不编「准时率 98%」这类没有数据支撑的数字",
             "售后判定给出结论与证据，责任说得清"],
            no=9, total=TOTAL)

    # ---------- 10 技术路径：架构 ----------
    content(prs, "09 · 技术路径", "确定性主干 + 受限 AI",
            ["六层：交付 / 接口 / AI / 服务 / 领域 / 数据，依赖只能向下",
             "金额、等级、时效、产量全部由代码算，可复算、可回放",
             "AI 只做三件事：抽取、表达、解释；主干不接 LLM",
             "断网也能跑，现场不会翻车；AI 是增强，不是依赖"],
            no=10, total=TOTAL)

    # ---------- 11 数字白名单 ----------
    content(prs, "10 · 技术路径", "没有出处的数字，一句也不出",
            ["事实槽位（确定性）→ 规则筛句 → AI 组织语言 → 白名单校验",
             "日期必须精确命中；数字必须能在槽位表里找到",
             "不通过就重试一次，仍不通过则该商品不出文案",
             "未配置 AI 时显式报错，不偷偷回退模板冒充 AI"],
            note="线上实测：DeepSeek 生成 1.9 秒，六个数字全部来自槽位（3910 / 12.6 / 72 / 2.0% / 批次号 / 采收日）。",
            no=11, total=TOTAL)

    # ---------- 12 自进化（核心亮点） ----------
    slide = content(prs, "11 · 核心亮点", "合规规则会自己变准：跑批 → 挑错题 → 加规则 → 留出门控",
                    ["每轮从错题里提炼 1–2 条新规则，绝不整本重写（限幅）",
                     "门控只看没见过的留出题，不看它学过的题（防止自欺）",
                     "留出题分数不涨就自动撤回，并把该词记入拒绝缓冲，下轮不再提",
                     "实测：两轮收敛，留出集 64.3% → 85.7%，第二轮无新候选自动停"],
                    note="三条铁律由 8 条测试锁定：限幅 ≤2 条、门控只看 holdout、不涨必撤回。",
                    no=12, total=TOTAL)
    kpi_strip(slide, [("64.3% → 85.7%", "留出集准确率"), ("+21.4 pt", "一轮提升"),
                      ("2 轮", "收敛"), ("8 条", "铁律测试")])

    # ---------- 13 工程完成度 ----------
    slide = content(prs, "12 · 技术路径", "工程完成度：可跑、可测、可部署",
                    ["98 条自动化测试（含合规 16 条、自进化 8 条、农事记录 7 条、前端契约 3 条）",
                     "18 张数据表；容器启动自动灌种子，一次 docker run 就有完整演示数据",
                     "公网已部署并验收：首页、健康检查、合规拦截、溯源、AI 生成全部通过",
                     "前端 91 modules 构建通过，无 console 错误"],
                    no=16, total=TOTAL)
    kpi_strip(slide, [("98", "自动化测试"), ("18", "数据表"),
                      ("1.9s", "AI 生成"), ("11", "页面")])

    # ---------- 13 交付 / 访问 ----------
    table_slide(prs, "13 · 交付", "评委现在就能打开的产品",
                ["事项", "内容"],
                [["公网地址", "https://zhongde-yuntian.onrender.com"],
                 ["冷启动", "免费实例休眠后首次打开约 30 秒，请提前预热"],
                 ["账号", "无需登录，右上角切换「新农人 / 平台运营」"],
                 ["演示路径", "建档 → 农事记录 → 上架（合规拦截）→ 溯源"],
                 ["本地兜底", "pip install -r requirements.txt && python scripts/run_all.py"],
                 ["容器部署", "docker build -t zy . && docker run -p 8000:8000 zy"]],
                note="设备与网络由团队自备，因此准备了公网 + 本地 + 容器三条路径。",
                no=16, total=TOTAL)

    # ---------- 14 商业与复制 ----------
    content(prs, "14 · 可落地性", "不靠卖软件赚钱，靠复制供应链能力",
            ["收入：订阅 99–199 元/月 + 履约服务费 3%–5% + 品牌孵化包",
             "复制：作物模板 + 品类模板 + 品控规则包，换县只换参数",
             "护城河是甲方的供应链与履约网络，不是软件功能",
             "存量对照：20 万单/年，500 个新农人年增约 18 万单（测算假设，非承诺）"],
            no=16, total=TOTAL)

    # ---------- 15 团队 ----------
    content(prs, "15 · 团队", "参赛人",
            ["袁文同　｜　赛题序号 7　｜　版本 v1.0",
             "承担：需求定义、产品设计、后端工程（领域模型 / 确定性链路 / 合规引擎与自进化）",
             "承担：AI 工程（受限提示词 / 数字白名单）、前端实现、路演陈述",
             "电话 18001067587　｜　邮箱 356830175@qq.com"],
            note="材料与代码由参赛人独立完成；用到的开源组件与许可已在项目说明书第五章逐条标注。",
            no=16, total=TOTAL)

    # ---------- 16 结语 ----------
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _bg(s)
    _tx(s, MARGIN, Inches(1.9), BODY_W, Inches(0.35), "16 · 结语", size=11, color=BRICK)
    _tx(s, MARGIN, Inches(2.35), Inches(10.5), Inches(2.2),
        "把众得园已有的能力，\n做成每个新农人都能按的按钮", size=34, color=LEAF, bold=True, spacing=1.3)
    _rule(s, Inches(4.75))
    _tx(s, MARGIN, Inches(5.05), Inches(10.5), Inches(1.4),
        "现场可操作：建档 → 农事记录 → 上架 → 溯源\n"
        "断网可演示：后端托管静态产物，主干不依赖外部服务\n"
        "可以质疑的地方，我们写在说明书第九章：未完成的功能没有写成完成",
        size=13, color=MUTED, spacing=1.6)
    _page(s, 17, TOTAL)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT))
    return OUT


if __name__ == "__main__":
    path = build()
    print("[✓] 已生成 %s（%.1f KB）" % (path, path.stat().st_size / 1024))
