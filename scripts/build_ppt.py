"""生成 12 页路演 PPT（16:9）。

用法：python scripts/build_ppt.py
输出：ppt/zhongde-yuntian-deck.pptx
"""

from __future__ import annotations

import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "ppt" / "zhongde-yuntian-deck.pptx"

GREEN = RGBColor(0x2F, 0x6B, 0x4F)
AMBER = RGBColor(0xB8, 0x79, 0x1F)
INK = RGBColor(0x1B, 0x2B, 0x23)
GRAY = RGBColor(0x6B, 0x72, 0x6E)
PAPER = RGBColor(0xF6, 0xF4, 0xEC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT = "Microsoft YaHei"

SLIDES: list[dict] = [
    {
        "kicker": "众得云田 · 新农人智营台",
        "title": "把一个不会经营的人，\n变成会卖货的新农人",
        "bullets": ["命题方 众得园", "2026-12-12 路演", "AI 新农人数字农场与农产品产销智能运营系统"],
        "cover": True,
    },
    {
        "kicker": "01 · 一个人的问题",
        "title": "李响，32 岁，返乡两年，8 亩柑橘",
        "bullets": [
            "会种，不会卖：去年一斤 1.2 元，隔壁做电商的卖 6 元",
            "不知道自家货好在哪，写不出卖点",
            "不知道今天该干什么，也没有渠道",
            "买家不信他的货好，复购起不来",
        ],
        "foot": "这不是一个人的问题，是县域农业缺经营主体的问题。",
    },
    {
        "kicker": "02 · 平台已有 vs 农户拿不到",
        "title": "能力已经存在，缺的是按钮",
        "bullets": [
            "众得园已有：基地数字化、田间监测、近百家合作社、上千 SKU、20 万单产销、品控售后",
            "新农人拿不到：不会建档、不会写文案、不会开店、不敢接单",
            "产品要做的：把平台能力做成每个新农人都能按的按钮",
            "双边结构：新农人前台 + 众得园后台，同一份数据",
        ],
        "foot": "一端产好货缺经营，一端想经营不会数字化。",
    },
    {
        "kicker": "03 · 产品定义",
        "title": "10 分钟，拥有一个卖得出去的农产品店铺",
        "bullets": [
            "一键建档：四个字段 → 农场、地块、批次",
            "模板上线：3 套模板 + 区块开关，不做拖拽引擎",
            "数据即卖点：积温、糖度、果径、缺陷率，句句有出处",
            "经营起号：七天选题，节气与批次驱动",
            "履约托管：品控分级、规则时效、售后归因、扫码溯源",
        ],
        "foot": "五步闭环，不是一个软件，是一条从田间到订单的通路。",
    },
    {
        "kicker": "04 · 现场演示 · 建档",
        "title": "他不需要懂数据，只需要会说话",
        "bullets": [
            "输入四个字段，系统自己去取气象、算积温、推采收期",
            "真实气象 1064 天，生长期积温 3910℃",
            "推算采收日 2025-10-29，估产 8000 kg",
            "数据不足就返回空，不外推、不猜",
        ],
        "foot": "真实 · 推算 · 演示，三者在界面上逐项标注。",
    },
    {
        "kicker": "05 · 现场演示 · 批量上架",
        "title": "AI 写的每一句卖点，背后都有数据",
        "bullets": [
            "一次选 20 个 SKU，一键批量生成",
            "点开任意一条，能看到卖点对应的槽位与出处",
            "价格 = 供给价 × 等级系数 × 渠道系数",
            "文案不出数字，数字只从槽位里来",
        ],
        "foot": "这是它和通用文案工具最本质的区别。",
    },
    {
        "kicker": "06 · 技术亮点",
        "title": "数字白名单：没有出处的数字，一句也不出",
        "bullets": [
            "事实槽位 → 规则筛句 → AI 组织语言 → 白名单校验",
            "日期必须精确命中；数字必须能在槽位中找到",
            "不通过就重试一次，仍不通过则该商品不出文案",
            "未配置 AI 时显式报错，不偷偷回退模板冒充 AI",
        ],
        "foot": "确定性主干负责算，AI 只负责把结果说清楚。",
    },
    {
        "kicker": "07 · 现场演示 · 履约与溯源",
        "title": "平台兜底的不是口号，是能查到底的链路",
        "bullets": [
            "一笔订单：分拣 → 品控 → 发货 → 签收",
            "一次客诉：规则归因到物流，AI 只翻译成人话",
            "溯源只展示白名单字段：批次、采收日、分级、检测项、物流",
            "地块坐标与农户电话不外露",
        ],
        "foot": "归因从最上游找：质量 > 描述 > 物流 > 买家。",
    },
    {
        "kicker": "08 · 双边结构",
        "title": "前台 7 页，后台 4 页，同一套 API",
        "bullets": [
            "新农人：今日经营 / 我的农场 / 农场主页 / 商品上架 / 内容工坊 / 履约看板 / 溯源查询",
            "平台：供给库 / 品控台 / 履约调度 / 新农人",
            "后台改一条分级规则，前台卖点立刻变化",
            "不做两套系统、不做数据同步",
        ],
        "foot": "这是双边叙事最有说服力的一幕。",
    },
    {
        "kicker": "09 · 架构",
        "title": "确定性主干 + 受限 AI",
        "bullets": [
            "六层：交付 / 接口 / AI / 服务 / 领域 / 数据",
            "金额、等级、时效、产量全部由代码算，可复算可回放",
            "AI 只做三件事：抽取、表达、解释",
            "主干不接 LLM，断网也能跑，现场不会翻车",
        ],
        "foot": "16 张表、64 条测试、12 项端到端冒烟。",
    },
    {
        "kicker": "10 · 商业与复制",
        "title": "不靠卖软件赚钱，靠复制供应链能力分成",
        "bullets": [
            "收入：订阅 99–199 元/月 + 履约服务费 3%–5% + 品牌孵化包",
            "复制：作物模板 + 品类模板 + 品控规则包，换县只换参数",
            "存量对照：20 万单/年，500 个新农人年增约 18 万单（测算假设）",
            "护城河是甲方的供应链与履约网络，不是软件功能",
        ],
        "foot": "所有测算数字均标注为假设，不伪装成结果。",
    },
    {
        "kicker": "11 · 结语",
        "title": "把众得园已有的能力，\n做成每个新农人都能按的按钮",
        "bullets": ["现场可操作：建档 → 上架 → 履约 → 溯源", "断网可演示：静态资源本地化", "这就是今天想签的那份合作"],
        "cover": True,
    },
]


def add_text(slide, left, top, width, height, text, size, color, bold=False, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    frame = box.text_frame
    frame.word_wrap = True
    lines = text.split("\n")
    for index, line in enumerate(lines):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = align
        run = paragraph.add_run()
        run.text = line
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
        run.font.name = FONT
    return box


def build() -> Path:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    for index, item in enumerate(SLIDES, start=1):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        background = slide.background.fill
        background.solid()
        background.fore_color.rgb = WHITE if not item.get("cover") else PAPER

        if item.get("cover"):
            bar = slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(0.25), Inches(7.5))
            bar.fill.solid()
            bar.fill.fore_color.rgb = GREEN
            bar.line.fill.background()
            add_text(slide, 1.1, 1.5, 10.5, 0.5, item["kicker"], 16, AMBER, True)
            add_text(slide, 1.1, 2.1, 11, 2.4, item["title"], 40, GREEN, True)
            add_text(slide, 1.1, 5.2, 10, 1.4, "\n".join(item["bullets"]), 16, GRAY)
        else:
            add_text(slide, 0.9, 0.55, 10, 0.4, item["kicker"], 12, AMBER, True)
            add_text(slide, 0.9, 1.05, 11.6, 1.3, item["title"], 28, INK, True)

            y = 2.55
            for bullet in item["bullets"]:
                box = slide.shapes.add_textbox(Inches(0.9), Inches(y), Inches(11.4), Inches(0.62))
                frame = box.text_frame
                frame.word_wrap = True
                paragraph = frame.paragraphs[0]
                run = paragraph.add_run()
                run.text = f"· {bullet}"
                run.font.size = Pt(16)
                run.font.color.rgb = INK
                run.font.name = FONT
                y += 0.72

            if item.get("foot"):
                line = slide.shapes.add_shape(1, Inches(0.9), Inches(6.35), Inches(11.4), Inches(0.015))
                line.fill.solid()
                line.fill.fore_color.rgb = GREEN
                line.line.fill.background()
                add_text(slide, 0.9, 6.5, 11.4, 0.5, item["foot"], 12, GRAY)

        add_text(slide, 11.9, 6.95, 0.9, 0.35, f"{index:02d}", 11, GRAY, align=PP_ALIGN.RIGHT)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT))
    return OUT


if __name__ == "__main__":
    path = build()
    print(f"[ok] {path} ({path.stat().st_size} bytes)")
    sys.exit(0)