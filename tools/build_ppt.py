# 生成课程答辩幻灯片（双人 12 分钟 · 大白话清晰版）。
# 同步最新重构代码（6 个目录 / 20 个 .cpp + 14 个 .h / 75 项自动检查 / 固定 60Hz 逻辑步长）。
# 双人分工（各约 6 分钟）：
#   - 成员 A：App（窗口与主循环）、Game（对局与固定步长）、Tank/Bullet/Particle、Collision（碰撞、反弹与防反）及电脑 AI
#   - 成员 B：项目概览与需求、技术栈与通用模板、总体架构、Maze（迷宫与 A*）、Renderer/MenuScene/UiLayout、Settings、流畅度优化、75 项测试与总结

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
IMAGES = DOCS / "images"

SW, SH = 13.333, 7.5
BG = RGBColor(7, 17, 32)
PANEL = RGBColor(15, 32, 56)
PANEL_2 = RGBColor(12, 27, 48)
BORDER = RGBColor(41, 72, 107)
TEXT = RGBColor(234, 242, 252)
MUTED = RGBColor(146, 168, 198)
FAINT = RGBColor(92, 116, 149)
CYAN = RGBColor(72, 223, 208)
AMBER = RGBColor(255, 183, 77)
RED = RGBColor(255, 104, 120)
GREEN = RGBColor(89, 217, 160)
PURPLE = RGBColor(164, 147, 255)

FONT = "Microsoft YaHei"
MONO = "Consolas"


def set_run_font(run, size: float, color: RGBColor = TEXT, bold: bool = False,
                 name: str = FONT, italic: bool = False) -> None:
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    run.font.name = name
    rpr = run._r.get_or_add_rPr()
    ea = rpr.find(qn("a:ea"))
    if ea is None:
        ea = OxmlElement("a:ea")
        rpr.append(ea)
    ea.set("typeface", name)


def add_text(slide, x, y, w, h, text, size, color=TEXT, bold=False, align=PP_ALIGN.LEFT,
             anchor=MSO_ANCHOR.TOP, name=FONT, line_spacing: float = 1.12,
             space_after: float = 0, margins=(0, 0, 0, 0)) -> object:
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = Inches(margins[0])
    tf.margin_top = Inches(margins[1])
    tf.margin_right = Inches(margins[2])
    tf.margin_bottom = Inches(margins[3])
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    p.space_after = Pt(space_after)
    run = p.add_run()
    run.text = text
    set_run_font(run, size, color, bold, name)
    return box


def add_paragraphs(slide, x, y, w, h, lines, size=14, color=TEXT, bullet_color=AMBER,
                   bullet: str = "▸", spacing: float = 1.16, space_after: float = 8,
                   bold_first_column=None, font=FONT) -> object:
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    for index, line in enumerate(lines):
        p = tf.paragraphs[0] if index == 0 else tf.add_paragraph()
        p.line_spacing = spacing
        p.space_after = Pt(space_after)
        p.level = 0
        if bullet:
            marker = p.add_run()
            marker.text = bullet + "  "
            set_run_font(marker, size, bullet_color, True, font)
        run = p.add_run()
        run.text = line
        bold = bold_first_column is not None and index in bold_first_column
        set_run_font(run, size, color, bold, font)
    return box


def add_rect(slide, x, y, w, h, fill, line=None, radius=False, line_width=1.0,
             transparency: int | None = None) -> object:
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(line_width)
    if radius:
        try:
            shape.adjustments[0] = 0.12
        except Exception:
            pass
    if transparency is not None:
        shape.fill.fore_color._xFill.srgbClr.add_alpha(transparency)
    shape.shadow.inherit = False
    return shape


def add_circle(slide, x, y, d, fill, line=None, line_width=1.0) -> object:
    shape = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(line_width)
    shape.shadow.inherit = False
    return shape


def add_picture(slide, name: str, x: float, y: float, w: float, h: float) -> object:
    return slide.shapes.add_picture(str(IMAGES / name), Inches(x), Inches(y), Inches(w), Inches(h))


def add_background(slide) -> None:
    slide.shapes.add_picture(str(IMAGES / "ppt_bg.png"), 0, 0, Inches(SW), Inches(SH))


def speaker_color(speaker: str) -> RGBColor:
    if "A" in speaker and "B" not in speaker:
        return CYAN
    if "B" in speaker and "A" not in speaker:
        return AMBER
    return GREEN


def add_speaker_pill(slide, speaker: str, x: float = 10.72, y: float = 0.28, w: float = 1.32, h: float = 0.30) -> None:
    accent = speaker_color(speaker)
    add_rect(slide, x, y, w, h, PANEL_2, accent, True, 0.9)
    add_text(slide, x, y + 0.03, w, h - 0.04, speaker, 9.5, accent, True, PP_ALIGN.CENTER)


def add_header(slide, number: int, kicker: str, title: str, speaker: str,
               accent: RGBColor | None = None) -> None:
    bar_accent = accent if accent is not None else speaker_color(speaker)
    add_rect(slide, 0.42, 0.42, 0.055, 0.78, bar_accent)
    add_text(slide, 0.62, 0.30, 9.8, 0.30, kicker, 10.5, bar_accent, True, name="Segoe UI")
    add_text(slide, 0.62, 0.54, 10.4, 0.68, title, 26.5, TEXT, True)
    add_rect(slide, 0.62, 1.28, 12.12, 0.012, BORDER)
    add_speaker_pill(slide, speaker, x=10.72, y=0.30, w=1.30, h=0.30)
    add_text(slide, 12.15, 0.32, 0.55, 0.28, f"{number:02d}", 10, MUTED, True, PP_ALIGN.RIGHT, name="Segoe UI")


def add_footer(slide, number: int, section: str = "TANK WAR  ·  课题 5  ·  双人答辩（12 分钟）") -> None:
    add_text(slide, 0.62, 7.12, 6.2, 0.22, section, 8.5, FAINT, False, name="Segoe UI")
    add_text(slide, 9.75, 7.12, 3.0, 0.22, "C++程序设计实践  ·  2026.12", 8.5, FAINT, False,
             PP_ALIGN.RIGHT, name="Segoe UI")


def add_notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text


def add_page_badge(slide, number: int, speaker: str = "") -> None:
    if speaker:
        add_speaker_pill(slide, speaker, x=10.82, y=0.22, w=1.32, h=0.34)
    add_rect(slide, 12.26, 0.22, 0.55, 0.34, BG, BORDER, True, 0.8)
    add_text(slide, 12.26, 0.25, 0.55, 0.25, f"{number:02d}", 9.5, AMBER, True, PP_ALIGN.CENTER,
             name="Segoe UI")


def stat_card(slide, x, y, w, h, number, caption, accent, number_size=30, caption_size=11.0,
              fill=PANEL) -> None:
    add_rect(slide, x, y, w, h, fill, BORDER, True, 1.0)
    add_rect(slide, x + 0.18, y + 0.16, 0.38, 0.055, accent, None, True)
    add_text(slide, x + 0.18, y + 0.30, w - 0.36, 0.52, number, number_size, accent, True, name="Segoe UI")
    add_text(slide, x + 0.18, y + h - 0.42, w - 0.36, 0.28, caption, caption_size, MUTED)


def chip(slide, x, y, w, text, color, text_color=BG, size=10) -> None:
    add_rect(slide, x, y, w, 0.31, color, None, True)
    add_text(slide, x, y + 0.035, w, 0.25, text, size, text_color, True, PP_ALIGN.CENTER)


def code_panel(slide, x, y, w, h, lines, accent=CYAN, font_size=11.2) -> None:
    add_rect(slide, x, y, w, h, PANEL_2, BORDER, True, 1.0)
    add_rect(slide, x + 0.16, y + 0.16, 0.055, h - 0.32, accent, None, True)
    box = slide.shapes.add_textbox(Inches(x + 0.34), Inches(y + 0.18), Inches(w - 0.50), Inches(h - 0.28))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_top = 0
    tf.margin_right = 0
    tf.margin_bottom = 0
    for index, line in enumerate(lines):
        p = tf.paragraphs[0] if index == 0 else tf.add_paragraph()
        p.line_spacing = 1.15
        p.space_after = Pt(2.5)
        run = p.add_run()
        run.text = line
        set_run_font(run, font_size, TEXT, False, MONO)


def new_slide(prs, with_background: bool = True):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    if with_background:
        add_background(slide)
    return slide


def build(output_path: Path | None = None) -> Path:
    prs = Presentation()
    prs.slide_width = Inches(SW)
    prs.slide_height = Inches(SH)
    prs.core_properties.title = "单机版坦克大战游戏设计与实现"
    prs.core_properties.subject = "C++程序设计实践 课题5 双人答辩"
    prs.core_properties.author = "TankWar 课程设计项目组"
    prs.core_properties.keywords = "C++; Win32; GDI+; A*; 坦克大战"

    # ------------------------------------------------------------------
    # P01 封面（成员 B 开场）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_rect(slide, 0.54, 1.12, 0.065, 0.7, AMBER)
    add_text(slide, 0.78, 1.02, 6.2, 0.35, "TANK WAR  /  TOPIC 05  /  C++ COURSE PROJECT", 11.5, AMBER, True, name="Segoe UI")
    add_text(slide, 0.78, 1.42, 6.45, 1.2, "单机版坦克大战", 43, TEXT, True, line_spacing=1.0)
    add_text(slide, 0.78, 2.38, 6.45, 0.95, "游戏设计与实现", 43, TEXT, True, line_spacing=1.0)
    add_text(slide, 0.80, 3.40, 6.1, 0.40, "C++17  ·  Win32  ·  GDI/GDI+  ·  A* 自动寻路", 15, CYAN, True)
    add_rect(slide, 0.80, 3.92, 3.8, 0.025, AMBER)
    add_text(slide, 0.80, 4.14, 6.0, 0.95,
             "课程设计双人答辩（约 12 分钟） ·  2026 年 12 月\n答辩人：________（成员 A）、________（成员 B）",
             14.5, MUTED, line_spacing=1.42)

    add_rect(slide, 0.80, 5.20, 5.85, 1.12, PANEL_2, BORDER, True, 0.9)
    add_text(slide, 0.98, 5.32, 5.5, 0.32, "成员 A：App 窗口主循环 · Game 对局规则 · 坦克子弹 · 碰撞防御", 10.8, CYAN, True)
    add_text(slide, 0.98, 5.76, 5.5, 0.32, "成员 B：架构 · 随机迷宫与 A* · 画面与设置 · 流畅度与 75 项测试", 10.8, AMBER, True)

    add_text(slide, 0.80, 6.62, 6.2, 0.35, "可直接运行的成品  /  75 项自动检查  /  现场双人演示", 12, FAINT, name="Segoe UI")

    add_rect(slide, 7.13, 1.26, 5.73, 4.28, PANEL, BORDER, True, 1.0)
    add_picture(slide, "menu_card.png", 7.32, 1.43, 5.36, 3.75)
    add_text(slide, 7.35, 5.35, 5.2, 0.34, "主菜单：人机 / 双人模式、设置入口与“按 M 开始”", 12, MUTED)
    chip(slide, 7.35, 5.92, 1.85, "2 种对战模式", CYAN)
    chip(slide, 9.35, 5.92, 1.55, "A* 自动寻路", AMBER)
    chip(slide, 11.05, 5.92, 1.35, "75 项测试", GREEN)
    add_page_badge(slide, 1, "主讲 B")

    add_notes(slide,
              "【成员 B · 约 0:20】各位老师好，我们汇报的课题是“单机版坦克大战游戏设计与实现”，"
              "用 C++17 和 Windows 自带的图形接口编写。本次答辩共 12 分钟，我们两人各讲 6 分钟："
              "我负责项目整体结构、随机迷宫与寻路、画面绘制、设置与测试；"
              "搭档成员 A 负责窗口主循环、对局逻辑、坦克和子弹数据，以及碰撞反弹与防御。")

    # ------------------------------------------------------------------
    # P02 项目概览与功能清单（成员 B）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 2, "01  /  OVERVIEW", "项目全貌：完成十项课程要求 + 四项扩展玩法", "主讲 B")
    stat_card(slide, 0.62, 1.46, 2.86, 1.20, "2", "对战模式：人机 / 双人", CYAN, 28, 10.5)
    stat_card(slide, 3.66, 1.46, 2.86, 1.20, "35×24", "随机迷宫 · 通道宽 ≥ 2 格", AMBER, 27, 10.5)
    stat_card(slide, 6.70, 1.46, 2.86, 1.20, "A*", "最短路径 + 直线瞄准射击", GREEN, 28, 10.5)
    stat_card(slide, 9.74, 1.46, 2.94, 1.20, "75/75", "内置自动检查全部通过", PURPLE, 27, 10.5)

    add_rect(slide, 0.62, 2.84, 5.90, 3.96, PANEL, BORDER, True, 0.9)
    add_text(slide, 0.84, 2.98, 5.4, 0.34, "课程要求的 10 项基本功能 + 扩展玩法", 15.5, TEXT, True)
    req_left = [
        "01 人机对战（按 M） / 02 双人同屏（按 Q）",
        "03 每局随机生成 35×24 迷宫（每格 31 像素）",
        "04 顶部中央实时显示每秒帧数（FPS）",
        "05 代码绘制坦克造型（P1 / P2 / 电脑三套配色）",
        "06 按住连发子弹 + 撞墙反弹（0–50 次可调）",
        "07 撞墙、打中坦克、反弹后自伤三类碰撞",
        "08 电脑用 A* 找路，看到玩家自动瞄准开火",
        "09 鼠标键盘完整操作 + 10 键位与参数设置保存",
    ]
    add_paragraphs(slide, 0.84, 3.40, 5.45, 2.55, req_left, 11.0, MUTED, CYAN, spacing=1.08, space_after=4)
    add_rect(slide, 0.82, 6.02, 5.50, 0.60, PANEL_2, AMBER, True, 0.8)
    add_text(slide, 0.96, 6.08, 5.24, 0.48,
             "扩展玩法：生命值可调(20–300) · 正面举盾减半伤害与精准反弹子弹\n电脑按概率防御来弹 · 方向键轻点只转向，长按 0.2 秒再移动",
             10.2, AMBER, True, line_spacing=1.18)

    add_rect(slide, 6.70, 2.84, 5.98, 3.96, PANEL, BORDER, True, 1.0)
    add_picture(slide, "game_ai_card.png", 6.84, 2.95, 5.70, 3.45)
    add_text(slide, 6.86, 6.46, 5.65, 0.28, "实际运行截图：人机对战，青色虚线为电脑的 A* 路线", 10.5, MUTED)
    add_footer(slide, 2)
    add_notes(slide,
              "【成员 B · 约 0:30】先看整体效果。我们完成了课程要求的全部十项功能：人机和双人两种模式、"
              "每局随机生成的 35×24 迷宫、顶部实时帧率显示、三种配色坦克、连续射击与撞墙反弹、三类碰撞、"
              "电脑自动寻路，以及可以保存的键位和参数设置。我们还额外做了可调生命值、正面举盾和精准反弹子弹、"
              "电脑概率防御，以及方向键轻点只转向、长按 0.2 秒才起步的手感优化。")

    # ------------------------------------------------------------------
    # P03 技术路线与源码组织（成员 B）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 3, "02  /  TECH STACK & COMMON", "技术选择与基础代码：不依赖第三方库，按职责分 6 个目录", "主讲 B")
    columns = [
        ("common/ · 基础参数与模板", CYAN, [
            "GameProfile.h：集中定义全部尺寸、速度、上下限与编译检查",
            "TemplateUtils.h：Vec2T 向量、Matrix2D 二维表、ClampValue 限范围",
            "RandomIndex.h：统一随机取下标，避免不同编译器地图不一致",
            "GameTypes.h/.cpp：方向、设置、按键名和配置文件读写",
        ]),
        ("Windows 原生窗口与绘图", AMBER, [
            "Win32 API：创建窗口、处理鼠标键盘消息和计时",
            "GDI+：画圆滑的棋盘、坦克、子弹拖尾、粒子和护盾",
            "GDI：用缓存字体集中画文字，再整张图拷贝到窗口",
            "同时提供 Visual Studio 2022 工程与 MinGW 一键编译脚本",
        ]),
        ("清晰拆分的 6 个源码目录", GREEN, [
            "app/：窗口、主循环、设置点击与离线截图",
            "game/：对局流程、移动、战斗、电脑思考与粒子特效",
            "world/：随机迷宫、寻路、碰撞和反弹计算",
            "render/ 与 testing/：画面绘制、按钮坐标和 75 项自动检查",
        ]),
    ]
    for i, (title, accent, items) in enumerate(columns):
        x = 0.62 + i * 4.18
        add_rect(slide, x, 1.50, 3.94, 4.42, PANEL, BORDER, True, 1.0)
        add_rect(slide, x + 0.24, 1.72, 0.55, 0.06, accent, None, True)
        add_text(slide, x + 0.24, 1.92, 3.50, 0.38, title, 17.5, TEXT, True)
        add_paragraphs(slide, x + 0.24, 2.46, 3.46, 3.2, items, 11.8, MUTED, accent,
                       spacing=1.18, space_after=10)
    add_rect(slide, 0.62, 6.14, 12.10, 0.54, PANEL_2, BORDER, True, 0.8)
    add_text(slide, 0.82, 6.27, 11.7, 0.28,
             "源码共 20 个 .cpp 和 14 个 .h，无需安装任何外部库；编译出一个 TankWar.exe 即可直接运行",
             11.8, TEXT)
    add_footer(slide, 3)
    add_notes(slide,
              "【成员 B · 约 0:25】代码全部用标准 C++17 和 Windows 自带接口写成，不依赖第三方库，"
              "按功能拆成 app、game、world、common、render、testing 六个目录，共 20 个源文件和 14 个头文件。"
              "其中 common 目录的 GameProfile.h 集中放了所有尺寸、速度和范围约束，在编译时就能拦住参数冲突；"
              "TemplateUtils.h 提供了二维向量和二维表格模板，迷宫墙格和寻路表都直接复用它。")

    # ------------------------------------------------------------------
    # P04 系统分层架构（成员 B）
    # ------------------------------------------------------------------
    slide = new_slide(prs, with_background=False)
    add_picture(slide, "architecture_dark.png", 0, 0, SW, SH)
    add_page_badge(slide, 4, "主讲 B")
    add_notes(slide,
              "【成员 B · 约 0:25】这是整体架构图，上下分工很明确：上面负责窗口和画画面，"
              "中间负责对局规则和碰撞，下面负责地图算法和设置。最重要的做法是把“算规则”和“画窗口”彻底分开："
              "Game、Maze、Collision 里没有任何窗口代码，只吃按键状态和时间步长。"
              "这样做的好处很直接——不用打开游戏窗口就能跑完 75 项自动测试，改画面也不会把游戏规则改坏。")

    # ------------------------------------------------------------------
    # P05 Maze 随机迷宫与 A* 寻路（成员 B -> 交接给 A）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 5, "04  /  MAZE & A*", "Maze 模块：不卡坦克的随机迷宫与 A* 找路", "主讲 B")
    steps = [
        ("01  划分 77 个 2×2 房间并打通", "把 35×24 棋盘划成 11×7 个 2×2 房间，用深度优先搜索连通所有房间，每扇门宽 2 格。"),
        ("02  补开环路，且通道永远 ≥ 2 格", "再以 14% 概率额外开门形成绕路；墙和墙之间至少隔 2 格空地，不会出现 1 格宽死缝。"),
        ("03  用广度优先搜索选出生点", "先随机选玩家一位置，再算到全图的最短步数；玩家二优先选步数 ≥ 12 且不能直接看到的格子。"),
        ("04  A* 找最短路 + 直线视线检查", "FindPath 用已走步数加曼哈顿距离找最短路；HasLineOfSight 只检查同一行或同一列中间有没有墙。"),
    ]
    for i, (head, body) in enumerate(steps):
        y = 1.48 + i * 1.24
        add_rect(slide, 0.62, y, 5.65, 1.08, PANEL, BORDER, True, 0.9)
        add_text(slide, 0.82, y + 0.12, 5.25, 0.28, head, 14.2, AMBER if i % 2 == 0 else CYAN, True)
        add_text(slide, 0.82, y + 0.44, 5.25, 0.56, body, 10.2, MUTED, line_spacing=1.14)
    add_picture(slide, "maze_card.png", 6.50, 1.48, 6.12, 4.14)
    add_text(slide, 6.55, 5.76, 6.0, 0.72,
             "自动测试验证：40 张随机地图全部外框封闭、处处连通且无单格狭缝；\n180 组起点到终点对比，A* 找到的路和广度优先搜索最短步数完全一致。",
             11.0, TEXT, line_spacing=1.28)
    add_footer(slide, 5)
    add_notes(slide,
              "【成员 B · 约 0:35】Maze 模块负责造地图和找路。为了让坦克在迷宫里顺畅走动，不至于卡进一格窄缝，"
              "我们把 35×24 棋盘划成 11×7 共 77 个 2×2 房间，先用深度优先搜索打通 2 格宽的门保证全图连通，"
              "再按 14% 概率多开一些门形成环路，方便绕后。出生点用广度优先搜索挑出相距至少 12 格、"
              "且开局互相看不到的位置，防止开局一秒互秒。电脑没看到玩家时用 A* 找最短路，180 组测试全部是最短的。"
              "下面交给成员 A，由他介绍 App、Game、坦克子弹和碰撞防御。")

    # ------------------------------------------------------------------
    # P06 App 程序主控：入口、主循环与按键处理（成员 A 开讲）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 6, "05  /  APP MAIN LOOP", "App 程序主控：三种启动方式、主循环与两种按键读取", "主讲 A")

    # 左上：main.cpp 三入口 + App::Run 循环
    add_rect(slide, 0.62, 1.48, 6.05, 2.78, PANEL, BORDER, True, 0.9)
    add_text(slide, 0.84, 1.62, 5.5, 0.32, "main.cpp 三条启动路径 → App::Run 主循环", 15, CYAN, True)
    app_flow = [
        "--selftest  → 不开窗口，直接跑完 75 项自动检查并写报告",
        "--capture   → 不开窗口，自动运行对局并导出 8 张展示截图",
        "正常启动    → 读配置 → 准备背景图 → 创建 1300×884 窗口",
        "每帧循环    → 收窗口消息 → 控制约每秒 60 帧 → 传时间上限 0.05 秒",
        "推进与显示  → Tick 驱动 Game::Update → 内存画完后整张显示到窗口",
    ]
    add_paragraphs(slide, 0.84, 2.02, 5.60, 2.15, app_flow, 11.0, MUTED, CYAN, spacing=1.18, space_after=6)

    # 右上：Screen 五个界面状态
    add_rect(slide, 6.88, 1.48, 5.80, 2.78, PANEL, BORDER, True, 0.9)
    add_text(slide, 7.10, 1.62, 5.3, 0.32, "界面切换：五个状态清楚分开", 15, AMBER, True)
    def state_box(x, y, w, h, label, accent):
        add_rect(slide, x, y, w, h, PANEL_2, accent, True, 1.1)
        add_text(slide, x, y + 0.08, w, h - 0.12, label, 10.5, TEXT, True, PP_ALIGN.CENTER)

    state_box(7.15, 2.12, 1.38, 0.48, "Menu 主菜单", CYAN)
    add_text(slide, 8.56, 2.18, 0.50, 0.32, "⇄", 15, MUTED, True, PP_ALIGN.CENTER)
    state_box(9.10, 2.12, 1.48, 0.48, "Settings 设置", PURPLE)
    add_text(slide, 7.62, 2.66, 0.45, 0.30, "↓ M/Q", 9.5, CYAN, True, PP_ALIGN.CENTER)
    state_box(7.15, 3.04, 1.38, 0.48, "Playing 对战", GREEN)
    add_text(slide, 8.56, 3.10, 0.50, 0.32, "⇄", 15, MUTED, True, PP_ALIGN.CENTER)
    state_box(9.10, 3.04, 1.48, 0.48, "Paused 暂停", AMBER)
    add_text(slide, 10.60, 3.10, 0.44, 0.32, "→", 15, RED, True, PP_ALIGN.CENTER)
    state_box(11.06, 3.04, 1.40, 0.48, "Result 结算", RED)
    add_text(slide, 7.10, 3.68, 5.35, 0.46,
             "按 Esc、点到别的软件让窗口失焦、或最小化窗口时自动暂停；\n任一方生命归零后自动切到结算界面。",
             10.0, MUTED, line_spacing=1.2)

    # 底部双卡
    add_rect(slide, 0.62, 4.46, 6.05, 2.30, PANEL_2, BORDER, True, 0.9)
    add_rect(slide, 0.62, 4.66, 0.06, 1.90, CYAN, None, True)
    add_text(slide, 0.86, 4.62, 5.5, 0.32, "两种按键处理方式，各司其职", 14.5, TEXT, True)
    add_paragraphs(slide, 0.86, 5.02, 5.55, 1.60, [
        "菜单、暂停和改键（WM_KEYDOWN / 鼠标点击）：按一次触发一次，不会误连点",
        "战斗操作（GetAsyncKeyState）：对战且窗口在前台时直接读键是不是按着，移动、举盾、连发更跟手",
    ], 11.0, MUTED, CYAN, spacing=1.18, space_after=8)

    add_rect(slide, 6.88, 4.46, 5.80, 2.30, PANEL_2, BORDER, True, 0.9)
    add_rect(slide, 6.88, 4.66, 0.06, 1.90, GREEN, None, True)
    add_text(slide, 7.12, 4.62, 5.3, 0.32, "不闪烁显示与真实帧率统计", 14.5, TEXT, True)
    add_paragraphs(slide, 7.12, 5.02, 5.35, 1.60, [
        "每 0.4 秒算一次真实帧率显示在顶部；设环境变量可写入帧率日志",
        "先在内存画布把整帧画完，再用 SetDIBitsToDevice 一次复制到窗口，彻底杜绝闪屏",
    ], 11.0, MUTED, GREEN, spacing=1.18, space_after=8)

    add_footer(slide, 6)
    add_notes(slide,
              "【成员 A · 约 0:50】谢谢搭档。接下来由我介绍 App、Game、坦克子弹和碰撞防御四个核心部分。"
              "先看程序入口和 App 主控。main.cpp 按启动参数走三条路：加 --selftest 直接跑 75 项自动检查；"
              "加 --capture 离线保存演示截图；正常双击则进入 App::Run。主循环里，程序先收完 Windows 窗口消息，"
              "把刷新节奏控制在每秒 60 帧左右，单帧传给游戏的时间最多不超过 0.05 秒，避免拖动窗口卡一下后画面猛跳。"
              "按键特意分了两种处理：菜单、暂停和改键走窗口按键消息，按一次算一次；战斗时则直接检查按键是否正被按住，"
              "这样转向、举盾、连发都很跟手，不会受系统打字延迟影响。切到别的窗口或最小化还会自动暂停，防止玩家操作不了白白挨打。")

    # ------------------------------------------------------------------
    # P07 核心类与对象关系（成员 A）
    # ------------------------------------------------------------------
    slide = new_slide(prs, with_background=False)
    add_picture(slide, "classes_dark.png", 0, 0, SW, SH)
    add_page_badge(slide, 7, "主讲 A")
    add_notes(slide,
              "【成员 A · 约 0:35】从类关系图可以清楚看出谁管谁。App 是程序总控，手里管着 Game、Renderer 和 Settings；"
              "Game 管着当前这一局的迷宫、两辆坦克、所有子弹、粒子特效和战绩，并且拆成移动、战斗、AI 和粒子几个小文件来写，"
              "代码不会堆在一个大文件里。Renderer 只能读取 Game 的状态画图，不能改任何游戏数值。"
              "右下角 AutoPilot 是测试用的模拟玩家，它和真人一样只提交按键状态，所以自动测出来的就是真实玩法。")

    # ------------------------------------------------------------------
    # P08 游戏主流程与固定 60Hz 更新（成员 A）
    # ------------------------------------------------------------------
    slide = new_slide(prs, with_background=False)
    add_picture(slide, "flow_game_dark.png", 0, 0, SW, SH)
    add_page_badge(slide, 8, "主讲 A")
    add_notes(slide,
              "【成员 A · 约 0:45】看整局游戏怎么跑起来。点开始后，Game::Start 先把当前设置复制一份存下来，"
              "这样中途改设置只影响下一局；接着生成随机迷宫、摆好两辆坦克、初始化血量和冷却。"
              "对局中，Game::Update 采用固定的每秒 60 次逻辑步长：把经过的时间攒起来，每满 1/60 秒就走一步 Game::Step，"
              "这样电脑偶尔卡一下也不会改变子弹飞行或防御判定结果。每一步按固定顺序做六件事："
              "先减各种冷却和闪光计时，再让正在移动的坦克往前走，再处理玩家按键或电脑思考，"
              "然后更新举盾状态，接着算子弹移动、反弹和命中，最后更新粒子并检查有没有人生命归零。")

    # ------------------------------------------------------------------
    # P09 Tank / Bullet 实体数据与精细操控（成员 A）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 9, "08  /  TANK & BULLET", "坦克、子弹与粒子数据设计，以及“轻点转向 / 长按移动”", "主讲 A")

    entities = [
        ("Tank · 坦克数据（Game.h）", CYAN,
         "所在格 cell / 目标格 targetCell + 像素位置 pos + 朝向 dir\n"
         "血量 hp/maxHp、开火冷却、受击/炮口/护盾/精准闪光计时\n"
         "是否正在举盾 guarding、精准防御剩余时间 guardParrySeconds\n"
         "电脑当前盯防的子弹编号 aiThreatBulletId 与防御方式"),
        ("Bullet · 子弹数据（Game.h）", AMBER,
         "唯一编号 id、位置 pos、速度 velocity、发射者 owner\n"
         "是否反弹过 bounced（决定能否伤自己）、已反弹次数 bounces\n"
         "飞行时间 ageSeconds（超 14 秒消失）、存活标记 alive\n"
         "aiGuardMode：把电脑的防御决定记在子弹上，重新盯上不重抽"),
        ("ParticleSystem · 独立特效系统（ParticleSystem.h）", GREEN,
         "受击火花、击毁时 34 颗爆炸粒子 + 12 团烟雾，上限 700 颗\n"
         "单独使用一套随机数，改特效数量完全不会影响电脑防御抽签"),
    ]
    for i, (title, accent, desc) in enumerate(entities):
        y = 1.48 + i * 1.76
        add_rect(slide, 0.62, y, 5.95, 1.56, PANEL, BORDER, True, 0.9)
        add_rect(slide, 0.62, y + 0.16, 0.06, 1.24, accent, None, True)
        add_text(slide, 0.86, y + 0.12, 5.45, 0.30, title, 14.2, accent, True)
        add_text(slide, 0.86, y + 0.46, 5.52, 1.02, desc, 10.2, MUTED, line_spacing=1.20)

    add_text(slide, 6.84, 1.48, 5.8, 0.30, "逐格移动 + 轻点原地转向 / 长按 0.2 秒起步（GameMovement.cpp）", 12.0, TEXT, True)
    code_panel(slide, 6.84, 1.84, 5.84, 2.75, [
        "// 按下新方向先记“这次是为了转向”，不立刻迈步",
        "bool sameDir = (tank.dir == dir && !turnedFromPress);",
        "bool heldLong = (directionHoldSeconds_[p][d] >= 0.20f);",
        "if (!sameDir) tank.dir = dir;        // 轻点只原地转头",
        "if (sameDir || heldLong)",
        "    TryStartStep(index, dir);        // 检查前方无墙、无对方",
        "// 走到目标格中心才停下，因此永远不会卡在墙角",
    ], CYAN, 10.5)

    tuning = [
        ("半径 10 px", "比 31 px 格子小一圈，走位更灵活", CYAN),
        ("160 / 118 px/s", "玩家与电脑的移动速度", GREEN),
        ("360 px/s · 64 发", "子弹飞行速度与同屏最大数量", AMBER),
        ("14 秒 · 冷却可调", "子弹最长寿命与连发间隔", PURPLE),
    ]
    for i, (num, cap, accent) in enumerate(tuning):
        col = i % 2
        row = i // 2
        x = 6.84 + col * 3.00
        y = 4.78 + row * 1.02
        add_rect(slide, x, y, 2.84, 0.86, PANEL, BORDER, True, 0.85)
        add_text(slide, x + 0.16, y + 0.10, 2.52, 0.32, num, 13.8, accent, True, name="Segoe UI")
        add_text(slide, x + 0.16, y + 0.48, 2.52, 0.28, cap, 9.8, MUTED)

    add_footer(slide, 9)
    add_notes(slide,
              "【成员 A · 约 0:50】这一页讲坦克、子弹和特效的数据设计。Tank 同时记录当前格子、目标格子和像素坐标，"
              "每次移动必须完整走到下一格中心才算停稳，这样坦克永远不会卡在墙角，也不容易和另一辆坦克穿模。"
              "操作上我们在 GameMovement.cpp 里把“转向”和“走路”拆开了：轻点一个新方向键，坦克只原地转头方便瞄准或举盾；"
              "按住满 0.2 秒，或者按下本来就面对着的方向，才会真正迈步。"
              "Bullet 除了位置、速度和反弹次数外，还把电脑的防御决定直接存在子弹自己身上，这样子弹绕一圈回来电脑也不会重新抽签。"
              "另外爆炸火花放进了独立的 ParticleSystem，用自己的随机数，保证画面特效绝不干扰战斗逻辑。")

    # ------------------------------------------------------------------
    # P10 Collision 碰撞检测与每小步反弹（成员 A）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 10, "09  /  COLLISION & BOUNCE", "Collision 模块：三类碰撞与 2.5 像素小步检测", "主讲 A")
    collision_cards = [
        ("坦克 — 墙 / 另一辆坦克", "起步前检查目标格是不是空地，以及有没有被对方当前格或目标格占着，避免两车对穿。", AMBER),
        ("子弹 — 墙（圆与方格最近点）", "算子弹圆心到墙格矩形的最近点距离；先试横着走、再试竖着走，哪边撞墙就反转哪边速度。", CYAN),
        ("子弹 — 坦克（两圆相交）", "两圆心距离 ≤ 4.5 + 10 像素就算打中，扣 10 点血并冒出火花；比较距离平方省去开方。", RED),
    ]
    for i, (title, body, accent) in enumerate(collision_cards):
        y = 1.48 + i * 1.38
        add_rect(slide, 0.62, y, 5.75, 1.20, PANEL, BORDER, True, 0.9)
        add_rect(slide, 0.62, y + 0.16, 0.06, 0.88, accent, None, True)
        add_text(slide, 0.88, y + 0.13, 5.20, 0.30, title, 15, TEXT, True)
        add_text(slide, 0.88, y + 0.48, 5.28, 0.62, body, 10.5, MUTED, line_spacing=1.15)

    code_panel(slide, 6.62, 1.48, 6.06, 2.38, [
        "// Collision.cpp: 每次最多走 2.5px，走完一小步立刻查护盾和命中",
        "while (remaining > 1e-4f) {",
        "  float step = std::min(remaining, kCollisionStepPx); // 2.5 px",
        "  if (maze.CircleHitsWall(nx, r)) hitX = true; else pos.x = nx.x;",
        "  if (maze.CircleHitsWall(ny, r)) hitY = true; else pos.y = ny.y;",
        "  if (hitX) { vel.x = -vel.x; ++bounceCount; }",
        "  if (hitY) { vel.y = -vel.y; ++bounceCount; }",
        "  if (bounceCount > maxBounces || !afterStep()) break;",
        "}",
    ], CYAN, 9.8)

    add_rect(slide, 6.62, 4.02, 6.06, 1.46, PANEL_2, BORDER, True, 0.9)
    add_text(slide, 6.86, 4.16, 5.5, 0.30, "反弹自伤规则（BulletCanHurtTank）", 15, AMBER, True)
    add_text(slide, 6.86, 4.52, 5.62, 0.86,
             "return tankIndex != owner || bounced;\n"
             "刚出炮口的子弹（还没反弹）不会伤到自己；一旦撞过墙或被对方精准弹回，bounced 变成 true，飞回来就会打伤自己。",
             10.8, TEXT, line_spacing=1.22)

    chips = [("2.5 px 小步", CYAN), ("0–50 次反弹", AMBER), ("每小步查护盾", GREEN), ("编译期防跨盾验证", PURPLE)]
    for i, (label, color) in enumerate(chips):
        chip(slide, 0.62 + i * 3.08, 5.88, 2.55, label, color, BG, 11.2)
    add_text(slide, 0.64, 6.40, 12.0, 0.34,
             "GameProfile.h 用 static_assert 保证：子弹小步 2.5 px + 坦克一步 2.67 px ≤ 护盾厚度 6.2 px，迎面绝对不会漏判。", 11.2, MUTED)
    add_footer(slide, 10)
    add_notes(slide,
              "【成员 A · 约 0:50】接下来看 Collision 碰撞与反弹。碰撞分三类：坦克靠检查目标格是否空闲防撞墙和防对穿；"
              "子弹撞墙用圆心到墙格最近点判断；子弹打坦克看两圆心距离是否小于等于 14.5 像素。"
              "子弹飞得很快，每秒 360 像素，如果一步算完很容易穿墙，甚至直接跨过 6.2 像素厚的正面护盾。"
              "所以我们在 AdvanceBulletWithBounce 里把路程拆成每次不超过 2.5 像素的小步：先试横着走、再试竖着走，"
              "哪个方向撞墙就反向哪个方向的速度，撞墙角就两个方向一起反转；而且每走完一小步都立刻通过回调函数查一次护盾和命中。"
              "我们还在 GameProfile.h 里写了编译期检查，从数学上保证子弹加坦克一步的距离不会超过护盾厚度。"
              "自伤也很清楚：没反弹过的子弹不伤自己，撞墙或被弹回后再飞回来就会伤自己。")

    # ------------------------------------------------------------------
    # P11 正面防御与精准反弹（成员 A）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 11, "10  /  GUARD & PARRY", "正面防御与精准反弹：只护车头前方 1/5 格", "主讲 A")
    add_picture(slide, "guard_normal_card.png", 0.55, 1.40, 5.45, 3.60)
    add_picture(slide, "guard_perfect_card.png", 6.68, 1.40, 5.45, 3.60)
    add_text(slide, 0.68, 5.04, 5.2, 0.28, "普通防御 · 按住举盾，正面只扣一半血（5 点）并挡掉子弹", 11.8, AMBER, True)
    add_text(slide, 6.80, 5.04, 5.3, 0.28, "精准防御 · 刚按下 0.2 秒内挡中：不扣血，把子弹原路弹回", 11.8, CYAN, True)
    guard_stats = [
        ("正面 1/5 格", "车头前方 10–16.2 px · 侧后方无效", GREEN),
        ("10 / 5 / 0", "直接打中 / 普通防御 / 精准防御", AMBER),
        ("0.20 秒窗口", "刚按下防御键开启 · 0.05–0.50 秒可调", CYAN),
    ]
    for i, (number, caption, accent) in enumerate(guard_stats):
        x = 0.62 + i * 4.18
        add_rect(slide, x, 5.44, 3.92, 0.92, PANEL, BORDER, True, 0.85)
        add_text(slide, x + 0.20, 5.54, 3.5, 0.34, number, 16.5, accent, True, name="Segoe UI")
        add_text(slide, x + 0.20, 5.92, 3.55, 0.28, caption, 10.2, MUTED)
    add_text(slide, 0.64, 6.54, 12.0, 0.30,
             "ResolveContact 只拦截正飞向坦克的子弹；弹回后会把子弹往外推到安全距离，并跳过同一小步的车体扣血。",
             11.0, MUTED)
    add_footer(slide, 11)
    add_notes(slide,
              "【成员 A · 约 0:45】再看我们扩展的正面防御玩法。InGuardZone 把子弹位置换算到坦克的前后、左右方向："
              "只有落在车头正前方 1/5 格（约 6.2 像素厚）的窄带里，并且子弹正朝坦克飞来，防御才会生效；"
              "从侧面或背后打来的子弹挡不住。按住防御键会一直保持普通防御，把 10 点伤害减半为 5 点并消除子弹。"
              "如果在刚刚按下防御键后的 0.2 秒内挡到子弹，就会触发精准防御：不仅一点血不扣，还会把子弹直接反转弹回去，"
              "记一次反弹、置为可自伤，同时把子弹往外推出安全距离，避免同一小步里又误判成打中车身。")

    # ------------------------------------------------------------------
    # P12 电脑坦克决策与防反流程（成员 A -> 交接回 B）
    # ------------------------------------------------------------------
    slide = new_slide(prs, with_background=False)
    add_picture(slide, "flow_ai_dark.png", 0, 0, SW, SH)
    add_page_badge(slide, 12, "主讲 A")
    add_notes(slide,
              "【成员 A · 约 0:40】最后看 GameAi.cpp 里的电脑思考过程。每一步先检查双方是否活着，"
              "如果电脑和玩家在同一行或同一列且中间没墙，它就立刻转头瞄准，等开局 0.75 秒或每次 0.38 秒的反应间隔到了就开火；"
              "如果互相看不到，就用 A* 算最短路一步步靠过来。除此之外，电脑每步还会扫描场上所有飞向自己正前方的子弹——"
              "不管是不是玩家打的，连它自己反弹回来的子弹也会防。每颗子弹只抽一次签，结果直接存在子弹上："
              "默认 20% 精准弹回、70% 普通挡一半，剩下 10% 不防。我负责的核心逻辑部分就讲到这里，下面交回给成员 B 讲画面、设置和测试。")

    # ------------------------------------------------------------------
    # P13 Renderer 画面绘制与 UiLayout（成员 B）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 13, "12  /  RENDERER & UI", "画面绘制与按钮布局：画得好看，点得准确", "主讲 B")
    add_picture(slide, "menu_card.png", 0.52, 1.40, 5.85, 3.92)
    add_picture(slide, "game_pvp_card.png", 6.82, 1.40, 5.85, 3.92)
    add_text(slide, 0.62, 5.44, 5.75, 0.56,
             "UiLayout 共用一套坐标：菜单、设置和弹窗都按 1000×680 设计，\n"
             "画到 1300×884 窗口时放大 1.3 倍，判断鼠标点击时除以 1.3，绝不会点偏。", 10.6, MUTED, line_spacing=1.2)
    add_text(slide, 6.92, 5.44, 5.75, 0.56,
             "render/ 拆成 5 个模块：MenuScene 启动时代码画主菜单落日坦克插画，\n"
             "RendererBattle 依次画棋盘、A* 路线、子弹、坦克护盾、粒子、十等分血条和键位提示。", 10.4, MUTED, line_spacing=1.2)
    chip(slide, 0.62, 6.22, 2.35, "代码绘制落日插画", CYAN, BG, 11.2)
    chip(slide, 3.15, 6.22, 2.35, "十等分血条示半伤", AMBER, BG, 11.2)
    chip(slide, 6.92, 6.22, 2.55, "画按钮与点击同坐标", PURPLE, BG, 11.2)
    chip(slide, 9.68, 6.22, 2.55, "三阵营配色 + 队徽", GREEN, BG, 11.2)
    add_footer(slide, 13)
    add_notes(slide,
              "【成员 B · 约 0:30】接下来由我介绍画面、设置和测试部分。render 目录按场景拆成主菜单插画、"
              "战局、设置弹窗和公共画图工具。主菜单的落日坦克背景由 MenuScene.cpp 在启动时直接用代码分层画好并存下来；"
              "战场里用颜色加队徽区分玩家一、玩家二和电脑，顶部血条分成十段，能清楚看出普通防御扣的半格血。"
              "为了让每个按钮“看到哪就点到哪”，UiLayout 把所有按钮位置统一定义在 1000×680 基准画布上，"
              "显示时放大 1.3 倍，鼠标点进来再除以 1.3，改布局只改一处就不会错位。")

    # ------------------------------------------------------------------
    # P14 Settings 配置与安全保存（成员 B）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 14, "13  /  SETTINGS", "设置界面与配置文件：12 个键位、6 项参数、安全保存", "主讲 B")
    add_picture(slide, "settings_card.png", 0.48, 1.48, 5.80, 4.06)
    add_text(slide, 0.60, 5.67, 5.6, 0.36, "点按键框后再按新键即可改绑；Esc 取消，同玩家重复键自动拒绝", 11.0, MUTED)
    settings_rows = [
        ("12 个键位", "双人各 6 键：移动 / 开火 / 防御", CYAN),
        ("20–300 HP", "最大生命值，默认 100，每次调 10", GREEN),
        ("0.05–0.50 秒", "精准防御时间，默认 0.20 秒", CYAN),
        ("0–50 次", "子弹最多反弹次数，默认 28 次", AMBER),
        ("100–1500 ms", "连续发射间隔，默认 250 ms", AMBER),
        ("70% / 20%", "电脑普通 / 精准防御概率可调", PURPLE),
    ]
    for i, (number, caption, accent) in enumerate(settings_rows):
        col = i % 2
        row = i // 2
        x = 6.55 + col * 3.02
        y = 1.48 + row * 1.34
        add_rect(slide, x, y, 2.84, 1.15, PANEL, BORDER, True, 0.9)
        add_text(slide, x + 0.18, y + 0.13, 2.46, 0.36, number, 16.0, accent, True, name="Segoe UI")
        add_text(slide, x + 0.18, y + 0.55, 2.52, 0.50, caption, 9.8, MUTED, line_spacing=1.08)
    add_text(slide, 6.56, 5.62, 5.95, 0.66,
             "保存时先写临时文件确认无误再替换 tankwar.cfg，不会写坏旧配置；\n读取时若某玩家键位冲突，只恢复该玩家默认键，不影响另一人。",
             10.6, TEXT, line_spacing=1.28)
    add_footer(slide, 14)
    add_notes(slide,
              "【成员 B · 约 0:25】设置页面支持两位玩家共 12 个键位自由改绑，并能调节血量、开火间隔、"
              "反弹次数、精准防御时间、电脑防御概率和 A* 路径开关。所有数值的范围和默认值由 GameProfile.h 统一管着，"
              "不会出现界面显示和实际生效对不上的情况。保存配置文件时，先写临时文件成功后再替换 tankwar.cfg，"
              "读文件时万一某位玩家键位填错了，也只重置那一位，不会把别人调好的设置清掉。")

    # ------------------------------------------------------------------
    # P15 画面流畅度优化：15 → 58 FPS（成员 B）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 15, "14  /  PERFORMANCE", "流畅度优化：把帧率从 15 FPS 提到 58 FPS", "主讲 B")
    add_text(slide, 0.68, 1.48, 5.9, 0.36, "实测帧率（1300×884 窗口，日志记录）", 13.5, TEXT, True)
    add_text(slide, 0.68, 2.10, 1.8, 0.35, "优化前", 13, MUTED, True)
    add_rect(slide, 2.20, 2.10, 1.05, 0.36, RED, None, True)
    add_text(slide, 3.40, 2.10, 2.1, 0.35, "约 15–18 FPS", 13, RED, True)
    add_text(slide, 0.68, 2.88, 1.8, 0.35, "优化后", 13, MUTED, True)
    add_rect(slide, 2.20, 2.88, 3.12, 0.36, GREEN, None, True)
    add_text(slide, 5.45, 2.88, 1.2, 0.35, "52–58 FPS", 11.5, GREEN, True)
    add_text(slide, 0.68, 3.48, 4.7, 0.5, "≈ 60 ms / 帧", 26, RED, True, name="Segoe UI")
    add_text(slide, 0.68, 4.10, 4.7, 0.5, "≈ 18 ms / 帧", 26, GREEN, True, name="Segoe UI")
    add_rect(slide, 0.62, 4.88, 5.72, 1.34, PANEL, BORDER, True, 0.9)
    add_text(slide, 0.84, 5.02, 5.2, 0.30, "原来为什么卡", 15, AMBER, True)
    add_text(slide, 0.84, 5.38, 5.25, 0.68,
             "第一版每帧都在重画整张背景网格和几百块立体墙壁，而且每画一行字就反复创建字体、切换画布，CPU 忙不过来。",
             11.0, MUTED, line_spacing=1.18)
    methods = [
        ("01  静态画面提前画好存起来", "主菜单插画、游戏底图启动时各画一次；迷宫墙块每局只在开局画一次存进 mazeCache_，对局中直接贴图。", CYAN),
        ("02  文字攒起来一次画完", "同一层里的文字先放进列表，画完图形后只取一次画布，配合缓存好的 GDI 字体一次性全部写完。", AMBER),
        ("03  内存画完整张图再显示", "整帧先画到内存位图，再用 SetDIBitsToDevice 一次复制到窗口，既提速又消除了画面闪烁。", GREEN),
    ]
    for i, (head, body, accent) in enumerate(methods):
        y = 1.48 + i * 1.50
        add_rect(slide, 6.62, y, 6.06, 1.30, PANEL, BORDER, True, 0.9)
        add_text(slide, 6.86, y + 0.14, 4.8, 0.32, head, 15.2, accent, True)
        add_text(slide, 6.86, y + 0.52, 5.55, 0.68, body, 10.6, MUTED, line_spacing=1.16)
    add_footer(slide, 15)
    add_notes(slide,
              "【成员 B · 约 0:35】画面流畅度是我们攻克的最大难题。第一版在大窗口下只有 15 到 18 帧，明显卡顿，"
              "原因就是每帧都在重画背景和几百个墙块，而且每写一行字都反复切换画布。"
              "我们做了三项改进：第一，把不会动的背景、主菜单插画和当局限定的迷宫墙提前画成图片存着，对局时直接贴上去；"
              "第二，把这一层要写的文字先存进清单，图形画完后再一次性用缓存好的 GDI 字体批量写出来；"
              "第三，整帧在内存里画完再一次复制到窗口。改完以后，实测帧率稳定在 52 到 58 帧。")

    # ------------------------------------------------------------------
    # P16 75 项自动检查与真实窗口测试（成员 B）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 16, "15  /  TESTING", "三层测试验证：75 项自动检查 + 真窗口脚本 + 帧率日志", "主讲 B")
    stat_card(slide, 0.62, 1.46, 2.88, 1.22, "75/75", "内置自动检查全通过", GREEN, 28, 11.0)
    stat_card(slide, 3.68, 1.46, 2.88, 1.22, "40", "随机迷宫连通且无窄缝", CYAN, 28, 11.0)
    stat_card(slide, 6.74, 1.46, 2.88, 1.22, "180", "A* 与最短步数逐格核对", AMBER, 28, 11.0)
    stat_card(slide, 9.80, 1.46, 2.88, 1.22, "8", "模拟玩家完整对局通关", PURPLE, 28, 11.0)
    add_rect(slide, 0.62, 2.94, 5.90, 3.34, PANEL, BORDER, True, 0.9)
    add_text(slide, 0.86, 3.12, 5.2, 0.34, "第一层：内置 75 项自动检查（--selftest）", 16.0, CYAN, True)
    add_paragraphs(slide, 0.86, 3.58, 5.35, 2.55, [
        "模板数学、设置边界、错误文件保护与读写核对",
        "40 张迷宫连通性检查，并故意造窄缝验证检查器没失效",
        "180 组 A* 最短路、圆碰撞、反弹、自伤、防反与转向移动",
        "8 场 AutoPilot 完整对局，确认不卡死、不超子弹上限",
        "新增 12 项细查：50ms 步进等价、防跨盾、子弹记忆保留",
    ], 11.4, MUTED, GREEN, spacing=1.12, space_after=6)
    add_rect(slide, 6.82, 2.94, 5.86, 3.34, PANEL, BORDER, True, 0.9)
    add_text(slide, 7.06, 3.12, 5.2, 0.34, "第二/三层：模拟真窗口操作与帧率记录", 16.0, AMBER, True)
    add_paragraphs(slide, 7.06, 3.58, 5.35, 2.55, [
        "gui_smoke_test.ps1 打开真实游戏窗口，自动发鼠标和按键",
        "实测菜单切换、暂停继续、设置页点选与按键修改",
        "把开火改 F、防御改 G、反弹改 29，检查配置文件写入正确",
        "同时开启性能日志，全程记录各个界面的真实帧率",
    ], 11.6, MUTED, GREEN, spacing=1.16, space_after=8)
    add_rect(slide, 0.62, 6.46, 12.06, 0.38, PANEL_2, BORDER, True, 0.7)
    add_text(slide, 0.80, 6.53, 11.7, 0.24, "验证记录：docs/selftest_report.txt  ·  tests/gui_smoke_test.ps1  ·  docs/perf_gui.log  ·  docs/测试记录.md", 10.8, FAINT)
    add_footer(slide, 16)
    add_notes(slide,
              "【成员 B · 约 0:30】为了确保每次改完代码都不出暗病，我们做了三层测试。"
              "第一层是程序自带的 75 项自动检查，不用开窗口就能在一秒内跑完，涵盖 40 张随机迷宫、180 组 A* 寻路、"
              "反弹自伤、正面防御、点按转向、8 场完整模拟对局，还专门测了电脑卡顿 50 毫秒和正常跑 3 帧结果是否完全一样，"
              "以及高速子弹会不会跨过护盾。第二层用 PowerShell 脚本打开真窗口自动点按钮、改键并核对配置文件；"
              "第三层用日志记录真实帧率。")

    # ------------------------------------------------------------------
    # P17 开发排坑复盘（成员 B）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 17, "16  /  LESSONS", "开发踩过的三个坑，以及怎么解决", "主讲 B")
    pitfalls = [
        ("01  出生点刷进墙里", "筛选后的候选出生点列表变短了，却不小心沿用了原来的随机范围，导致第二辆坦克越界落进墙里。",
         "按候选列表真实长度单独取随机数，并用统一算法 RandomIndex 保证不同编译器表现一致。", RED),
        ("02  子弹跨盾与双人死锁", "早期子弹按大步移动偶尔跨过 6.2 px 护盾；双人子弹互撞又会导致同步对射永远分不出胜负。",
         "改为每 2.5 px 小步即刻检查护盾、用编译检查锁死步长；回归三类核心碰撞取消子弹互撞。", AMBER),
        ("03  首版只有 15 帧", "最初 1300×884 窗口仅 15–18 FPS，逐帧重画墙壁和逐行画文字拖垮了速度。",
         "做好背景/迷宫图片缓存、文字批量绘制和整帧内存复制，最终稳定到 52–58 FPS。", CYAN),
    ]
    for i, (title, problem, fix, accent) in enumerate(pitfalls):
        y = 1.48 + i * 1.68
        add_rect(slide, 0.62, y, 12.06, 1.42, PANEL, BORDER, True, 0.9)
        add_rect(slide, 0.62, y + 0.20, 0.06, 1.02, accent, None, True)
        add_text(slide, 0.88, y + 0.15, 2.8, 0.38, title, 16.5, accent, True)
        add_text(slide, 3.75, y + 0.15, 8.55, 0.48, "遇到的问题：" + problem, 11.2, MUTED, line_spacing=1.14)
        add_text(slide, 3.75, y + 0.76, 8.55, 0.44, "解决办法：" + fix, 11.2, TEXT, line_spacing=1.14)
    add_footer(slide, 17)
    add_notes(slide,
              "【成员 B · 约 0:25】开发中最有收获的是解决这三个问题，而且都是靠自动测试提前抓出来的："
              "第一，第二辆坦克出生点偶尔刷进墙里，查出来是随机范围没跟着候选列表缩小，修完后统一封装了取下标函数；"
              "第二，早期大步移动偶尔会直接跨过护盾，改成每 2.5 像素小步检测并加了固定 60Hz 步长，同时去掉子弹互撞解决了双人僵局；"
              "第三就是通过缓存和文字批处理把帧率从 15 帧拉到了 58 帧。")

    # ------------------------------------------------------------------
    # P18 开发过程与双人分工（成员 B）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 18, "17  /  TEAMWORK", "开发协作方式与双人分工", "主讲 B")
    add_rect(slide, 0.62, 1.50, 5.85, 4.78, PANEL, BORDER, True, 0.9)
    add_text(slide, 0.88, 1.68, 4.8, 0.36, "辅助工具与人工把关", 18.5, CYAN, True)
    add_text(slide, 0.88, 2.08, 5.3, 0.32, "工具帮助加快起草 · 成员逐行核对 · 全部经测试验证", 11.2, MUTED)
    ai_items = [
        ("梳理需求", "对照课程任务书列全功能清单和检查要点"),
        ("编写初稿", "辅助起草类框架、算法、界面排版和注释整理"),
        ("完善测试", "补齐 75 项自动检查、真窗口脚本与帧率记录"),
        ("整理材料", "用脚本统一生成配图、报告和同步的答辩讲稿"),
    ]
    for i, (head, body) in enumerate(ai_items):
        y = 2.56 + i * 0.82
        add_circle(slide, 0.88, y + 0.02, 0.28, PANEL_2, CYAN, 0.8)
        add_text(slide, 0.88, y + 0.025, 0.28, 0.22, str(i + 1), 10, CYAN, True, PP_ALIGN.CENTER, name="Segoe UI")
        add_text(slide, 1.28, y - 0.02, 1.30, 0.3, head, 12.2, TEXT, True)
        add_text(slide, 2.58, y - 0.02, 3.65, 0.55, body, 10.5, MUTED, line_spacing=1.13)
    add_text(slide, 0.88, 5.90, 5.35, 0.32, "把关标准：每次修改都必须本地编译通过、75 项全绿、真窗口实测正常", 10.0, GREEN, True)

    add_rect(slide, 6.72, 1.50, 5.96, 4.78, PANEL, BORDER, True, 0.9)
    add_text(slide, 6.98, 1.68, 5.2, 0.36, "双人模块分工（汇报各约 6 分钟）", 18.5, AMBER, True)
    add_text(slide, 6.98, 2.08, 5.4, 0.32, "按核心玩法与外围算法/界面清晰划分，提交前填写姓名学号", 10.5, MUTED)

    roles = [
        ("A", CYAN, "成员 A · 核心窗口、对局与碰撞系统（约 6 分钟）",
         "姓名：________   学号：________\n"
         "负责：main.cpp、app/（窗口主循环与输入）、game/（固定步长、\n"
         "      坦克/子弹/粒子与电脑思考）、world/Collision（碰撞反弹防御）"),
        ("B", AMBER, "成员 B · 架构、迷宫寻路、画面与测试（约 6 分钟）",
         "姓名：________   学号：________\n"
         "负责：common/（参数约束、模板与配置）、world/Maze（迷宫与 A*）、\n"
         "      render/（画面、插画与流畅度优化）、testing/（75 项自测）"),
    ]
    for i, (label, accent, head, work) in enumerate(roles):
        y = 2.58 + i * 1.72
        add_rect(slide, 6.98, y, 5.44, 1.50, PANEL_2, accent, True, 0.9)
        add_circle(slide, 7.14, y + 0.16, 0.34, PANEL, accent, 0.9)
        add_text(slide, 7.14, y + 0.18, 0.34, 0.22, label, 10.5, accent, True, PP_ALIGN.CENTER, name="Segoe UI")
        add_text(slide, 7.60, y + 0.14, 4.72, 0.30, head, 11.8, accent, True)
        add_text(slide, 7.16, y + 0.56, 5.14, 0.86, work, 10.0, TEXT, line_spacing=1.24)
    add_footer(slide, 18)
    add_notes(slide,
              "【成员 B · 约 0:20】开发里我们借助 AI 工具加快了框架起草、测试编写和文档整理，"
              "但每一处改动都经过我们自己读懂核对、本地编译，并用 75 项自动检查和真窗口脚本严格把关。"
              "右侧是两位同学的分工：成员 A 负责 App、Game、坦克子弹和碰撞防御；"
              "我负责架构、迷宫寻路、画面优化、设置和测试，两人工作量和讲解时间基本均等。")

    # ------------------------------------------------------------------
    # P19 总结与后续计划（成员 B）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 19, "18  /  SUMMARY", "已完成内容与后续改进计划", "主讲 B")
    add_rect(slide, 0.62, 1.50, 6.05, 4.86, PANEL, BORDER, True, 0.9)
    add_text(slide, 0.88, 1.67, 4.8, 0.36, "目前已经完成", 19, GREEN, True)
    done = [
        "人机 / 双人同屏完整对局，支持自动暂停与战绩结算",
        "35×24 随机房间迷宫，通道宽 ≥ 2 格，出生无直视",
        "A* 最短路径、直线瞄准射击、全弹种概率防御电脑",
        "固定 60Hz 更新 + 2.5 px 小步防穿墙/防跨盾与精准反弹",
        "轻点转向 / 长按 0.2 秒移动 + 12 键位与 6 项设置安全保存",
        "代码绘制主菜单插画 + 图片缓存与文字批处理（52–58 FPS）",
        "75 项内置自动检查全通过 + 真窗口脚本 + 帧率日志",
    ]
    for i, item in enumerate(done):
        y = 2.16 + i * 0.58
        add_text(slide, 0.92, y, 0.3, 0.28, "✓", 14, GREEN, True, name="Segoe UI")
        add_text(slide, 1.30, y, 5.1, 0.34, item, 11.0, TEXT)
    add_rect(slide, 6.95, 1.50, 5.74, 4.86, PANEL, BORDER, True, 0.9)
    add_text(slide, 7.20, 1.67, 4.8, 0.36, "后续可以继续完善", 19, AMBER, True)
    future = [
        "支持窗口自由缩放和自定义关卡编辑器",
        "增加可打碎的墙体、加速/护盾道具和不同武器",
        "增加简单/普通/困难多档电脑难度",
        "加入开火、撞墙、弹反和爆炸音效与背景音乐",
        "扩展局域网联机对战与对局录像回放",
    ]
    for i, item in enumerate(future):
        y = 2.22 + i * 0.64
        add_text(slide, 7.20, y, 0.3, 0.28, "→", 14, AMBER, True, name="Segoe UI")
        add_text(slide, 7.58, y, 4.8, 0.34, item, 11.5, TEXT)
    add_rect(slide, 0.62, 6.46, 12.06, 0.38, PANEL_2, BORDER, True, 0.7)
    add_text(slide, 0.80, 6.53, 11.7, 0.24,
             "因为游戏规则和画面绘制已经拆干净，后续加新武器、道具或联机时不用推翻现有界面代码。", 10.5, MUTED)
    add_footer(slide, 19)
    add_notes(slide,
              "【成员 B · 约 0:15】总结一下，我们交付了一款能直接玩、能自定义参数、也能自动检验的单机坦克大战，"
              "帧率稳定在 52 到 58 帧，75 项自动检查全部通过。以后还可以继续加上关卡编辑、可破坏墙壁、音效和局域网联机。")

    # ------------------------------------------------------------------
    # P20 现场演示与 Q&A（两人协作）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_rect(slide, 0.54, 1.18, 0.065, 0.7, GREEN)
    add_text(slide, 0.80, 1.06, 6.3, 0.34, "19  /  LIVE DEMO & Q&A", 11, GREEN, True, name="Segoe UI")
    add_text(slide, 0.80, 1.42, 7.0, 0.78, "现场演示（约 1.5 分钟）", 38, TEXT, True)
    add_text(slide, 0.80, 2.20, 6.8, 0.42, "两人配合按顺序演示核心功能，随后请各位老师提问", 14, MUTED)
    demo = [
        ("01", "启动与设置", "【成员 B】打开 TankWar.exe，展示主菜单、开 A* 路线、改绑 F/G 与反弹次数 29 并保存"),
        ("02", "人机对战", "【成员 A】按 M 进入，演示随机迷宫、电脑 A* 路线、轻点转向 / 长按移动和连发射击"),
        ("03", "反弹与防御", "【成员 A】演示撞墙反弹、正面举盾减半伤害、精准反弹光效与 Esc 暂停"),
        ("04", "双人与结算", "【成员 B】回菜单按 Q 进入双人对战，展示十等分血条、实时 FPS 和最终结算界面"),
    ]
    for i, (num, title, body) in enumerate(demo):
        y = 2.80 + i * 0.94
        accent = CYAN if "成员 A" in body else AMBER
        add_rect(slide, 0.78, y, 7.12, 0.78, PANEL, BORDER, True, 0.8)
        add_rect(slide, 0.78, y + 0.14, 0.055, 0.50, accent, None, True)
        add_text(slide, 0.96, y + 0.22, 0.45, 0.28, num, 12, accent, True, name="Segoe UI")
        add_text(slide, 1.44, y + 0.18, 1.25, 0.34, title, 13.5, TEXT, True)
        add_text(slide, 2.72, y + 0.14, 5.05, 0.54, body, 10.2, MUTED, line_spacing=1.18)

    add_rect(slide, 8.20, 1.50, 4.45, 4.94, PANEL, BORDER, True, 1.0)
    add_text(slide, 8.48, 1.78, 3.7, 0.45, "Q  &  A", 30, CYAN, True, name="Segoe UI")
    add_text(slide, 8.48, 2.48, 3.8, 0.5, "谢谢各位老师！", 23, TEXT, True)
    add_text(slide, 8.48, 3.16, 3.85, 1.55,
             "欢迎各位老师提问：\n"
             "· 成员 A：窗口主循环、固定步长对局、\n"
             "  坦克/子弹、碰撞反弹、防御与电脑 AI\n"
             "· 成员 B：迷宫生成与 A*、画面优化、\n"
             "  配置文件与 75 项自动测试",
             11.4, MUTED, line_spacing=1.35)
    add_text(slide, 8.48, 5.36, 3.7, 0.36, "TANK WAR  /  TOPIC 05", 11, AMBER, True, name="Segoe UI")
    add_text(slide, 8.48, 5.72, 3.7, 0.32, "2026.12  ·  双人答辩版", 11, FAINT, name="Segoe UI")
    add_page_badge(slide, 20, "双人协作")

    add_notes(slide,
              "【两人协作 · 约 1:30（各 0:45）】下面我们做约 1 分半钟的现场演示。\n"
              "【成员 B（0:45）】先启动 TankWar.exe 展示主菜单，点进设置页打开 A* 路径显示，"
              "把玩家一开火键改成 F、防御键改成 G、子弹反弹次数改成 29 并保存；"
              "后面还会返回菜单按 Q 演示双人同屏对战，并带老师看十等分血条、实时 FPS 和结算统计。\n"
              "【成员 A（0:45）】在人机对战里演示随机迷宫、电脑自动找路，先轻点方向键只转头，再长按 0.2 秒起步移动；"
              "接着演示连续射击、子弹撞墙反弹，重点展示正面举盾减半伤害和精准反弹光效，再按 Esc 展示暂停。\n"
              "【合】我们的汇报和演示就到这里，谢谢各位老师，欢迎提问！")

    output = output_path if output_path is not None else (DOCS / "答辩PPT.pptx")
    prs.save(output)
    print(f"Saved {output} with {len(prs.slides)} slides")
    return output


if __name__ == "__main__":
    import sys
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    build(target)
