# 生成中文课程设计报告。
# 正文结合项目实现、测试和截图。
# 预设页码、表头与插图题注，
# 便于打印或导出为 PDF。

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
IMAGES = DOCS / "images"
OUTPUT = DOCS / "设计报告.docx"

BODY_FONT = "宋体"
HEADING_FONT = "Microsoft YaHei"
LATIN_FONT = "Times New Roman"
ACCENT = RGBColor(0x17, 0x43, 0x72)
ACCENT_2 = RGBColor(0x0F, 0x6E, 0x8A)
GRAY = RGBColor(0x59, 0x67, 0x7A)


def set_east_asia(style, east_asia: str) -> None:
    rfonts = style.element.get_or_add_rPr().rFonts
    rfonts.set(qn("w:eastAsia"), east_asia)
    # 避免 LibreOffice 的主题字体覆盖手动指定的字体。
    for attr in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        key = qn("w:" + attr)
        if key in rfonts.attrib:
            del rfonts.attrib[key]


def set_run_east_asia(run, east_asia: str) -> None:
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.rFonts
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), east_asia)


def set_paragraph_border(paragraph, color: str, size: int = 10, side: str = "bottom") -> None:
    ppr = paragraph._p.get_or_add_pPr()
    pbdr = ppr.find(qn("w:pBdr"))
    if pbdr is None:
        pbdr = OxmlElement("w:pBdr")
        ppr.append(pbdr)
    border = OxmlElement(f"w:{side}")
    border.set(qn("w:val"), "single")
    border.set(qn("w:sz"), str(size))
    border.set(qn("w:space"), "4")
    border.set(qn("w:color"), color)
    pbdr.append(border)


def set_paragraph_shading(paragraph, fill: str) -> None:
    ppr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    ppr.append(shd)


def set_cell_shading(cell, fill: str) -> None:
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcpr.append(shd)


def set_repeat_table_header(row) -> None:
    trpr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    trpr.append(tbl_header)


def add_page_number(paragraph) -> None:
    def add_field_part(element) -> None:
        run = paragraph.add_run()
        run._r.append(element)

    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    add_field_part(begin)

    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = " PAGE "
    add_field_part(instruction)

    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    add_field_part(separate)

    result = OxmlElement("w:t")
    result.text = "1"
    add_field_part(result)

    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    add_field_part(end)


def main() -> None:
    doc = Document()
    doc.core_properties.title = "单机版坦克大战游戏设计与实现"
    doc.core_properties.subject = "C++程序设计实践 课程设计报告（课题5）"
    doc.core_properties.author = "TankWar 课程设计项目组"
    doc.core_properties.keywords = "C++; Win32; GDI+; 坦克大战; A*; 碰撞检测"
    doc.core_properties.comments = "根据课程设计总体说明及课题5要求整理。"

    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.2)
    section.right_margin = Cm(2.2)
    section.header_distance = Cm(1.3)
    section.footer_distance = Cm(1.2)
    section.different_first_page_header_footer = True

    # ------------------------------------------------------------------
    # 文档样式
    # ------------------------------------------------------------------
    normal = doc.styles["Normal"]
    normal.font.name = LATIN_FONT
    normal.font.size = Pt(11.5)
    normal.font.color.rgb = RGBColor(0x1B, 0x1F, 0x27)
    set_east_asia(normal, BODY_FONT)
    normal.paragraph_format.line_spacing = 1.25
    normal.paragraph_format.space_after = Pt(0)

    body = doc.styles.add_style("ReportBody", WD_STYLE_TYPE.PARAGRAPH)
    body.base_style = normal
    body.font.name = LATIN_FONT
    body.font.size = Pt(12)
    set_east_asia(body, BODY_FONT)
    body.paragraph_format.line_spacing = 1.5
    body.paragraph_format.space_after = Pt(2)
    body.paragraph_format.first_line_indent = Pt(24)
    body.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    for name, size, color, before, after in [
        ("Heading 1", 16, ACCENT, 16, 8),
        ("Heading 2", 14, ACCENT, 12, 5),
        ("Heading 3", 12, ACCENT_2, 8, 3),
    ]:
        style = doc.styles[name]
        style.font.name = "Arial"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = color
        set_east_asia(style, HEADING_FONT)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.first_line_indent = None

    caption = doc.styles.add_style("ReportCaption", WD_STYLE_TYPE.PARAGRAPH)
    caption.base_style = normal
    caption.font.size = Pt(9.5)
    caption.font.color.rgb = GRAY
    caption.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.paragraph_format.space_before = Pt(2)
    caption.paragraph_format.space_after = Pt(5)
    caption.paragraph_format.line_spacing = 1.0
    caption.paragraph_format.first_line_indent = None

    table_caption = doc.styles.add_style("TableCaption", WD_STYLE_TYPE.PARAGRAPH)
    table_caption.base_style = normal
    table_caption.font.size = Pt(9.5)
    table_caption.font.bold = True
    table_caption.font.color.rgb = GRAY
    table_caption.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    table_caption.paragraph_format.space_before = Pt(6)
    table_caption.paragraph_format.space_after = Pt(3)
    table_caption.paragraph_format.keep_with_next = True
    table_caption.paragraph_format.first_line_indent = None

    note_style = doc.styles.add_style("ReportNote", WD_STYLE_TYPE.PARAGRAPH)
    note_style.base_style = normal
    note_style.font.size = Pt(9.5)
    note_style.font.color.rgb = GRAY
    note_style.paragraph_format.line_spacing = 1.0
    note_style.paragraph_format.first_line_indent = None
    note_style.paragraph_format.space_before = Pt(2)
    note_style.paragraph_format.space_after = Pt(4)

    code_style = doc.styles.add_style("ReportCode", WD_STYLE_TYPE.PARAGRAPH)
    code_style.base_style = normal
    code_style.font.name = "Consolas"
    code_style.font.size = Pt(8.5)
    set_east_asia(code_style, "宋体")
    code_style.paragraph_format.line_spacing = 1.0
    code_style.paragraph_format.space_before = Pt(0)
    code_style.paragraph_format.space_after = Pt(0)
    code_style.paragraph_format.left_indent = Cm(0.3)
    code_style.paragraph_format.first_line_indent = None

    reference_style = doc.styles.add_style("ReportReference", WD_STYLE_TYPE.PARAGRAPH)
    reference_style.base_style = normal
    reference_style.font.size = Pt(10.5)
    reference_style.paragraph_format.line_spacing = 1.2
    reference_style.paragraph_format.left_indent = Cm(0.75)
    reference_style.paragraph_format.first_line_indent = Cm(-0.75)
    reference_style.paragraph_format.space_after = Pt(3)

    # ------------------------------------------------------------------
    # 封面以外的页眉和页脚
    # ------------------------------------------------------------------
    header_style = doc.styles["Header"]
    header_style.paragraph_format.tab_stops.clear_all()
    header_style.paragraph_format.tab_stops.add_tab_stop(Cm(16.6), WD_TAB_ALIGNMENT.RIGHT)
    header = section.header
    header.is_linked_to_previous = False
    hp = header.paragraphs[0]
    hp.text = ""
    hp.paragraph_format.tab_stops.clear_all()
    run = hp.add_run("C++程序设计实践  ·  课程设计报告")
    set_run_east_asia(run, BODY_FONT)
    run.font.size = Pt(9)
    run.font.color.rgb = GRAY
    run = hp.add_run("\t单机版坦克大战游戏设计与实现")
    set_run_east_asia(run, BODY_FONT)
    run.font.size = Pt(9)
    run.font.color.rgb = GRAY
    set_paragraph_border(hp, "A8B7C9", 6)

    footer = section.footer
    footer.is_linked_to_previous = False
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = fp.add_run("第 ")
    run.font.size = Pt(9)
    run.font.color.rgb = GRAY
    add_page_number(fp)
    run = fp.add_run(" 页")
    run.font.size = Pt(9)
    run.font.color.rgb = GRAY

    # 首页的页眉和页脚保持空白。
    section.first_page_header.is_linked_to_previous = False
    section.first_page_footer.is_linked_to_previous = False
    section.first_page_header.paragraphs[0].text = ""
    section.first_page_footer.paragraphs[0].text = ""

    # ------------------------------------------------------------------
    # 封面
    # ------------------------------------------------------------------
    def cover_paragraph(text: str, size: float, bold: bool = False,
                        color: RGBColor | None = None, before: float = 0,
                        after: float = 0) -> object:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.first_line_indent = None
        r = p.add_run(text)
        r.font.name = LATIN_FONT
        r.font.size = Pt(size)
        r.bold = bold
        if color:
            r.font.color.rgb = color
        set_run_east_asia(r, BODY_FONT)
        return p

    icon_para = doc.add_paragraph()
    icon_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    icon_para.paragraph_format.space_before = Pt(0)
    icon_para.paragraph_format.space_after = Pt(10)
    icon_para.add_run().add_picture(str(ROOT / "assets" / "app_icon.png"), width=Cm(2.2))

    cover_paragraph("C++ PROGRAMMING PRACTICE  /  COURSE PROJECT", 10.5, True, RGBColor(0x65, 0x7B, 0x96), 0, 8)
    cover_paragraph("C++程序设计实践", 20, True, ACCENT, 0, 2)
    cover_paragraph("课程设计报告", 28, True, RGBColor(0x18, 0x2B, 0x45), 0, 10)

    line = doc.add_paragraph()
    line.alignment = WD_ALIGN_PARAGRAPH.CENTER
    line.paragraph_format.space_before = Pt(0)
    line.paragraph_format.space_after = Pt(26)
    set_paragraph_border(line, "D9A441", 16)

    cover_paragraph("单机版坦克大战游戏设计与实现", 30, True, RGBColor(0x1A, 0x2E, 0x4B), 0, 6)
    cover_paragraph("课  题  5", 16, True, RGBColor(0xB9, 0x7A, 0x18), 0, 30)

    for label in ["姓    名", "学    号", "班    级", "指导教师"]:
        cover_paragraph(f"{label}：____________________", 13, False, RGBColor(0x1C, 0x2B, 0x3E), 0, 5)

    cover_paragraph("2026 年 12 月", 14, False, RGBColor(0x3A, 0x49, 0x5D), 44, 0)
    doc.add_page_break()

    # ------------------------------------------------------------------
    # 正文排版辅助函数
    # ------------------------------------------------------------------
    def para(text: str) -> None:
        doc.add_paragraph(text, style="ReportBody")

    def bullet(text: str) -> None:
        p = doc.add_paragraph(text, style="ReportBody")
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.left_indent = Cm(0.74)
        p.paragraph_format.first_line_indent = Cm(-0.74) if False else None
        # 行首用间隔号标记列表项，并让换行后的正文对齐。
        p.paragraph_format.left_indent = Cm(0.0)

    def note(text: str) -> None:
        doc.add_paragraph(text, style="ReportNote")

    def add_figure(filename: str, caption_text: str, width_cm: float) -> None:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(5)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.first_line_indent = None
        p.add_run().add_picture(str(IMAGES / filename), width=Cm(width_cm))
        doc.add_paragraph(caption_text, style="ReportCaption")

    def add_table(caption_text: str, headers: list[str], rows: list[list[str]],
                  widths: list[float], center_body: bool = False, font_size: float = 9.0) -> None:
        doc.add_paragraph(caption_text, style="TableCaption")
        table = doc.add_table(rows=1 + len(rows), cols=len(headers))
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        for col, width in enumerate(widths):
            table.columns[col].width = Cm(width)
        set_repeat_table_header(table.rows[0])
        for r_idx, values in enumerate([headers] + rows):
            row = table.rows[r_idx]
            for c_idx, value in enumerate(values):
                cell = row.cells[c_idx]
                cell.width = Cm(widths[c_idx])
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                cell.text = ""
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (r_idx == 0 or center_body) else WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_before = Pt(2)
                p.paragraph_format.space_after = Pt(2)
                p.paragraph_format.line_spacing = 1.05
                p.paragraph_format.first_line_indent = None
                run = p.add_run(str(value))
                run.font.size = Pt(font_size)
                run.font.name = LATIN_FONT
                set_run_east_asia(run, BODY_FONT)
                if r_idx == 0:
                    run.bold = True
                    run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                    set_cell_shading(cell, "1F3F68")
                elif (r_idx % 2) == 0:
                    set_cell_shading(cell, "F4F7FB")
        spacer = doc.add_paragraph("", style="ReportNote")
        spacer.paragraph_format.space_after = Pt(1)

    def code_block(lines: list[str]) -> None:
        for index, line in enumerate(lines):
            p = doc.add_paragraph(line if line else " ", style="ReportCode")
            set_paragraph_shading(p, "F1F4F9")
            set_paragraph_border(p, "3D78A8", 18, "left")
            if index + 1 < len(lines):
                p.paragraph_format.keep_with_next = True
        spacer = doc.add_paragraph("", style="ReportNote")
        spacer.paragraph_format.space_after = Pt(2)

    # ------------------------------------------------------------------
    # 摘要
    # ------------------------------------------------------------------
    doc.add_heading("摘  要", level=1)
    para(
        "本课题在 Windows 平台下使用 C++17 与 Win32 API 设计并实现了一款可独立运行的单机版坦克大战游戏。"
        "游戏提供人机对战和同屏双人对战两种模式，每一局都会随机生成 35×24 的迷宫（通道与门宽至少 2 格），"
        "并把双方坦克放置在相互没有直线视线的位置。游戏循环负责键盘输入、鼠标模式选择、坦克逐格移动、连续射击、子弹撞墙反弹、"
        "子弹与坦克及墙体的碰撞检测以及胜负判定；电脑坦克使用 A* 算法寻找最短路径，并结合直线视线判断和"
        "反应延迟自动射击。双方拥有可配置生命值，并可按住防御键在正面 1/5 格内减半伤害；在按下后的"
        "精准窗口内还能免除伤害并反弹子弹，电脑也会按可调概率使用这两种防御；方向键支持点按只转向、长按或按当前同向键才移动。界面采用 GDI+ 绘制棋盘、坦克、子弹、粒子和面板，使用 GDI 文本与 Bitmap 位图呈现"
        "窗口画面，同时提供键位重绑、最小开火间隔、坦克最大生命值、子弹可反弹次数、AI 路径显示、暂停、结算和帧率显示等功能。"
        "工程包含 10 个源文件、自动测试入口、离线截图入口和 GUI 快速验证脚本。最终构建的 63 项自动检查全部"
        "通过，8 场自动对局均正常结束，实际运行帧率约为 52～58 FPS。"
    )
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = None
    p.paragraph_format.space_before = Pt(8)
    r = p.add_run("关键词：")
    r.bold = True
    r.font.size = Pt(11.5)
    set_run_east_asia(r, BODY_FONT)
    r = p.add_run("坦克大战；C++；Win32；GDI+；A*；碰撞检测")
    r.font.size = Pt(11.5)
    set_run_east_asia(r, BODY_FONT)
    doc.add_page_break()

    # ------------------------------------------------------------------
    # 第一章 课题概述
    # ------------------------------------------------------------------
    doc.add_heading("1  课题概述", level=1)
    doc.add_heading("1.1  课题背景", level=2)
    para(
        "“单机版坦克大战游戏设计与实现”是 C++ 程序设计实践的课题 5。课程总体说明要求作品运用面向对象、"
        "GDI 绘图、碰撞检测、自动寻路算法和键盘消息处理等技术，完成人机对战与双人对战两种模式，并达到"
        "界面美观、操作简单、运行稳定可靠等要求。课题设计说明进一步列出了随机游戏场景、帧率显示、坦克绘制、"
        "子弹、碰撞检测、电脑自动寻路、键鼠消息、双人对战以及游戏设置等功能。"
    )
    para(
        "与只完成基础移动和射击的示例不同，本课题把“可配置”和“可验证”作为同等重要的目标：将键盘映射、"
        "最小连续发射间隔、坦克最大生命值、子弹可反弹次数和 AI 路径显示做成可保存的设置；把迷宫生成、A*、碰撞、子弹反弹和"
        "对局规则拆成可以脱离窗口运行的模块，并内置自动测试。这样既方便现场演示，也便于定位问题。"
    )

    doc.add_heading("1.2  设计目标", level=2)
    for text in [
        "（1）实现两种完整对局：人机对战和双人同屏对战，玩家坦克被击毁后进入结算并可以重新开始。",
        "（2）每局随机生成 35×24 的连通迷宫，任意两面墙之间的通道宽度不小于 2 格；随机出生且双方没有初始直线视线，"
        "避免开局立即对射。",
        "（3）实现坦克逐格移动、连续发射、子弹撞墙反弹、反弹子弹可击中发射者等规则。",
        "（4）电脑坦克能够判断直线视线，在没有视线时按 A* 最短路径接近玩家并自动射击。",
        "（5）提供鼠标菜单、可重绑键位、最小开火间隔、最大生命值、子弹可反弹次数、AI 路径显示、暂停和帧率显示。",
        "（6）保证游戏可编译、可运行，并提供自动测试与录制截图的辅助入口。",
        "（7）实现可配置生命值、正面防御、精准防御反射、护盾/光效反馈，以及可调概率的 AI 防御能力。",
        "（8）把方向输入拆成转向与移动：点按只转向，长按或按当前朝向的同向键才开始移动。",
    ]:
        bullet(text)

    doc.add_heading("1.3  需求与实现对照", level=2)
    para(
        "表 1-1 将课程要求逐项映射到具体实现。表中“位置”一列给出源文件所在模块，便于现场答辩时定位代码。"
    )
    add_table(
        "表 1-1  课题需求与代码实现对照",
        ["需求", "本项目的实现", "位置"],
        [
            ["人机对战（M）", "Game 使用 A* 寻路，M 从菜单开始当前选中的模式；电脑按视线和延迟自动射击", "App / Game"],
            ["双人对战（M、Q）", "同屏键盘双人；菜单按 Q 可直接进入双人模式；双方独立读取键位", "App / Game"],
            ["随机场景", "35×24 棋盘划分为 11×7 个 2×2 房间与 2 格宽门，随机 DFS 连接；墙间距不小于 2 格；出生点相距较远且无初始视线", "Maze / Game"],
            ["帧率显示", "QueryPerformanceCounter 计时，0.4 s 窗口计算 FPS，显示在 HUD 中央", "App / Renderer"],
            ["坦克绘制", "GDI+ 矢量绘制履带、车体、炮塔、炮管和阵营标记；青绿 / 琥珀 / 红色区分三方", "Renderer"],
            ["子弹功能", "子弹列表、发射冷却、撞墙反射、子步防穿透、最大飞行时间与可调反弹次数", "Game / Collision"],
            ["碰撞检测", "坦克目标格合法性检查；子弹与墙用圆—矩形；子弹与坦克用圆—圆", "Game / Maze / Collision"],
            ["自动寻路", "A* 计算最短路径，直线视线成立时停止寻路并瞄准开火，可选显示路径", "Maze / Game"],
            ["键鼠消息", "WM_KEYDOWN / WM_LBUTTONDOWN 处理菜单和设置；GetAsyncKeyState 读取游戏中的持续按键", "App"],
            ["转向与移动（扩展）", "点按方向键只转向；长按 0.20 s 或按当前朝向的同向键才开始移动；释放后长按计时清零", "App / Game"],
            ["游戏设置", "支持两个玩家各 6 个键位、最大生命值、开火间隔、子弹可反弹次数（0～50）、精准窗口（0.05～0.5 s）与 AI 概率；按键捕获与冲突检查；写入 tankwar.cfg", "Settings / App"],
            ["生命与防御（扩展）", "默认 100 点生命（20～300 可调）；普通防御正面减伤 50% 并移除子弹；精准防御正面免伤、反弹子弹并计入反弹次数；AI 可按 70% 普通 / 20% 精准概率行动", "Game / Renderer"],
            ["界面与绘图", "GDI+ 图形、GDI 文本、GDI SetDIBitsToDevice 呈现；菜单、棋盘缓存与文字批处理", "Renderer / App"],
        ],
        widths=[3.6, 10.4, 2.6],
        font_size=8.8,
    )

    doc.add_heading("1.4  开发与运行环境", level=2)
    para(
        "开发语言为 C++17，窗口和消息使用 Win32 API，图形使用 GDI/GDI+，计时使用 winmm 的 timeBeginPeriod，"
        "标题栏深色效果使用 dwmapi。仓库同时提供 Visual Studio 2022 解决方案 TankWar.sln（Debug/Release x64）"
        "和 MinGW-w64 构建脚本 build/build_mingw.bat。最终交付的 bin/TankWar.exe 由 MinGW-w64 8.1.0 以静态"
        "运行库编译，目标机器不需要额外安装 g++ 运行库；Visual Studio 工程链接相同的源文件、资源和系统库。"
        "运行环境为 Windows 10/11 x64，窗口客户区为 1300×884 像素；菜单与设置页采用 1000×680 逻辑坐标，"
        "运行时统一放大 1.3 倍。"
    )

    # ------------------------------------------------------------------
    # 第二章 系统设计
    # ------------------------------------------------------------------
    doc.add_heading("2  系统总体设计", level=1)
    doc.add_heading("2.1  设计原则", level=2)
    para(
        "系统按照“窗口交互、对局规则、算法与数据”三个层次组织。窗口层只负责收集鼠标和键盘消息、维护当前"
        "界面阶段；规则层只在 InputState 的驱动下推进对局；算法层提供迷宫、路径和碰撞几何计算。这样的划分"
        "使 Game 不依赖 HWND 和设备上下文，自动测试可以直接构造 Game 并推进数万帧，而无需创建真实窗口。"
    )
    para(
        "渲染遵循“静态数据缓存、动态数据每帧绘制”的原则：菜单背景、游戏背景和棋盘墙体只需生成一次，"
        "每帧只重绘坦克、子弹、粒子和 HUD。文字使用较小的 GDI 字体缓存并在屏幕层统一提交，减少 GDI+ 与 "
        "GDI 之间的上下文切换。"
    )

    doc.add_heading("2.2  系统分层架构", level=2)
    para(
        "图 2-1 给出了系统的分层结构。App 持有 Game、Renderer、Settings 和窗口资源；游戏启动、每帧更新和"
        "输入事件都由 App 调度。Game 只读 Settings 并使用 Maze、Collision 等算法对象；Renderer 以 const 引用"
        "读取 Game 状态，不反向修改规则。运行平台 API 位于最底层，由 App 和 Renderer 直接调用。"
    )
    add_figure("report_architecture_light.png", "图 2-1  系统分层架构", 16.2)

    doc.add_heading("2.3  功能模块划分", level=2)
    para(
        "从用户可感知的功能出发，系统可以划分为四组模块（图 2-2）："
    )
    for text in [
        "（1）游戏流程：负责模式选择、随机地图、对局初始化和结算重开，是整个程序的业务主线。",
        "（2）对战与 AI：负责键盘移动、连续射击、碰撞与子弹反弹，以及电脑坦克的最短路、视线判断和自动射击。",
        "（3）界面与设置：负责动态菜单、键位重绑、参数调节、暂停与操作提示，并将设置保存到配置文件。",
        "（4）表现与质量：负责 GDI+ 绘制、FPS 显示、配置持久化和内置自动测试。",
    ]:
        bullet(text)
    add_figure("report_modules_light.png", "图 2-2  功能模块划分", 16.2)

    doc.add_heading("2.4  游戏主流程", level=2)
    para(
        "启动程序后进入主菜单，可以用鼠标单击模式卡片、用方向键切换，再按 M 开始当前选择；也可以用 Q "
        "直接进入双人对战。Game::Start 生成迷宫、选择出生点、设置生命与冷却，随后进入每帧循环。循环先采集"
        "玩家输入或计算电脑决策，再处理移动、开火、子弹反弹、碰撞和胜负判断；一旦任意一方生命归零，"
        "App 将界面切换到结算状态，按 R 或 Enter 再来一局，按 M 或 Esc 返回主菜单。"
    )
    add_figure("report_flow_light.png", "图 2-3  游戏主流程", 16.2)

    # ------------------------------------------------------------------
    # 第三章 数据与类
    # ------------------------------------------------------------------
    doc.add_heading("3  数据结构与类设计", level=1)
    doc.add_heading("3.1  核心结构体", level=2)
    para(
        "项目中的结构体都尽量保持“数据 + 少量辅助函数”的形式，方便渲染器直接读取，也方便自动测试断言。"
        "表 3-1 列出主要字段及其含义。"
    )
    add_table(
        "表 3-1  主要结构体与职责",
        ["名称", "关键字段", "职责"],
        [
            ["Settings", "up/down/left/right/fire/guard[2]、fireIntervalMs、maxHealth、maxBounces、parryWindowMs、aiGuardPercent、aiParryPercent、showAiPath", "保存键位、生命值、反弹次数、精准窗口、AI 概率和路径显示，可校验与持久化"],
            ["InputState", "up/down/left/right/fire/guard[2]", "把窗口层的按键状态转换成与平台无关的输入"],
            ["Tank", "pos、cell、targetCell、dir、hp、maxHp、guarding、guardParryTimer、guardFlash、parryFlash", "表示玩家或电脑坦克，保存移动、生命、防御与光效状态"],
            ["Bullet", "id、pos、velocity、owner、age、bounces、bounced、alive", "表示飞行中的子弹，id 用于 AI 对同一威胁只做一次判定"],
            ["Particle", "pos、velocity、life、size、color", "命中火花、爆炸烟尘等短生命周期效果"],
            ["GameResult", "finished、winner、seconds、shots[2]、hits[2]、guardBlocks[2]、perfectGuards[2]", "记录对局结果、命中和防御统计信息"],
        ],
        widths=[2.5, 8.0, 6.1],
        font_size=8.6,
    )
    para(
        "坦克的位置用棋盘局部坐标表示，cell 表示当前格，targetCell 表示正在移动到的目标格。Tank::pos 始终"
        "沿两个格心的连线变化，因此“坦克是否撞墙”可以自然转化为“目标格是否可通行”，同时避免了浮点位置"
        "在拐角处的穿插。Bullet::bounced 是关键的自伤规则标记：未反弹的子弹不能伤害发射者，反弹后才可以"
        "命中发射者。"
    )

    doc.add_heading("3.2  类关系", level=2)
    para(
        "图 3-1 展示了主要类的依赖关系。App 是组合根，负责创建和调度其他对象；Game 组合 Tank、Bullet、"
        "Particle 和 Maze，并在 Update 中调用碰撞与 AI 逻辑；Renderer 只读 Game；Settings 是配置数据对象，"
        "由 App 持有并传递给 Game；AutoPilot 只出现在测试和截图工具中，它使用与玩家相同的 InputState，"
        "因此自动对局会经过完整的游戏规则。"
    )
    add_figure("report_classes_light.png", "图 3-1  核心类与结构体关系", 16.3)

    doc.add_heading("3.3  泛型与模板的使用", level=2)
    para(
        "课题要求体现泛型编程。项目在 src/common/TemplateUtils.h 中实现了 Vec2T<T>、Matrix2D<T> 和 ClampValue<T> "
        "等模板：Vec2T 用于二维位置和速度，Matrix2D 用于迷宫墙格和 BFS 距离场，ClampValue 统一处理数值范围。"
        "模板让同一份代码同时服务 float、int 和 unsigned char 等类型，也避免了迷宫、路径和矩阵访问的重复"
        "实现。"
    )
    code_block([
        "template <typename T>",
        "inline T ClampValue(T value, T low, T high)",
        "{ return value < low ? low : (value > high ? high : value); }",
        "",
        "template <typename T>",
        "class Matrix2D {",
        "public:",
        "    Matrix2D(int width, int height, const T& fill = T());",
        "    T& At(int x, int y);",
        "    bool InBounds(int x, int y) const;",
        "private:",
        "    int width_, height_;",
        "    std::vector<T> data_;",
        "};",
    ])

    # ------------------------------------------------------------------
    # 第四章 核心算法
    # ------------------------------------------------------------------
    doc.add_heading("4  关键算法与功能实现", level=1)
    doc.add_heading("4.1  随机迷宫与出生点", level=2)
    para(
        "棋盘为 35 列 × 24 行，每个格子边长为 31 像素，整个棋盘大小为 1085×744。按“两面墙之间的间距不小于"
        " 2 格”的要求，Maze::Generate 把棋盘划分为 11×7 个 2×2 的房间：房间内部 4 格全部开放，水平或垂直"
        "相邻房间之间保留 1 格厚的墙；连接两个房间时打开宽 2 格的门。棋盘左、上、下边界各留 2 格厚墙，"
        "右边界留 1 格厚墙，使整体尺寸为 35×24。这样任意两个实心墙之间，在 x 或 y 方向上的可通行段都"
        "至少为 2 格，不会出现单格宽的夹缝。地图经历了 23×15（38 像素）、29×21（33 像素）到"
        " 35×24（31 像素）的两次放大，房间数从 28 增加到 54 再到 77，棋盘面积从 874×570 经"
        " 957×693 增加到 1085×744，窗口也同步放大到 1300×884。配合地图扩大，坦克碰撞半径从 13 像素"
        "降到 10 像素，绘制缩放从 1.2 降到 0.95，通道和房间留出更多机动空间。"
    )
    para(
        "房间图上的随机 DFS 保证连通：算法从随机房间出发，把栈顶房间的未访问邻居随机选一个，打开两房之间"
        "的 2 格门，再把新房间压栈；深度优先遍历结束后得到一棵覆盖全部房间的生成树。随后以 14% 的概率在"
        "相邻已连通房间之间再开一扇 2 格门形成环路，增加绕行和射击角度。每次额外开门都是完整的 2 格门，"
        "因此不会破坏最小墙距。Maze::HasWallGapAtLeast(2) 会检查每一行、每一列中被两面墙夹住的开放段长度，"
        "自动测试对 40 个随机种子验证该条件，并同时验证连通性和边界封闭性。"
    )
    para(
        "Maze::DistanceField 使用 BFS 从出生点得到到各开放格的最短格数，Game::Start 用它选择出生点："
        "第一辆坦克随机选择开放格；第二辆坦克优先选择距离至少 12 格、且与第一辆没有直线视线的格；若没有，"
        "则退回到距离最远的格。这样双方不会同时在同一条无遮挡通道上对射。"
    )

    doc.add_heading("4.2  A* 最短路径与电脑决策", level=2)
    para(
        "A* 搜索在 Maze::FindPath 中实现。开放集使用 std::priority_queue，节点按 f = g + h 排序，h 取"
        "曼哈顿距离；对于四邻域等代价网格，曼哈顿距离是可采纳的启发式，因此目标第一次出队时得到的就是最短"
        "路径。实现使用 g 数组记录起点到每格的最优已知代价，parent 数组记录前驱，最后从目标回溯到起点并"
        "反转。除起点外，项目还会在自动测试中把 A* 结果与 BFS 最短距离逐一比较，验证长度相等且每一步都"
        "合法。"
    )
    code_block([
        "auto heuristic = [goal](const Cell& c) {",
        "    return std::abs(c.col - goal.col) + std::abs(c.row - goal.row);",
        "};",
        "g[startIndex] = 0;",
        "open.push(AStarNode{heuristic(start), heuristic(start), start});",
        "",
        "while (!open.empty()) {",
        "    AStarNode node = open.top(); open.pop();",
        "    if (node.cell == goal) { found = true; break; }",
        "    for (const Cell& d : kDirections) {",
        "        int tentative = g[currentIndex] + 1;",
        "        if (tentative < g[nextIndex]) {",
        "            g[nextIndex] = tentative; parent[nextIndex] = currentIndex;",
        "            int h = heuristic(next); open.push({tentative + h, h, next});",
        "        }",
        "    }",
        "}",
    ])
    para(
        "电脑坦克的每帧决策比单纯寻路多了一层战术判断。若双方坦克当前在同一行或同一列且中间没有墙格，"
        "Game::UpdateAi 会让电脑直接把方向对准玩家并按冷却尝试开火；没有视线时，它才调用 FindPath 求"
        "电脑到玩家的最短路，并把路径保存在 aiPath 中，沿路径的下一格移动。每次到达格子中心后，下一帧会"
        "根据玩家新位置重新决策；如果下一格被另一辆坦克占用，则原地等待。电脑初始有 0.75 s 的延迟，"
        "之后每次开火后还会等待 kAiReactionSeconds = 0.38 s，形成比玩家更慢的反应节奏。设置中的"
        "“显示电脑 A* 路径”打开后，Renderer 会用青色虚线和节点圆点显示当前路径，便于观察寻路结果。"
    )

    doc.add_heading("4.3  碰撞检测与子弹反弹", level=2)
    para(
        "碰撞检测按对象类型分别实现（表 4-1）。坦克与墙、坦克与坦克的阻挡利用格子系统完成：坦克只能以"
        "当前格中心为起点移动到四邻域格，TryStartStep 会先检查目标格是否开放、是否已被另一辆坦克占据，"
        "从而避免穿透和重叠。子弹与墙使用圆形与轴对齐矩形的碰撞，在 Maze::CircleHitsWall 中先计算圆与墙格"
        "的最近点，再比较距离平方和半径平方；子弹与坦克则使用两个圆的圆心距与半径和。"
    )
    add_table(
        "表 4-1  碰撞对象与判定方式",
        ["对象对", "判定方式", "处理结果"],
        [
            ["坦克—墙", "当前格到目标格的合法性检查", "目标格不可通行时不移动，只更新朝向"],
            ["坦克—坦克", "目标格是否被另一辆坦克占用", "阻止进入，等待对方离开"],
            ["子弹—墙", "圆与矩形（AABB）最近点距离", "按碰撞轴取反速度分量，记录反弹"],
            ["子弹—坦克", "圆心距 ≤ 子弹半径 + 坦克半径", "扣除生命、生成火花，生命为 0 时击毁"],
        ],
        widths=[3.0, 6.6, 6.8],
        font_size=8.8,
    )
    para(
        "子弹速度较快，如果一帧只移动一次就可能穿过薄墙，因此 AdvanceBulletWithBounce 把一帧的位移拆成"
        "不超过 2.5 像素的子步，并分别在 x、y 方向尝试位置更新：某个方向的新圆与墙相交时，只反转该方向"
        "的速度分量。在拐角处两个方向同时相交时两个分量都会反转，从而实现“撞墙角反弹”的效果。"
        "子弹最长存在 14 s，可反弹次数由 Settings::maxBounces 控制：默认 28 次，界面可在 0～50 之间调节，"
        "每次反弹后由 Game::UpdateBullets 比较当前次数，超过上限即移除子弹；Game::TryFire 还限制场上同时"
        "存在的子弹不超过 64 发。"
    )
    para(
        "自伤规则由 BulletCanHurtTank 单独判断：如果子弹尚未反弹，发射者不会被自己的子弹击中；如果已经"
        "发生过至少一次反弹，则所有坦克都在可命中范围内。新子弹从坦克中心附近出发，初始会与发射者重叠，"
        "正是这条规则避免了“刚开火就自伤”，同时保留了“子弹反弹后打到自己的坦克”的戏剧性。"
    )
    code_block([
        "const float step = std::min(remaining, maxSubStep);",
        "if (std::fabs(velocity.x) > 1e-4f) {",
        "    Vec2f candidate(position.x + velocity.x * (step / speed), position.y);",
        "    if (maze.CircleHitsWall(candidate, radius)) hitX = true;",
        "    else position.x = candidate.x;",
        "}",
        "// y 方向同理；hitX / hitY 分别反转速度分量",
    ])

    doc.add_heading("4.4  生命值、防御与精准防御", level=2)
    para(
        "为了让对局有更长的容错时间，Tank 的生命值由 Settings::maxHealth 控制，默认 100，设置页可在"
        " 20～300 之间以 10 为步进调节；开始对局时双方坦克都取同一个最大生命值。子弹基础伤害定义为"
        " kBulletDamage = 10，因此普通中弹损失 10 点，普通防御成功后只损失 5 点，精准防御不损失生命。"
        "HUD 改为连续填充的生命条，并显示“生命 当前 / 最大”的数值。"
    )
    para(
        "每名玩家拥有独立的防御键（默认玩家一 E、玩家二 空格），设置页因此增加到 6 个键位。按下防御键的"
        "那一帧起，Tank::guardParryTimer 被设为 Settings::parryWindowMs / 1000，默认 0.2 s，设置范围"
        " 0.05～0.5 s；按住期间 Tank::guarding 为真。松开防御键结束防御，再次按下会重新打开精准窗口。"
    )
    para(
        "防御不是全向护盾。InGuardZone 以坦克朝向为局部前向，把子弹中心转换到局部坐标：前向距离位于"
        " [kTankRadius, kTankRadius + 0.2×kCell] 且侧向距离不超过 kTankRadius + kBulletRadius 时才算进入"
        "防御带。当前参数下防御带厚度约为 0.2×31 = 6.2 像素，只覆盖正面。UpdateBullets 还要求子弹速度"
        "指向坦克，防止已经反射出去的子弹被同一面盾再次判定。"
    )
    para(
        "子弹进入防御带时按计时器分支：若 guardParryTimer > 0，触发精准防御，不扣生命，反转子弹速度，"
        "设置 bounced = true 并令 bounces 加 1；反射后的子弹保留原 owner，因此仍然可以击中原来的发射者。"
        "若精准窗口已过，则触发普通防御，只扣 kBulletDamage / 2 = 5 点生命并移除子弹。该分支位于普通"
        "坦克碰撞判定之前，保证同一颗子弹不会先扣血再被防御。两种分支都会分别在 GameResult 中累计"
        " guardBlocks 与 perfectGuards，便于测试和统计。"
    )
    add_table(
        "表 4-2  普通防御与精准防御",
        ["状态", "触发条件", "伤害与子弹", "视觉反馈"],
        [
            ["普通防御", "按住防御，且已超过精准窗口", "减半（5 点）；命中后移除", "护盾圆弧与受击闪烁"],
            ["精准防御", "按下防御后的 0.2 s 窗口内（可调，≤0.5 s）", "0；反转速度并计一次反弹", "护盾 + 扩散光环 / 放射光效"],
        ],
        widths=[2.3, 5.5, 4.2, 3.8],
        font_size=8.7,
    )
    para(
        "电脑坦克也会使用防御。FindAiThreat 每帧筛选所有存活子弹（不限制 owner，包括 AI 自己的子弹经墙反弹"
        "或被玩家精准反射后返回的子弹），再要求其位于 AI 前方、速度指向 AI、按直线预测会进入防御带且在"
        " 2 s 内到达，并选择最接近的一颗。每颗子弹第一次成为威胁时只做一次"
        " 0～99 的随机判定：小于 aiParryPercent 时选择精准防御，否则小于 aiParryPercent + aiGuardPercent"
        " 时选择普通防御，否则不防御；也即先判定精准，未命中再判定普通，两项之和超过 100% 时普通判定只"
        "落在剩余区间。两项概率都可在 0～100% 之间分别调节，默认分别为 20% 与 70%。普通防御在预计到达前 0.8 s 才开始举盾，并关闭该次防御的"
        "精准窗口；精准防御则在剩余时间小于 0.85 倍精准窗口时才开始举盾，因此能在窗口内触发。"
    )
    para(
        "精准反射同样把 bounces 计入子弹的总反弹次数；如果加一后超过 Settings::maxBounces，子弹会按"
        "既有反弹上限规则立即失效。视觉上，Renderer::DrawGuardShield 用坦克朝向绘制正面的圆弧护盾，按动画时间呼吸；"
        "guardFlash 计时器存在时圆弧加粗，parryFlash 计时器存在时叠加扩散光环与放射光线。"
        "普通防御只有护盾动画，精准防御额外出现亮色光效。"
    )
    code_block([
        "if (tank.guarding && InGuardZone(tank.pos, tank.dir, bullet.pos, ...)) {",
        "    if (tank.guardParryTimer > 0.0f) {",
        "        bullet.velocity = -bullet.velocity; // 精准反弹，计入 bounces",
        "        bullet.bounced = true; ++bullet.bounces;",
        "    } else {",
        "        DamageTank(i, bullet.owner, kBulletDamage / 2);",
        "        bullet.alive = false; // 普通防御移除子弹",
        "    }",
        "}",
    ])

    doc.add_heading("4.5  键鼠输入与设置", level=2)
    para(
        "菜单和设置页面使用窗口消息：WM_KEYDOWN 处理 M、Q、Esc、R、Enter、方向键和数字键，WM_LBUTTONDOWN "
        "把客户区坐标映射到 UiLayout 中的按钮矩形；WM_MOUSEMOVE 更新当前鼠标位置，用于悬停高亮与手形光标。"
        "游戏中的持续移动和连续射击不能只依赖按键按下的瞬时消息，因此 App::ReadInput 在窗口处于前台时用 "
        "GetAsyncKeyState 读取每帧的按键状态，并填入 InputState。窗口失去焦点会自动暂停，防止松开按键后"
        "坦克仍在移动。"
    )
    para(
        "方向输入并不是“按下就移动”。Game 为每个玩家保存 directionHold_ 和 directionTurn_：当玩家按下一个"
        "与当前朝向不同的方向时，第一帧只修改 tank.dir，不调用 TryStartStep；同一按键持续至少"
        " kTurnMoveHoldSeconds = 0.20 s 后才开始移动。按下与当前朝向相同的方向键时不产生新的转向，直接"
        "调用 TryStartStep 立即移动；松开按键后长按计时与本次转向标记清零。若坦克正在移动，方向输入会先"
        "累计，但不会打断当前步进，到达格心后再按上述规则处理。这样轻点方向键只转向，不会顺带滑入下一格，"
        "长按或按当前同向键才会移动。"
    )
    para(
        "设置页面采用“点击按键框后再按新键”的交互。进入捕获状态后，下一次 WM_KEYDOWN 被 BindKey 接收；"
        "Esc 作为保留键不可绑定，同一玩家内部的重复键会被拒绝并保持捕获状态，其他玩家的键允许重复。"
        "修改后的设置立即写入 tankwar.cfg，下次启动时自动读取；Load 之后会调用 Validate 对键码、开火间隔、"
        "最大生命值、反弹次数、精准窗口和 AI 概率做范围校正。设置页为两个玩家各提供 6 个键位，并在下方"
        "排列六项数值控件：最大生命值、开火间隔、子弹可反弹次数、精准窗口、AI 普通防御率和 AI 精准防御率，"
        "另有 A* 路径开关。所有数值都有 − / + 按钮，修改后立即保存。菜单与设置画面原本按 1000×680 设计，"
        "现在统一通过 1.3 倍 UI 缩放绘制到 1300×884 的窗口；鼠标坐标在进入 UI 逻辑前除以该比例，确保点击"
        "区域与绘制内容一致。"
    )
    code_block([
        "input.up[p]    = (GetAsyncKeyState(settings.up[p])    & 0x8000) != 0;",
        "input.down[p]  = (GetAsyncKeyState(settings.down[p])  & 0x8000) != 0;",
        "input.left[p]  = (GetAsyncKeyState(settings.left[p])  & 0x8000) != 0;",
        "input.right[p] = (GetAsyncKeyState(settings.right[p]) & 0x8000) != 0;",
        "input.fire[p]  = (GetAsyncKeyState(settings.fire[p])  & 0x8000) != 0;",
        "input.guard[p] = (GetAsyncKeyState(settings.guard[p]) & 0x8000) != 0;",
    ])

    doc.add_heading("4.6  GDI/GDI+ 绘制与性能优化", level=2)
    para(
        "菜单、棋盘、坦克、子弹、粒子和面板使用 GDI+ 矢量 API 绘制，获得抗锯齿边缘和渐变效果。棋盘墙体"
        "和最底层背景属于静态内容，只在首次需要或换局时绘制到离屏 Bitmap 缓存中，之后每帧直接绘制。" 
        "每辆坦克都由履带、履带纹理、车体多边形、炮塔、炮管、舱盖和小型阵营标记组成；玩家一为青绿色，"
        "玩家二为琥珀色，电脑为红色，并在上方显示 P1 / P2 / AI 标签。受击时坦克叠加白色闪光，击毁后保留"
        "焦黑残骸并生成爆炸与烟雾粒子。"
    )
    para(
        "性能调优过程中发现，逐条文字调用 GDI+ Graphics::DrawString 会带来很大的栅格化开销，而逐次调用"
        " Graphics::GetHDC 提交 GDI 文字也会在每帧造成大量上下文切换。最终方案是：图形仍由 GDI+ 绘制；"
        "文字使用带缓存的 GDI 字体，先记录为一个文本命令队列，在一层画面结束时一次性获取 HDC 并批量输出；"
        "整帧先渲染到 32 位 GDI+ Bitmap，再通过 GDI SetDIBitsToDevice 拷贝到窗口 DC。"
        "这一方案同时满足“使用 GDI 与 GDI+ 绘图”的要求，并把实际帧率从最初的约 15～18 FPS 提升到 52 FPS 以上。"
    )
    para(
        "菜单、设置页使用了背景图片与卡片式布局；游戏内 HUD 显示双方名称、连续生命条、模式、计时、FPS "
        "和当前键位，防御时额外绘制正面护盾与受击光效。窗口标题栏通过 DwmSetWindowAttribute 切换为深色，"
        "与游戏界面统一。界面截图与设计色板见"
        " docs/images/ui_design_board.png。"
    )

    doc.add_heading("4.7  主循环与帧率统计", level=2)
    para(
        "主循环以 QueryPerformanceCounter 取得高精度时间，并通过 timeBeginPeriod(1) 降低 Sleep 粒度。"
        "帧间隔超过 1/60 s 才推进和绘制一帧，dt 被限制在 50 ms 以内，防止切换窗口后一次更新过多。"
        "FPS 以 0.4 s 为统计窗口：每次绘制前累计实际时间与帧数，窗口结束时计算 frameCount / elapsed。"
        "该值显示在游戏 HUD 中央，也显示在菜单和设置页右下角。"
    )
    para(
        "Engine 的每帧更新顺序为：递减冷却、受击与防御闪光时间 → 推进正在移动的坦克 → 处理玩家输入或"
        "电脑决策（含 AI 的 FindAiThreat / UpdateAiGuard） → 对双方执行 UpdateGuard → 更新子弹与粒子 → "
        "检查胜负。子弹使用子步移动，所以即使真实帧间隔小幅波动也不会穿透墙体；防御状态必须先于子弹"
        "判定更新，才能让刚按下的精准窗口作用于本帧到达的子弹。"
    )

    # ------------------------------------------------------------------
    # 第五章 测试
    # ------------------------------------------------------------------
    doc.add_heading("5  测试与结果", level=1)
    doc.add_heading("5.1  测试环境与测试入口", level=2)
    para(
        "测试在 Windows 11 x64 环境中完成。最终可执行文件为 bin/TankWar.exe，输入输出使用窗口和设备上下文，"
        "不依赖网络或外部服务。测试分为三类：内置自动测试、真实窗口交互测试和性能观测。"
    )
    for text in [
        "（1）内置自动测试：携带 --selftest 启动，退出码为 0 表示全部通过，详细结果写入同目录 selftest_report.txt。",
        "（2）真实窗口交互测试：tests/gui_smoke_test.ps1 启动真实窗口，发送鼠标点击、M、W、Q、Esc 等输入，"
        "验证暂停后鼠标继续、设置页面把玩家一开火键从 Q 改为 F、防御键绑定为 G、子弹可反弹次数从 28 调到 29，"
        "并确认配置文件、生命值、精准窗口和 AI 概率均正确保存。",
        "（3）性能观测：设置环境变量 TANKWAR_PERF_LOG 后，程序每 0.4 s 把界面阶段和 FPS 写入日志。",
    ]:
        bullet(text)

    doc.add_heading("5.2  自动测试结果", level=2)
    para(
        "内置自动测试共执行 63 项检查，全部通过。测试覆盖模板与基础数学、设置校验与持久化、随机迷宫、"
        "A* 最短性、碰撞与反弹、对局初始化、防御机制、转向/移动输入、8 场自动对局等。表 5-1 是按测试分组汇总的结果。"
    )
    add_table(
        "表 5-1  内置自动测试汇总",
        ["测试组", "检查数", "主要内容", "结果"],
        [
            ["模板与基础数学", "6", "ClampValue、Matrix2D、Vec2f、键名", "全部通过"],
            ["设置", "4", "边界校正、非法键回退、反弹次数/生命校验、配置文件读写往返", "全部通过"],
            ["随机迷宫", "2", "40 个种子的边界、连通性、最小墙距与开放格数量", "全部通过"],
            ["A* 最短路径", "1", "180 组起终点与 BFS 最短距离比较", "全部通过"],
            ["碰撞与反弹", "12", "圆—圆、圆—矩形、左右/下方反弹、视线、自伤规则", "全部通过"],
            ["对局初始化", "7", "出生位置、无初始视线、生命、居中位置、AI 标记", "全部通过"],
            ["自动对局", "25", "5 场人机 + 3 场双人，检查是否结束、结果有效、子弹数受限", "全部通过"],
            ["防御与精准防御", "4", "正面 1/5 格判定、普通防御减伤、AI 普通/精准（含自身返回子弹）与反弹计数", "全部通过"],
            ["转向与移动输入", "2", "点按转向、长按起步、按当前同向键立即移动", "全部通过"],
            ["合计", "63", "失败 0 项", "通过"],
        ],
        widths=[3.3, 1.5, 9.4, 2.4],
        center_body=True,
        font_size=8.7,
    )
    para(
        "迷宫测试生成 40 个不同种子的地图，全部满足外边界为墙、所有开放格连通，且每一行/列中被墙夹住的"
        "开放段长度至少为 2；每个地图平均开放约 477 个格子。开发阶段还抽查了 5000 个种子，均满足墙间距"
        "要求，平均开放 476.73 格。A* 测试在 15 个地图上抽取 180 组起终点，路径长度与 BFS 最短点数完全一致。"
        "自动对局使用 AutoPilot 产生真实 InputState，并让同一套 Game::Update 运行，直到胜负产生；该组测试"
        "把最大生命值设为 20、MaxBounces 设为 8，AI 使用默认 70%/20% 的防御概率，玩家输入受"
        "“点按转向 / 长按移动”规则影响。8 场对局全部结束，子弹数量始终不超过"
        "上限 64。表 5-2 是这些对局的结果。"
    )
    add_table(
        "表 5-2  自动对局结果",
        ["种子", "模式", "胜者", "用时", "总发射", "总命中"],
        [
            ["101", "人机", "电脑", "8.22 s", "5", "4"],
            ["202", "人机", "电脑", "3.73 s", "3", "3"],
            ["303", "人机", "电脑", "12.85 s", "4", "4"],
            ["404", "人机", "玩家一", "4.00 s", "5", "3"],
            ["505", "人机", "电脑", "3.60 s", "4", "4"],
            ["707", "双人", "玩家一", "4.70 s", "4", "3"],
            ["808", "双人", "平局", "5.28 s", "4", "4"],
            ["909", "双人", "玩家一", "3.88 s", "4", "3"],
        ],
        widths=[1.6, 2.2, 2.2, 2.3, 2.3, 2.3],
        center_body=True,
        font_size=8.8,
    )
    note(
        "说明：自动对局的平局并非程序错误，而是双方在同一帧击中目标时形成的合法结果；"
        "子弹反弹后的自伤规则由单元测试单独覆盖。"
    )

    doc.add_heading("5.3  真实窗口交互测试", level=2)
    para(
        "tests/gui_smoke_test.ps1 使用 Win32 窗口消息和真实键盘输入驱动程序，测试结果如下。测试过程中"
        "通过 PrintWindow 抓取了 1306×924 的真实窗口帧，确认菜单、对局、暂停后点击继续、设置、防御姿态"
        "和设置后的对局均能正常显示；测试同时把最大反弹次数从 28 调到 29、把玩家一防御键从 E 改为 G，"
        "并确认 tankwar.cfg 写入 MaxBounces=29 与 P1Guard=71。测试结束后删除临时配置文件，不影响默认设置。"
    )
    add_table(
        "表 5-3  真实窗口交互测试",
        ["测试项", "操作", "观察结果"],
        [
            ["主菜单启动", "启动 bin/TankWar.exe", "窗口正常创建，显示两种模式和可点击卡片"],
            ["进入人机对战", "按 M", "进入对局，随机迷宫与出生点生成，HUD 开始计时"],
            ["玩家移动", "按住 W", "玩家一沿当前通道向上移动，标签和位置更新"],
            ["射击", "按 Q", "生成子弹，枪口闪光和子弹拖尾出现"],
            ["暂停", "按 Esc，再点击“继续游戏”", "画面出现暂停覆盖层；鼠标点击后恢复对局"],
            ["进入设置", "鼠标点击“游戏设置”", "设置页显示 12 个键位框、六项数值设置与 A* 路径开关（含子弹可反弹次数）"],
            ["调整反弹次数", "点击“子弹可反弹次数”的 +", "数值由 28 变为 29，tankwar.cfg 写入 MaxBounces=29"],
            ["重绑键位", "点击玩家一“开火”后按 F，再点击“防御”后按 G", "页面分别显示 F 与 G，配置写入 P1Fire=70、P1Guard=71"],
            ["防御姿态", "在设置中把防御键设为 G 后进入对局，按住 G", "HUD 底部提示更新为 G 防御，截图出现正面护盾"],
            ["配置持久化", "保存并返回后退出", "tankwar.cfg 同时保存 MaxHealth=100、ParryWindowMs=200、AIGuardPercent=70、AIParryPercent=20"],
            ["双人对战入口", "在菜单中选择并开始", "P1 与 P2 独立响应各自键位，HUD 使用两种颜色"],
        ],
        widths=[3.1, 6.2, 7.2],
        font_size=8.8,
    )

    doc.add_heading("5.4  性能观测", level=2)
    para(
        "在 1300×884 客户区、当前测试环境的桌面环境下，通过 TANKWAR_PERF_LOG 记录到以下帧率。最初版本"
        "由于逐条 GDI+ 文本绘制和逐帧重建全屏背景，帧率只有约 15～18 FPS；完成背景缓存、文字批处理和"
        "Bitmap 呈现改造后，帧率稳定在 52～58 FPS 左右。"
    )
    add_table(
        "表 5-4  帧率观测结果",
        ["界面", "观测方式", "帧率范围"],
        [
            ["主菜单", "TANKWAR_PERF_LOG，静止 4 s", "约 57 FPS"],
            ["人机对战", "按 M 进入后保持 3 s", "约 52～58 FPS"],
            ["游戏设置", "鼠标进入设置页后静止", "约 55～58 FPS"],
        ],
        widths=[3.0, 8.5, 5.0],
        center_body=True,
        font_size=9.2,
    )
    para(
        "界面截图中显示的“FPS 60”是内置 --capture 离线截图模式写入的目标帧率，用于展示界面布局；"
        "真实帧率由上述日志统计给出。程序没有使用垂直同步，因此实际值会随桌面环境和机器负载出现"
        "1～3 FPS 的波动。"
    )

    doc.add_heading("5.5  测试中发现并修复的问题", level=2)
    for text in [
        "（1）出生点越界：早期版本用“开放格数量”构造的随机分布从候选出生格数组中取值，候选数组更短时"
        "会取到越界值，导致第二辆坦克落到 (0,0) 的墙里。改为单独构造候选数组的分布后，出生点始终开放。",
        "（2）双人对射僵局：为了实现“撞击子弹”曾加入子弹—子弹互撞，结果两个自动玩家在相邻格同步对射时"
        "子弹总在中间抵消，对局永不结束。后来回到课程要求的三类碰撞（坦克—墙、子弹—墙、子弹—坦克），"
        "双人自动对局都能正常产生结果。",
        "（3）帧率过低：最初每帧都重画整屏渐变、网格和大椭圆，并逐条调用 GDI+ 文本。改为静态背景/棋盘"
        "缓存、文字队列与 GDI 字体缓存、Bitmap 呈现后，帧率从 15～18 FPS 提升到 52 FPS 以上。",
        "（4）误覆盖棋盘：棋盘边框曾在缓存绘制之后用一个半透明圆角矩形覆盖整块棋盘，画面因此明显变暗。"
        "把边框改为只描边、不填充后恢复，并调整了墙体与地面的对比度。",
        "（5）墙间距不满足要求：初版使用标准单格走廊，两面墙之间只有 1 格宽。后来改为 2×2 房间、"
        "2 格宽的门的布局，并增加 HasWallGapAtLeast(2) 检查；最终 40 个随机种子在水平、垂直两个方向"
        "都满足墙间距不小于 2 格。",
        "（6）窗口放大后的坐标适配：菜单和设置页原按 1000×680 设计。窗口扩大到 1300×884 后，菜单/设置"
        "统一以 1.3 倍缩放绘制，鼠标坐标除以 1.3 再参与命中判断；棋盘、HUD 和底部提示改用新的边界常量。"
        "真实窗口测试确认卡片、暂停按钮、防御键和设置控件仍能正确点击。",
        "（7）转向时误移动：原实现按下方向键后，转向和进入下一格发生在同一帧，轻点也会滑入相邻格。"
        "现在为每个方向键记录持续时间和“本次按下是否由转向开始”的标记：点按只改坦克朝向，"
        "长按 0.20 s 后或按当前同向键才调用 TryStartStep；自动测试用 63 项中的 2 项检查覆盖这一行为，"
        "AI 防御筛选也不再限制子弹 owner。",
    ]:
        bullet(text)

    doc.add_heading("5.6  界面截图", level=2)
    para(
        "以下截图由程序内置的 --capture 入口使用真实对局模拟状态生成，尺寸与最终窗口客户区一致。"
        "图 5-1 为主菜单，图 5-2 为人机对战（打开 A* 路径显示），图 5-3 为普通防御的护盾，图 5-4 为"
        "精准防御的光效，图 5-5 为双人对战，图 5-6 为结算，图 5-7 为游戏设置。"
    )
    add_figure("screenshot_menu.png", "图 5-1  主菜单", 14.8)
    add_figure("screenshot_gameplay_ai.png", "图 5-2  人机对战与 A* 路径显示", 14.8)
    add_figure("screenshot_guard_normal.png", "图 5-3  普通防御的正面护盾", 14.8)
    add_figure("screenshot_guard_perfect.png", "图 5-4  精准防御的反弹光效", 14.8)
    add_figure("screenshot_gameplay_pvp.png", "图 5-5  双人对战", 14.8)
    add_figure("screenshot_result.png", "图 5-6  对局结算", 14.8)
    add_figure("screenshot_settings.png", "图 5-7  游戏设置", 14.8)

    # ------------------------------------------------------------------
    # 第六章 总结
    # ------------------------------------------------------------------
    doc.add_heading("6  总结与改进", level=1)
    para(
        "本课题完成了“单机版坦克大战游戏设计与实现”的主要功能。最终程序具有两种完整对局模式、"
        "35×24 且墙间距不小于 2 格的随机地图、随机出生、A* 自动寻路、视线判断与自动射击、连续射击、可调"
        "反弹次数的子弹、可配置生命值、正面防御与精准防御、AI 全类型子弹防御、方向键点按转向/长按移动、"
        "自伤规则、坦克与子弹碰撞、帧率显示、"
        "键鼠菜单、设置保存和暂停结算等能力。工程提供了 Visual Studio 2022 解决方案和 MinGW "
        "构建脚本，并带有自动测试与截图入口，便于复现实验结果。"
    )
    para(
        "比较有价值的实现点有四处：一是把 A*、碰撞和设置从窗口代码中剥离出来，使核心逻辑可以在无窗口的"
        "情况下被自动测试；二是为每辆坦克建立精确的格子移动模型，把墙体阻挡和坦克互撞变成可解释的格子"
        "检查，同时用圆—矩形和圆—圆处理子弹碰撞；三是把防御实现为有时间边界的局部状态机，使普通防御、"
        "精准防御、AI 概率和视觉反馈都可以独立验证；四是正视 GDI+ 文字和全屏重绘的性能问题，通过缓存、"
        "批量文字和 GDI 呈现获得可用的帧率，而不是把问题留给用户机器。"
    )
    para(
        "当前版本仍有改进空间：坦克只沿四个方向在格子间移动，没有实现斜向和自由角度；AI 使用最短路、"
        "视线、固定延迟和来袭子弹防御，但不会预测玩家下一步移动，也没有难度选择；地图只有一种尺寸，没有道具、可破坏墙、"
        "关卡、音效和多级菜单；窗口固定尺寸且只支持 x64 Windows。后续可以加入关卡文件、可破坏墙、"
        "武器与道具、联网对战、音频、多档 AI 难度和自适应分辨率，并补充更多随机种子下的长时间稳定性测试。"
    )

    # ------------------------------------------------------------------
    # 第七章 分工
    # ------------------------------------------------------------------
    doc.add_heading("7  分工说明", level=1)
    para(
        "本报告按独立完成方式整理。提交前请按实际组队情况填写姓名、学号；若为 2～3 人小组，可按表中工作"
        "拆分并补充成员。"
    )
    add_table(
        "表 7-1  项目分工表",
        ["姓名", "学号", "主要分工"],
        [
            ["（待填写）", "（待填写）", "需求分析、总体设计、Game 核心规则、A* 与碰撞算法、最终集成"],
            ["（待填写）", "（待填写）", "Win32 界面、GDI+ 渲染、设置与键位重绑、性能优化"],
            ["（待填写）", "（待填写）", "自动测试、GUI 验证、设计报告、答辩 PPT 与现场演示"],
        ],
        widths=[3.4, 3.8, 9.4],
        center_body=False,
        font_size=9.2,
    )
    note("如为 1 人独立完成，可删除后两行，在第一行填写本人姓名和“全部工作”。")

    # ------------------------------------------------------------------
    # 第八章 辅助工具
    # ------------------------------------------------------------------
    doc.add_heading("8  AI 工具使用说明", level=1)
    doc.add_heading("8.1  使用情况", level=2)
    para(
        "本次课程设计使用了 AI 编程助手 DeepSeek Harness（DeepSeek 系列模型）辅助完成需求梳理、代码草拟、"
        "算法说明、测试脚本、示意图、设计报告和答辩 PPT 的初稿。AI 的使用集中在以下环节："
    )
    add_table(
        "表 8-1  AI 工具使用与人工验证",
        ["环节", "AI 参与内容", "验证方式"],
        [
            ["需求分析", "从课程 PDF 与课题 PPT 中提取功能清单并映射为模块", "逐条对照课程说明核对"],
            ["代码实现", "生成 C++17 / Win32 骨架、Maze、A*、碰撞、渲染与设置逻辑", "本地编译、--selftest 63 项检查、真实窗口测试"],
            ["界面与资源", "提出深色界面、配色、图标与背景方案；生成背景和图标资源", "运行截图、1306×924 真实窗口抓取"],
            ["测试", "自动测试、GUI 快速验证脚本、截图入口", "最终构建退出码、日志与配置读写结果"],
            ["文档", "架构图、类图、流程图、报告正文和答辩 PPT 的初稿与排版脚本", "重新打开 DOCX/PPTX 检查，渲染页面复核"],
        ],
        widths=[2.4, 8.0, 6.2],
        font_size=8.7,
    )
    doc.add_heading("8.2  提示词与人工把关", level=2)
    para(
        "典型提示包括：“根据课题 5 的要求，用 C++/Win32/GDI+ 实现单机坦克大战，包含人机对战、双人对战、"
        "随机迷宫、A*、碰撞和子弹反弹”；“增加键位重绑、最小开火间隔和坦克最大生命值设置”；"
        "“加入正面防御、精准防御、AI 防御概率并扩大地图”；“让 AI 防御所有类型子弹，"
        "并让方向键点按转向、长按移动”；“把自动测试结果"
        "和界面截图整理成课程设计报告”。AI 生成的内容不直接代替验收：所有代码均经过编译与自动测试，"
        "关键规则（如自伤条件、出生点距离、电脑延迟和帧率统计）在源码中都有独立实现与验证；界面资源在"
        "运行中检查了清晰度和布局。"
    )
    para(
        "本报告对 AI 的定位是“辅助工具”：AI 提供初稿、建议和测试思路，最终的功能取舍、参数选择、"
        "结果核对和答辩陈述由项目成员负责。提交前应根据实际情况补充个人分工与答辩准备内容。"
    )

    # ------------------------------------------------------------------
    # 参考文献
    # ------------------------------------------------------------------
    doc.add_heading("参考文献", level=1)
    for ref in [
        "[1] 课程组. “C++程序设计实践”总体说明及各课题设计要求说明（课题 5：单机版坦克大战游戏设计与实现）[Z]. 2026.",
        "[2] Microsoft. Windows GDI+ 文档：Graphics、Bitmap、Font 与图像编码[EB/OL]. Microsoft Learn.",
        "[3] Microsoft. GDI 设备上下文与位图函数文档[EB/OL]. Microsoft Learn.",
        "[4] Hart P. E., Nilsson N. J., Raphael B. A Formal Basis for the Heuristic Determination of Minimum Cost Paths[J]. IEEE Transactions on Systems Science and Cybernetics, 1968.",
    ]:
        doc.add_paragraph(ref, style="ReportReference")

    # ------------------------------------------------------------------
    # 附录
    # ------------------------------------------------------------------
    doc.add_heading("附录 A  默认操作", level=1)
    add_table(
        "表 A-1  默认键位与操作",
        ["场景", "操作", "功能"],
        [
            ["菜单", "鼠标单击卡片 / ↑↓ / 1、2", "选择模式；再次点击已选卡片也可开始"],
            ["菜单", "M", "开始当前选中的模式"],
            ["菜单", "Q", "直接进入双人对战"],
            ["菜单", "Enter", "开始当前选中的模式"],
            ["人机对战", "W、A、S、D", "玩家一移动"],
            ["人机对战", "Q", "玩家一开火"],
            ["人机对战", "E（按住）", "玩家一正面防御；按下瞬间开启精准窗口"],
            ["双人对战", "W、A、S、D / Q", "玩家一移动与开火"],
            ["双人对战", "E（按住）", "玩家一正面防御；按下瞬间开启精准窗口"],
            ["双人对战", "↑、↓、←、→ / Enter", "玩家二移动与开火"],
            ["双人对战", "空格（按住）", "玩家二正面防御；按下瞬间开启精准窗口"],
            ["对局中", "Esc", "暂停；在暂停界面按 Esc 继续"],
            ["暂停", "R / M", "重新开始 / 返回主菜单"],
            ["结算", "R 或 Enter / M 或 Esc", "再来一局 / 返回主菜单"],
        ],
        widths=[2.8, 7.2, 6.6],
        font_size=8.7,
    )
    note("以上均为默认键位，可在游戏设置中为两个玩家分别修改。所有移动键：点按只转向，"
         "长按 0.20 s 或按当前朝向的同向键才开始移动。")

    doc.add_heading("附录 B  源文件与资源清单", level=1)
    add_table(
        "表 B-1  主要文件",
        ["文件", "说明"],
        [
            ["src/common/TemplateUtils.h", "Vec2T、Matrix2D、ClampValue 等模板工具"],
            ["src/common/GameTypes.h/.cpp", "常量、键位与设置、InputState、GameResult，配置读写"],
            ["src/world/Maze.h/.cpp", "随机 DFS 迷宫、BFS 距离场、A*、视线、圆形与墙格碰撞"],
            ["src/world/Collision.h/.cpp", "圆—圆判断、自伤规则、子步子弹反弹、正面防御带判定"],
            ["src/game/Game.h/.cpp", "对局状态、坦克/子弹/粒子、AI、生命与防御、胜负判定"],
            ["src/testing/AutoPilot.h/.cpp", "测试与截图使用的输入生成器"],
            ["src/render/Renderer.h/.cpp", "GDI+ 图形、GDI 文字、背景/棋盘缓存与各界面绘制"],
            ["src/app/App.h/.cpp", "Win32 窗口、输入、设置交互、帧率日志、截图入口"],
            ["src/render/UiLayout.h/.cpp", "菜单、设置、覆盖层的点击区域"],
            ["src/testing/SelfTest.h/.cpp", "内置 63 项自动测试"],
            ["src/README.md", "src 目录清单与构建说明"],
            ["src/main.cpp", "程序入口与 --selftest / --capture 参数"],
            ["assets/menu_background.png", "菜单背景图"],
            ["assets/tankwar.ico", "程序图标（由 tools/make_assets.py 生成）"],
            ["bin/TankWar.exe", "最终可执行文件"],
            ["bin/tankwar.cfg", "首次保存设置后生成，默认不存在"],
            ["tests/gui_smoke_test.ps1", "真实窗口交互测试脚本"],
            ["docs/设计报告.docx / .pdf", "本设计报告"],
            ["docs/代码说明.md", "模块、主循环、生命/防御与 AI 防御的源码导读"],
            ["docs/答辩PPT.pptx", "课程设计答辩演示文稿"],
            ["docs/images/*", "架构图、模块图、类图、流程图与界面截图"],
            ["docs/images/ui_design_board.png", "界面设计规范板"],
            ["build/build_mingw.bat", "MinGW-w64 构建脚本"],
            ["TankWar.sln / TankWar.vcxproj", "Visual Studio 2022 工程"],
        ],
        widths=[6.2, 10.4],
        font_size=8.4,
    )

    doc.save(OUTPUT)

    # 只统计正文中的汉字，不计入图片内文字。
    text = "\n".join(p.text for p in doc.paragraphs)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                text += "\n" + cell.text
    chinese = len(re.findall(r"[\u4e00-\u9fff]", text))
    print(f"Saved {OUTPUT}")
    print(f"Chinese characters: {chinese}")


if __name__ == "__main__":
    main()
