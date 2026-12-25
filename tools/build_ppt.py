# 生成课程答辩幻灯片（双人 12 分钟答辩版）。
# 统一使用深蓝、青绿和琥珀色，让游戏截图、架构图和代码逻辑面板保持一致的视觉语言。
# 分工结构：
#   - 成员 A：App、Game、Tank/Bullet、Collision（含正面防御与 AI 决策调度）
#   - 成员 B：项目概览与技术路线、系统架构、Maze/A*、Renderer/UiLayout、Settings、性能、测试与总结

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


def add_footer(slide, number: int, section: str = "TANK WAR  ·  课题 5  ·  双人答辩（12 min）") -> None:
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


def code_panel(slide, x, y, w, h, lines, accent=CYAN, font_size=11.5) -> None:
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


def build() -> None:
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
    add_text(slide, 0.98, 5.32, 5.5, 0.32, "成员 A：App 宿主 · Game 仿真 · Tank / Bullet · Collision & 防反", 11, CYAN, True)
    add_text(slide, 0.98, 5.76, 5.5, 0.32, "成员 B：架构 · Maze & A* · Renderer / Settings · 性能 & 测试", 11, AMBER, True)

    add_text(slide, 0.80, 6.62, 6.2, 0.35, "可运行成品  /  63 项自动测试  /  现场双人演示", 12, FAINT, name="Segoe UI")

    add_rect(slide, 7.13, 1.26, 5.73, 4.28, PANEL, BORDER, True, 1.0)
    add_picture(slide, "menu_card.png", 7.32, 1.43, 5.36, 3.75)
    add_text(slide, 7.35, 5.35, 5.2, 0.34, "主菜单：人机 / 双人模式、设置与“按 M 开始”", 12, MUTED)
    chip(slide, 7.35, 5.92, 1.85, "2 种对战模式", CYAN)
    chip(slide, 9.35, 5.92, 1.55, "A* 自动寻路", AMBER)
    chip(slide, 11.05, 5.92, 1.35, "63 项测试", GREEN)
    add_page_badge(slide, 1, "主讲 B")

    add_notes(slide,
              "【成员 B · 约 0:20】各位老师好，我们小组汇报“单机版坦克大战游戏设计与实现”，"
              "采用 C++17 与 Win32、GDI/GDI+ 开发。本次双人答辩共 12 分钟，两人各约 6 分钟："
              "我负责架构、迷宫寻路、渲染性能与测试验证；搭档成员 A 负责 App、Game、Tank/Bullet 和 Collision 核心逻辑。")

    # ------------------------------------------------------------------
    # P02 项目概览与需求覆盖（成员 B）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 2, "01  /  OVERVIEW & REQUIREMENTS", "两种模式、十项基础需求与四项扩展机制", "主讲 B")
    stat_card(slide, 0.62, 1.46, 2.86, 1.20, "2", "对战模式：人机 / 双人", CYAN, 28, 10.5)
    stat_card(slide, 3.66, 1.46, 2.86, 1.20, "35×24", "随机迷宫 · 墙距 ≥ 2", AMBER, 27, 10.5)
    stat_card(slide, 6.70, 1.46, 2.86, 1.20, "A*", "最短路径 + 视线开火", GREEN, 28, 10.5)
    stat_card(slide, 9.74, 1.46, 2.94, 1.20, "63/63", "内置自动检查通过", PURPLE, 27, 10.5)

    add_rect(slide, 0.62, 2.84, 5.90, 3.96, PANEL, BORDER, True, 0.9)
    add_text(slide, 0.84, 2.98, 5.4, 0.34, "课程 10 项核心需求 + 本轮扩展机制", 15.5, TEXT, True)
    req_left = [
        "01 人机对战（M） / 02 双人对战（Q）",
        "03 35×24 随机迷宫（31 px 格）",
        "04 HUD 中央实时 FPS 显示",
        "05 矢量坦克绘制（P1 / P2 / AI 配色）",
        "06 连续射击 + 0–50 次撞墙反弹",
        "07 墙 / 坦克 / 反弹自伤三类碰撞",
        "08 A* 寻路 + 直线视线自动开火",
        "09 键鼠交互 + 10 键位与参数设置",
    ]
    add_paragraphs(slide, 0.84, 3.40, 5.45, 2.55, req_left, 11.2, MUTED, CYAN, spacing=1.08, space_after=4)
    add_rect(slide, 0.82, 6.02, 5.50, 0.60, PANEL_2, AMBER, True, 0.8)
    add_text(slide, 0.96, 6.08, 5.24, 0.48,
             "扩展：可调生命(20–300) · 正面 1/5 格防御与精准弹反\nAI 全弹种概率防御 · 方向键点按转向 / 长按 0.2s 移动",
             10.2, AMBER, True, line_spacing=1.18)

    add_rect(slide, 6.70, 2.84, 5.98, 3.96, PANEL, BORDER, True, 1.0)
    add_picture(slide, "game_ai_card.png", 6.84, 2.95, 5.70, 3.45)
    add_text(slide, 6.86, 6.46, 5.65, 0.28, "实机运行：人机对战与青色 A* 路径（支持设置开关）", 10.5, MUTED)
    add_footer(slide, 2)
    add_notes(slide,
              "【成员 B · 约 0:30】项目覆盖课程全部十项核心需求：人机与双人模式、35×24 随机迷宫、实时 FPS、"
              "矢量坦克、连续射击与反弹、三类碰撞、A* 寻路、键鼠输入和设置落盘。"
              "我们还扩展了 20 到 300 点可调生命、正面 1/5 格防御与精准弹反、AI 概率防御，"
              "以及方向键点按转向、长按 0.2 秒或同向起步的操作手感。")

    # ------------------------------------------------------------------
    # P03 技术路线与泛型基础（成员 B）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 3, "02  /  TECH STACK & TEMPLATES", "技术路线：C++17 + Win32 + 泛型基础层", "主讲 B")
    columns = [
        ("语言与泛型工具", CYAN, [
            "C++17 · 命名空间 tw、类与结构体封装",
            "TemplateUtils.h：Vec2T<T> 二维向量模板",
            "Matrix2D<T> 行主序二维矩阵（墙格/BFS/闭表）",
            "ClampValue<T> / LerpValue<T> 通用数值工具",
        ]),
        ("平台与图形栈", AMBER, [
            "Win32 API：窗口、消息泵与 GetAsyncKeyState",
            "GDI+：抗锯齿棋盘、坦克、弹道、粒子与护盾",
            "GDI：缓存字体 + 批处理文字 + SetDIBitsToDevice",
            "DWM 深色标题栏 + VS2022 / MinGW 双构建",
        ]),
        ("算法与工程验证", GREEN, [
            "Maze：2×2 房间 DFS、BFS 距离场、A* 最短路",
            "Collision：圆-矩形、2.5 px 子步、正面防御带",
            "SelfTest：无头 63 项自动检查（--selftest）",
            "离线截图（--capture）+ 真窗脚本 + FPS 日志",
        ]),
    ]
    for i, (title, accent, items) in enumerate(columns):
        x = 0.62 + i * 4.18
        add_rect(slide, x, 1.50, 3.94, 4.42, PANEL, BORDER, True, 1.0)
        add_rect(slide, x + 0.24, 1.72, 0.55, 0.06, accent, None, True)
        add_text(slide, x + 0.24, 1.92, 3.45, 0.38, title, 19, TEXT, True)
        add_paragraphs(slide, x + 0.24, 2.46, 3.44, 3.2, items, 12.8, MUTED, accent,
                       spacing=1.18, space_after=11)
    add_rect(slide, 0.62, 6.14, 12.10, 0.54, PANEL_2, BORDER, True, 0.8)
    add_text(slide, 0.82, 6.27, 11.7, 0.28,
             "零第三方运行时依赖：全部源码位于 src/（10 组 .h/.cpp），最终交付仅需 TankWar.exe 与两张静态资源",
             11.8, TEXT)
    add_footer(slide, 3)
    add_notes(slide,
              "【成员 B · 约 0:25】技术路线上采用纯 C++17 与 Windows 原生接口，零第三方依赖。"
              "我们在 TemplateUtils.h 抽离了 Vec2T 向量、Matrix2D 二维矩阵和 ClampValue 钳制模板，"
              "迷宫墙格、BFS 距离场与 A* 闭表均复用 Matrix2D。图形层混合使用 GDI+ 矢量与 GDI 文字输出，支持 VS2022 和 MinGW 构建。")

    # ------------------------------------------------------------------
    # P04 系统分层架构（成员 B）
    # ------------------------------------------------------------------
    slide = new_slide(prs, with_background=False)
    add_picture(slide, "architecture_dark.png", 0, 0, SW, SH)
    add_page_badge(slide, 4, "主讲 B")
    add_notes(slide,
              "【成员 B · 约 0:25】系统采用四层单向依赖架构：表现层含 App、Renderer、UiLayout；"
              "业务层含 Game、Tank/Bullet、Collision 与 AI；底层含 Maze、A*、Settings 和模板工具。"
              "核心设计是“无头仿真解耦”：Game 及以下零窗口、零 GDI 依赖，仅由 InputState 和 dt 驱动，使主程序、自测与离线截图共用同一套逻辑。")

    # ------------------------------------------------------------------
    # P05 Maze 随机迷宫与 A* 寻路（成员 B -> 交接给 A）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 5, "04  /  MAZE & A* PATHFINDING", "Maze 模块：连通迷宫、无直视出生与 A* 寻路", "主讲 B")
    steps = [
        ("01  2×2 房间随机 DFS", "35×24 棋盘划分为 11×7 个 2×2 房间（77 间），随机 DFS 连通并开 2 格宽门，再以 14% 概率补环路门。"),
        ("02  墙间距 ≥ 2 保证", "相邻房间隔 1 格墙、每扇门宽 2 格，HasWallGapAtLeast(2) 杜绝单格狭缝卡死坦克。"),
        ("03  BFS 距离场选出生点", "从 P1 出生点跑 BFS 距离场，第二辆优先选距离 ≥ 12 且无直线视线格，防止开局秒杀。"),
        ("04  A* 最短路与视线判定", "FindPath 用优先队列 + 曼哈顿启发式求最短路；HasLineOfSight 仅判定同行/同列无墙遮挡。"),
    ]
    for i, (head, body) in enumerate(steps):
        y = 1.48 + i * 1.24
        add_rect(slide, 0.62, y, 5.65, 1.08, PANEL, BORDER, True, 0.9)
        add_text(slide, 0.82, y + 0.12, 5.2, 0.28, head, 14.5, AMBER if i % 2 == 0 else CYAN, True)
        add_text(slide, 0.82, y + 0.44, 5.22, 0.56, body, 10.2, MUTED, line_spacing=1.14)
    add_picture(slide, "maze_card.png", 6.50, 1.48, 6.12, 4.14)
    add_text(slide, 6.55, 5.76, 6.0, 0.72,
             "40 个随机种子自测验证：外框全封闭、全图连通、水平/垂直墙距 ≥ 2；\n180 组采样对验证 A* 路径长度与 BFS 最短距离 100% 一致。",
             11.2, TEXT, line_spacing=1.28)
    add_footer(slide, 5)
    add_notes(slide,
              "【成员 B · 约 0:35】Maze 模块把 35×24 棋盘划为 11×7 共 77 个 2×2 房间，用随机 DFS 打通 2 格宽门，"
              "再按 14% 概率补环路门，从构造上保证任意墙距不小于 2 格。出生点用 BFS 距离场挑选距离 ≥ 12 且无直线视线的格点。"
              "寻路 FindPath 用曼哈顿启发式 A*，180 组采样与 BFS 等长。下面交给成员 A 讲解 App、Game、实体和碰撞。")

    # ------------------------------------------------------------------
    # P06 App 宿主：入口、主循环与双轨输入（成员 A 开讲 · 新增专属页）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 6, "05  /  APP HOST & LOOP", "App 宿主：三入口分发、60Hz 主循环与双轨输入", "主讲 A")

    # 左上：main.cpp 三入口 + App::Run 循环
    add_rect(slide, 0.62, 1.48, 6.05, 2.78, PANEL, BORDER, True, 0.9)
    add_text(slide, 0.84, 1.62, 5.5, 0.32, "wWinMain 三模式分发 → App::Run 主循环", 15, CYAN, True)
    app_flow = [
        "--selftest  → 直接运行 63 项无头自测（不建窗口）",
        "--capture   → 离屏渲染 8 张标准实机截图",
        "默认 GUI    → 加载配置 → Renderer::Init → 创建 1300×884 窗口",
        "消息与节流：PeekMessageW 排空消息 → QPC 60Hz 节流（dt ≤ 0.05s）",
        "驱动与呈现：Tick(dt) 驱动 Game::Update → RenderToWindow 贴屏",
    ]
    add_paragraphs(slide, 0.84, 2.02, 5.60, 2.15, app_flow, 11.2, MUTED, CYAN, spacing=1.18, space_after=6)

    # 右上：Screen 五态状态机
    add_rect(slide, 6.88, 1.48, 5.80, 2.78, PANEL, BORDER, True, 0.9)
    add_text(slide, 7.10, 1.62, 5.3, 0.32, "Screen 五态界面状态机", 15, AMBER, True)
    # 状态盒子
    def state_box(x, y, w, h, label, accent):
        add_rect(slide, x, y, w, h, PANEL_2, accent, True, 1.1)
        add_text(slide, x, y + 0.08, w, h - 0.12, label, 11, TEXT, True, PP_ALIGN.CENTER)

    state_box(7.15, 2.12, 1.35, 0.48, "Menu", CYAN)
    add_text(slide, 8.54, 2.18, 0.55, 0.32, "⇄", 15, MUTED, True, PP_ALIGN.CENTER)
    state_box(9.12, 2.12, 1.45, 0.48, "Settings", PURPLE)
    add_text(slide, 7.62, 2.66, 0.45, 0.30, "↓ M/Q", 9.5, CYAN, True, PP_ALIGN.CENTER)
    state_box(7.15, 3.04, 1.35, 0.48, "Playing", GREEN)
    add_text(slide, 8.54, 3.10, 0.55, 0.32, "⇄", 15, MUTED, True, PP_ALIGN.CENTER)
    state_box(9.12, 3.04, 1.45, 0.48, "Paused", AMBER)
    add_text(slide, 10.60, 3.10, 0.45, 0.32, "→", 15, RED, True, PP_ALIGN.CENTER)
    state_box(11.08, 3.04, 1.38, 0.48, "Result", RED)
    add_text(slide, 7.10, 3.68, 5.35, 0.46,
             "Esc / 窗口失焦(WM_KILLFOCUS) / 最小化(SIZE_MINIMIZED) 自动进入 Paused；\n任意坦克摧毁后 Tick() 自动切换至 Result。",
             10.0, MUTED, line_spacing=1.2)

    # 底部双卡：双轨输入 + 工程细节
    add_rect(slide, 0.62, 4.46, 6.05, 2.30, PANEL_2, BORDER, True, 0.9)
    add_rect(slide, 0.62, 4.66, 0.06, 1.90, CYAN, None, True)
    add_text(slide, 0.86, 4.62, 5.5, 0.32, "双轨输入解耦：事件回调 + 状态轮询", 14.5, TEXT, True)
    add_paragraphs(slide, 0.86, 5.02, 5.55, 1.60, [
        "离散交互（WM_KEYDOWN / WM_LBUTTONDOWN）：菜单切换、暂停、键位捕获(BindKey)与参数增减",
        "实时操控（App::ReadInput）：仅 Playing 且前台窗口时，用 GetAsyncKeyState 采样消除按键重复延迟",
    ], 11.2, MUTED, CYAN, spacing=1.18, space_after=8)

    add_rect(slide, 6.88, 4.46, 5.80, 2.30, PANEL_2, BORDER, True, 0.9)
    add_rect(slide, 6.88, 4.66, 0.06, 1.90, GREEN, None, True)
    add_text(slide, 7.12, 4.62, 5.3, 0.32, "帧率统计、DWM 外观与离屏双缓冲", 14.5, TEXT, True)
    add_paragraphs(slide, 7.12, 5.02, 5.35, 1.60, [
        "每 0.4 s 汇总一次真实 FPS，支持环境变量 TANKWAR_PERF_LOG 输出性能日志",
        "整帧渲染到 32 位 PARGB Bitmap，通过 LockBits + SetDIBitsToDevice 一次性贴屏无闪烁",
    ], 11.2, MUTED, GREEN, spacing=1.18, space_after=8)

    add_footer(slide, 6)
    add_notes(slide,
              "【成员 A · 约 0:50】谢谢搭档。从这一页开始，由我来介绍 App、Game、Tank/Bullet 和 Collision 四个核心模块。"
              "首先看入口 main.cpp 与宿主类 App。wWinMain 按命令行参数分出三条路径：--selftest 直接跑无头自测，"
              "--capture 离线出图，默认则进入 App::Run。主循环中，我们先用 PeekMessageW 排空 Win32 消息，"
              "再用 QueryPerformanceCounter 做 60Hz 节流，并把单帧步长钳制在 0.05 秒内，随后调用 Tick 驱动仿真并离屏贴图。"
              "交互上采用双轨输入：菜单、暂停和设置键位捕获走 WM_KEYDOWN 和鼠标消息；而对战操控则在 Playing 且前台时用 GetAsyncKeyState 轮询，"
              "避免系统按键连发延迟。窗口失焦或最小化还会自动触发 Paused，防止误操作。")

    # ------------------------------------------------------------------
    # P07 核心类与对象组合关系（成员 A）
    # ------------------------------------------------------------------
    slide = new_slide(prs, with_background=False)
    add_picture(slide, "classes_dark.png", 0, 0, SW, SH)
    add_page_badge(slide, 7, "主讲 A")
    add_notes(slide,
              "【成员 A · 约 0:35】再从对象关系看清模块边界。App 是整个程序的组合根，持有 Game、Renderer 和 Settings；"
              "Game 则负责组合并管理 Maze、两辆 Tank、Bullet 列表、Particle 列表以及 GameResult 统计。"
              "Renderer 只能以 const 只读方式访问 Game，绝不反向修改逻辑状态。"
              "右下角的 AutoPilot 仅用于自测和离线截图，它同样输出标准的 InputState 喂给 Game::Update，"
              "这就保证了自动化对局和真人操作走的是完全一致的仿真代码路径。")

    # ------------------------------------------------------------------
    # P08 游戏主流程与 Game::Update 单帧调用链（成员 A）
    # ------------------------------------------------------------------
    slide = new_slide(prs, with_background=False)
    add_picture(slide, "flow_game_dark.png", 0, 0, SW, SH)
    add_page_badge(slide, 8, "主讲 A")
    add_notes(slide,
              "【成员 A · 约 0:45】落实到运行流程，每次开局 App::StartGame 会调用 Game::Start，"
              "根据随机种子生成迷宫、挑选无直视出生点、初始化血量与冷却并通知渲染器刷新迷宫缓存。"
              "进入对局后，Game::Update 在每一帧严格按六步顺序推进：第一，衰减冷却与受击、枪口、护盾等闪光计时器；"
              "第二，AdvanceTanks 线性推进正在格间移动的坦克；第三，分别执行人类输入或电脑 UpdateAi；"
              "第四，UpdateGuard 推进双方的普通与精准防御状态机；第五，UpdateBullets 处理子弹反弹、正面防反与命中扣血；"
              "最后更新粒子并由 FinishIfNeeded 检查是否有一方击毁或同帧平局。")

    # ------------------------------------------------------------------
    # P09 Tank / Bullet 实体模型与精细操控（成员 A · 新增专属页）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 9, "08  /  TANK & BULLET ENTITIES", "Tank / Bullet 实体模型与“点按转向 / 长按移动”", "主讲 A")

    # 左栏：三个核心结构体
    entities = [
        ("struct Tank（状态与战斗计时）", CYAN,
         "格坐标 cell / targetCell + 像素 pos + moving + dir\n"
         "hp / maxHp、fireCooldown、hitFlash / muzzleFlash\n"
         "guarding / guardParryTimer / guardFlash / parryFlash\n"
         "aiThreatBulletId / aiGuardMode（AI 单次决策记忆）"),
        ("struct Bullet（弹道与反弹记忆）", AMBER,
         "唯一 id（供 AI 锁定威胁）、pos、velocity、owner\n"
         "bounced（反弹自伤开关）、bounces（累计反弹次数）\n"
         "age（14 s 超时回收）、alive（帧末统一 erase-remove）"),
        ("struct Particle（阻尼视觉反馈）", GREEN,
         "pos、velocity（每帧指数阻尼）、life / maxLife、size、color\n"
         "受击火花 / 击毁 34 爆炸粒子 + 12 烟雾；总数上限 700"),
    ]
    for i, (title, accent, desc) in enumerate(entities):
        y = 1.48 + i * 1.76
        add_rect(slide, 0.62, y, 5.95, 1.56, PANEL, BORDER, True, 0.9)
        add_rect(slide, 0.62, y + 0.16, 0.06, 1.24, accent, None, True)
        add_text(slide, 0.86, y + 0.12, 5.45, 0.30, title, 14.5, accent, True)
        add_text(slide, 0.86, y + 0.48, 5.52, 0.98, desc, 10.6, MUTED, line_spacing=1.22)

    # 右上：点按转向 / 长按移动代码面板
    add_text(slide, 6.84, 1.48, 5.8, 0.30, "逐格格心移动 + 点按转向 / 长按 0.20s 起步（Game::UpdateTankInput）", 12.2, TEXT, True)
    code_panel(slide, 6.84, 1.84, 5.84, 2.75, [
        "// 按下新方向仅记 directionTurn_=true，不立刻位移",
        "bool sameDir = (tank.dir == dir && !turnedFromPress);",
        "bool heldLong = (directionHold_[p][d] >= 0.20f);",
        "if (!sameDir) tank.dir = dir;        // 原地转向",
        "if (sameDir || heldLong)",
        "    TryStartStep(index, dir);        // 检查空墙与占位",
        "// AdvanceTanks: 抵达 CellCenter(targetCell) 才置 moving=false",
    ], CYAN, 10.8)

    # 右下：四个关键数值卡
    tuning = [
        ("10 px / 0.95×", "坦克碰撞半径与绘制缩放", CYAN),
        ("160 / 118 px/s", "玩家速度 / AI 坦克速度", GREEN),
        ("360 px/s · 64", "子弹速度 · 场上弹量上限", AMBER),
        ("14 s · 100–1500ms", "子弹寿命 · 可调射击冷却", PURPLE),
    ]
    for i, (num, cap, accent) in enumerate(tuning):
        col = i % 2
        row = i // 2
        x = 6.84 + col * 3.00
        y = 4.78 + row * 1.02
        add_rect(slide, x, y, 2.84, 0.86, PANEL, BORDER, True, 0.85)
        add_text(slide, x + 0.16, y + 0.10, 2.52, 0.32, num, 14, accent, True, name="Segoe UI")
        add_text(slide, x + 0.16, y + 0.48, 2.52, 0.28, cap, 9.8, MUTED)

    add_footer(slide, 9)
    add_notes(slide,
              "【成员 A · 约 0:50】这一页展示核心实体模型 Tank、Bullet 和 Particle 的设计。"
              "Tank 同时维护离散格坐标 cell/targetCell 与连续像素位置 pos，以及血量、射击冷却、护盾弹反计时器和 AI 威胁锁定编号。"
              "运动模型采用“格心到格心”的逐格推进：只有到达目标格中心将 moving 置假后，才允许下一次步进决策，这彻底避免了坦克卡在墙角。"
              "在操控手感上，UpdateTankInput 追踪了每个方向键的按住时长：点按一个新方向只原地转向、方便精确瞄准或举盾；"
              "持续按住超过 0.20 秒，或再次按下当前朝向的同向键，才会调用 TryStartStep 移动。"
              "Bullet 则携带唯一 id、速度、owner、bounced 标志和反弹计数，最多同屏 64 发，超时 14 秒或超反弹上限后在帧末统一清理。")

    # ------------------------------------------------------------------
    # P10 Collision 碰撞检测与子弹子步反弹（成员 A）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 10, "09  /  COLLISION & RICOCHET", "Collision 模块：三类碰撞与 2.5 px 子步分离轴反弹", "主讲 A")
    collision_cards = [
        ("坦克 — 墙 / 坦克", "TryStartStep 检查目标格 IsOpen 且 CellBlockedByOther 为假（同时拦截静止占位与目标格占位）。", AMBER),
        ("子弹 — 墙（圆 — AABB）", "CircleHitsWall 取圆心在墙格矩形内的最近点算距离；AdvanceBulletWithBounce 在 x/y 轴分别试探，命中轴反转速度。", CYAN),
        ("子弹 — 坦克（圆 — 圆）", "CirclesIntersect 判断圆心距 ≤ 4.5 + 10 px；命中扣 10 点生命，触发受击闪光与火花粒子。", RED),
    ]
    for i, (title, body, accent) in enumerate(collision_cards):
        y = 1.48 + i * 1.38
        add_rect(slide, 0.62, y, 5.75, 1.20, PANEL, BORDER, True, 0.9)
        add_rect(slide, 0.62, y + 0.16, 0.06, 0.88, accent, None, True)
        add_text(slide, 0.88, y + 0.13, 5.20, 0.30, title, 15, TEXT, True)
        add_text(slide, 0.88, y + 0.48, 5.28, 0.62, body, 10.6, MUTED, line_spacing=1.15)

    code_panel(slide, 6.62, 1.48, 6.06, 2.26, [
        "// Collision.cpp: 2.5px 子步分离轴反射（防高速穿墙）",
        "while (remaining > 1e-4f) {",
        "  float step = std::min(remaining, 2.5f);",
        "  if (maze.CircleHitsWall(nx, r)) hitX = true; else pos.x = nx.x;",
        "  if (maze.CircleHitsWall(ny, r)) hitY = true; else pos.y = ny.y;",
        "  if (hitX) { vel.x = -vel.x; ++bounceCount; }",
        "  if (hitY) { vel.y = -vel.y; ++bounceCount; }",
        "}",
    ], CYAN, 10.0)

    add_rect(slide, 6.62, 3.92, 6.06, 1.54, PANEL_2, BORDER, True, 0.9)
    add_text(slide, 6.86, 4.06, 5.5, 0.30, "反弹自伤规则（BulletCanHurtTank）", 15, AMBER, True)
    add_text(slide, 6.86, 4.44, 5.62, 0.88,
             "return tankIndex != owner || bounced;\n"
             "刚出膛子弹（bounced == false）不会误伤发射者；一旦撞墙或被精准弹反，bounced 置为 true，返程子弹即可伤害自己。",
             11.0, TEXT, line_spacing=1.24)

    chips = [("2.5 px 子步", CYAN), ("0–50 次可调", AMBER), ("拐角双轴反转", GREEN), ("圆心距 ≤ 14.5px", PURPLE)]
    for i, (label, color) in enumerate(chips):
        chip(slide, 0.62 + i * 3.08, 5.88, 2.45, label, color, BG, 11.5)
    add_text(slide, 0.64, 6.40, 12.0, 0.34,
             "子步 2.5 px 小于子弹半径 4.5 px，即便帧率波动或贴近墙角也不会隧道穿透；超过 maxBounces 立即销毁。", 11.5, MUTED)
    add_footer(slide, 10)
    add_notes(slide,
              "【成员 A · 约 0:50】接下来是 Collision 模块。碰撞按课程要求聚焦三类："
              "第一，坦克对墙和另一辆坦克通过目标格合法性与双格占位检查完成；"
              "第二，子弹对墙使用圆与轴对齐矩形的最近点距离判断；第三，子弹对坦克用圆心距小于等于 14.5 像素判断。"
              "为了防止每秒 360 像素的子弹在帧率抖动时穿墙，AdvanceBulletWithBounce 把每帧位移拆成不超过 2.5 像素的子步，"
              "先试探 X 轴再试探 Y 轴，相交的轴直接反转速度并累加反弹次数，撞到内拐角时两轴同时反转。"
              "自伤规则由 BulletCanHurtTank 精确控制：只有 bounced 为真，也就是撞墙或被弹反之后，子弹才能击中发射者本人。")

    # ------------------------------------------------------------------
    # P11 正面防御与精准弹反（成员 A）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 11, "10  /  GUARD & PERFECT PARRY", "正面防御与精准弹反：1/5 格窄带判定", "主讲 A")
    add_picture(slide, "guard_normal_card.png", 0.55, 1.40, 5.45, 3.60)
    add_picture(slide, "guard_perfect_card.png", 6.68, 1.40, 5.45, 3.60)
    add_text(slide, 0.68, 5.04, 5.2, 0.28, "普通防御 · 按住举盾，正面减半伤（扣 5）并销毁子弹", 12, AMBER, True)
    add_text(slide, 6.80, 5.04, 5.3, 0.28, "精准弹反 · 0.2 s 窗口内零伤害，反转子弹并计入反弹", 12, CYAN, True)
    guard_stats = [
        ("InGuardZone", "前向 [10, 16.2] px · 侧向半宽 14.5 px", GREEN),
        ("10 / 5 / 0", "直接命中 / 普通防御 / 精准弹反", AMBER),
        ("0.20 s 窗口", "按下上升沿开启 · 0.05–0.50 s 可调", CYAN),
    ]
    for i, (number, caption, accent) in enumerate(guard_stats):
        x = 0.62 + i * 4.18
        add_rect(slide, x, 5.44, 3.92, 0.92, PANEL, BORDER, True, 0.85)
        add_text(slide, x + 0.20, 5.54, 3.5, 0.34, number, 16.5, accent, True, name="Segoe UI")
        add_text(slide, x + 0.20, 5.92, 3.55, 0.28, caption, 10.2, MUTED)
    add_text(slide, 0.64, 6.54, 12.0, 0.30,
             "UpdateBullets 先校验子弹速度朝向坦克（点积 > 0）再判 InGuardZone；弹反后会把子弹推出安全距离避免同帧二次触发。",
             11.0, MUTED)
    add_footer(slide, 11)
    add_notes(slide,
              "【成员 A · 约 0:45】在基础碰撞之上，我们在 Collision 和 Game 中加入了正面防御与精准弹反机制。"
              "InGuardZone 把子弹投影到坦克局部坐标系：只有落在正前方 10 到 16.2 像素、也就是 1/5 格窄带内，"
              "且子弹速度向量正朝向坦克时才会触发，侧后方来弹不受保护。"
              "状态机上，按住防御键会维持普通防御，把 10 点伤害减半为 5 点并消除子弹；"
              "而在刚按下防御键的上升沿，会开启一次 0.2 秒的精准窗口，窗口内拦下子弹不仅零伤害，"
              "还会反转速度矢量、置 bounced 为真并累加反弹次数，同时把子弹推到安全距离外防止二次判定。")

    # ------------------------------------------------------------------
    # P12 电脑坦克决策与防反流程（成员 A -> 交接回 B）
    # ------------------------------------------------------------------
    slide = new_slide(prs, with_background=False)
    add_picture(slide, "flow_ai_dark.png", 0, 0, SW, SH)
    add_page_badge(slide, 12, "主讲 A")
    add_notes(slide,
              "【成员 A · 约 0:40】最后看 Game 中的电脑 AI 决策与防反调度。"
              "每帧 UpdateAi 先检查双方是否存活，再通过 HasLineOfSight 判断直线视线："
              "有视线时原地转向瞄准，并在初始 0.75 秒和后续 0.38 秒反应延迟满足后开火；"
              "无视线时按需调用 A* 缓存路径沿下一格推进。"
              "帧末还会执行 UpdateAiGuard 与 FindAiThreat：扫描场上所有存活子弹，不限发射者，"
              "连 AI 自己反弹回来的子弹也会纳入威胁预测；对每颗新威胁子弹仅按 bullet.id 掷骰一次，"
              "先判 20% 精准弹反，再判 70% 普通防御，并在合适提前量举盾。"
              "核心逻辑与战斗系统就汇报到这里，下面请成员 B 介绍渲染管线、配置系统、性能优化和测试验证。")

    # ------------------------------------------------------------------
    # P13 Renderer 渲染管线与 UiLayout（成员 B）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 13, "12  /  RENDERER & UI LAYOUT", "Renderer 渲染管线与 UiLayout 统一坐标", "主讲 B")
    add_picture(slide, "menu_card.png", 0.52, 1.40, 5.85, 3.92)
    add_picture(slide, "game_pvp_card.png", 6.82, 1.40, 5.85, 3.92)
    add_text(slide, 0.62, 5.44, 5.75, 0.56,
             "UiLayout 单一事实来源：菜单/设置/弹窗在 1000×680 逻辑画布定义 UiRect，\n"
             "渲染放大 1.3×（ScaleTransform），鼠标点击逆缩放 /1.3，热区零偏差。", 10.6, MUTED, line_spacing=1.2)
    add_text(slide, 6.92, 5.44, 5.75, 0.56,
             "DrawGame 严格分层：底图 → 迷宫缓存 → 裁剪区(A*路径/子弹/坦克与护盾/粒子)\n"
             "→ HUD 血条与 FPS → 键位栏 → FlushTextQueue → 暂停/结算遮罩层。", 10.6, MUTED, line_spacing=1.2)
    chip(slide, 0.62, 6.22, 2.35, "GDI+ 矢量抗锯齿", CYAN, BG, 11.2)
    chip(slide, 3.15, 6.22, 2.35, "GDI 文字延迟队列", AMBER, BG, 11.2)
    chip(slide, 6.92, 6.22, 2.55, "3 套阵营配色 + 光效", PURPLE, BG, 11.2)
    chip(slide, 9.68, 6.22, 2.55, "无纹理纯代码绘制", GREEN, BG, 11.2)
    add_footer(slide, 13)
    add_notes(slide,
              "【成员 B · 约 0:30】接下来由我介绍表现层与验证。Renderer 采用深色军事风，用纯代码矢量绘制装甲墙块、履带、火花和弹反光环。"
              "为保证按钮“所见即所点”，UiLayout 把非战局热区统一定义在 1000×680 画布上，渲染放大 1.3 倍，点击逆缩放 1.3 倍，零偏差。"
              "DrawGame 按底图、迷宫、裁剪区实体、HUD 到遮罩逐层渲染。")

    # ------------------------------------------------------------------
    # P14 Settings 配置与持久化（成员 B）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 14, "13  /  SETTINGS & PERSISTENCE", "Settings 配置系统：12 键位、6 项参数与即时落盘", "主讲 B")
    add_picture(slide, "settings_card.png", 0.48, 1.48, 5.80, 4.06)
    add_text(slide, 0.60, 5.67, 5.6, 0.36, "点击按键框进入 waitingForKey_ 捕获；Esc 取消，同玩家重复键拒绝", 11.0, MUTED)
    settings_rows = [
        ("12 个键位", "双人各 6 键：移动 / 开火 / 防御", CYAN),
        ("20–300 HP", "最大生命值，默认 100，步进 10", GREEN),
        ("0.05–0.50 s", "精准弹反窗口，默认 0.20 s", CYAN),
        ("0–50 次", "子弹反弹上限，默认 28 次", AMBER),
        ("100–1500 ms", "连续发射间隔，默认 250 ms", AMBER),
        ("70% / 20%", "AI 普通 / 精准防御概率可调", PURPLE),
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
             "Settings::Validate() 对全部键值与参数范围做合法性钳制；\n任何修改立即调用 Save() 写入 bin/tankwar.cfg，重启自动恢复。",
             10.8, TEXT, line_spacing=1.28)
    add_footer(slide, 14)
    add_notes(slide,
              "【成员 B · 约 0:25】Settings 支持双人共 12 个键位重绑、6 项核心数值和 A* 路径开关。"
              "键位捕获会拦截 Esc 并拒绝同玩家冲突键；所有参数经 Validate 边界钳制，修改后立即写入 tankwar.cfg，下次启动自动恢复。")

    # ------------------------------------------------------------------
    # P15 渲染性能优化：15 → 58 FPS（成员 B）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 15, "14  /  PERFORMANCE", "渲染性能优化：从 15 FPS 提升到 58 FPS", "主讲 B")
    add_text(slide, 0.68, 1.48, 5.9, 0.36, "实测帧率（1300×884，TANKWAR_PERF_LOG 记录）", 13.5, TEXT, True)
    add_text(slide, 0.68, 2.10, 1.8, 0.35, "优化前", 13, MUTED, True)
    add_rect(slide, 2.20, 2.10, 1.05, 0.36, RED, None, True)
    add_text(slide, 3.40, 2.10, 2.1, 0.35, "约 15–18 FPS", 13, RED, True)
    add_text(slide, 0.68, 2.88, 1.8, 0.35, "优化后", 13, MUTED, True)
    add_rect(slide, 2.20, 2.88, 3.12, 0.36, GREEN, None, True)
    add_text(slide, 5.45, 2.88, 1.2, 0.35, "52–58 FPS", 11.5, GREEN, True)
    add_text(slide, 0.68, 3.48, 4.7, 0.5, "≈ 60 ms / 帧", 26, RED, True, name="Segoe UI")
    add_text(slide, 0.68, 4.10, 4.7, 0.5, "≈ 18 ms / 帧", 26, GREEN, True, name="Segoe UI")
    add_rect(slide, 0.62, 4.88, 5.72, 1.34, PANEL, BORDER, True, 0.9)
    add_text(slide, 0.84, 5.02, 5.2, 0.30, "性能瓶颈定位", 15, AMBER, True)
    add_text(slide, 0.84, 5.38, 5.25, 0.68,
             "纯 CPU GDI+ 逐帧重画全屏网格与 840 格立体墙块，且每条文字反复 GetHDC 与 GDI+ 排版导致严重开销。",
             11.2, MUTED, line_spacing=1.18)
    methods = [
        ("01  三级静态位图缓存", "menuBackgroundScaled_ 预缩放、gameBackdrop_ 离屏生成一次、mazeCache_ 仅在新局种子变化时重建。", CYAN),
        ("02  文字队列 + 字体缓存", "DrawTextAt 先入 TextQueue，每层结束 FlushTextQueue 一次性 GetHDC + CachedGdiFont + TextOutW。", AMBER),
        ("03  位图直出呈现", "整帧画入 32bpp PARGB Bitmap，通过 LockBits + SetDIBitsToDevice 直接拷贝到窗口 DC。", GREEN),
    ]
    for i, (head, body, accent) in enumerate(methods):
        y = 1.48 + i * 1.50
        add_rect(slide, 6.62, y, 6.06, 1.30, PANEL, BORDER, True, 0.9)
        add_text(slide, 6.86, y + 0.14, 4.5, 0.32, head, 15.5, accent, True)
        add_text(slide, 6.86, y + 0.52, 5.55, 0.68, body, 10.8, MUTED, line_spacing=1.16)
    add_footer(slide, 15)
    add_notes(slide,
              "【成员 B · 约 0:35】初版在 1300×884 下仅 15 到 18 FPS，主因是每帧重画背景和墙块，且逐条 GDI+ 绘字反复切换 DC。"
              "我们做了三步优化：第一，菜单、底图与迷宫墙体三级静态位图缓存；第二，文字入 TextQueue，每层末一次 GetHDC 配合缓存 GDI 字体批量输出；"
              "第三，整帧画入 32 位 Bitmap 后用 SetDIBitsToDevice 贴屏，最终稳定 52 到 58 FPS。")

    # ------------------------------------------------------------------
    # P16 SelfTest 63 项自动测试与真窗验证（成员 B）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 16, "15  /  VERIFICATION", "三层质量保障：63 项自测 + 真窗脚本 + 性能日志", "主讲 B")
    stat_card(slide, 0.62, 1.46, 2.88, 1.22, "63/63", "内置自动检查通过", GREEN, 28, 11.0)
    stat_card(slide, 3.68, 1.46, 2.88, 1.22, "40", "随机迷宫 · 墙距 ≥ 2", CYAN, 28, 11.0)
    stat_card(slide, 6.74, 1.46, 2.88, 1.22, "180", "A* 与 BFS 最短路对比", AMBER, 28, 11.0)
    stat_card(slide, 9.80, 1.46, 2.88, 1.22, "8", "AutoPilot 整局仿真通关", PURPLE, 28, 11.0)
    add_rect(slide, 0.62, 2.94, 5.90, 3.34, PANEL, BORDER, True, 0.9)
    add_text(slide, 0.86, 3.12, 5.2, 0.34, "第一层：无头自测（--selftest）", 16.5, CYAN, True)
    add_paragraphs(slide, 0.86, 3.58, 5.35, 2.55, [
        "模板工具、Settings 校验与文件往返读写",
        "40 迷宫连通性 + HasWallGapAtLeast 反向用例校验",
        "180 组 A* 路径最优性、圆碰撞、2.5px 反弹与自伤",
        "正面 1/5 格防御带、普通/精准防反、AI 拦截自弹",
        "点按转向/长按移动 + 8 场 AutoPilot 完整对局",
    ], 11.8, MUTED, GREEN, spacing=1.12, space_after=7)
    add_rect(slide, 6.82, 2.94, 5.86, 3.34, PANEL, BORDER, True, 0.9)
    add_text(slide, 7.06, 3.12, 5.2, 0.34, "第二/三层：真窗冒烟与帧率观测", 16.5, AMBER, True)
    add_paragraphs(slide, 7.06, 3.58, 5.35, 2.55, [
        "gui_smoke_test.ps1 启动真实窗口并注入键鼠操作",
        "验证 M / W / Q / Esc、暂停继续与设置页交互",
        "改绑 P1Fire=F(70)、P1Guard=G(71)、MaxBounces=29",
        "校验 tankwar.cfg 正确落盘，TANKWAR_PERF_LOG 记录帧率",
    ], 11.8, MUTED, GREEN, spacing=1.16, space_after=9)
    add_rect(slide, 0.62, 6.46, 12.06, 0.38, PANEL_2, BORDER, True, 0.7)
    add_text(slide, 0.80, 6.53, 11.7, 0.24, "证据文件：docs/selftest_report.txt  ·  tests/gui_smoke_test.ps1  ·  docs/perf_gui.log  ·  docs/测试记录.md", 10.8, FAINT)
    add_footer(slide, 16)
    add_notes(slide,
              "【成员 B · 约 0:30】验证分三层：内置 --selftest 覆盖 8 大类共 63 项检查，验证 40 个迷宫、180 组 A* 对 BFS、"
              "反弹自伤、防御带、点按转向及 8 场 AutoPilot 整局仿真；gui_smoke_test.ps1 驱动真窗验证键鼠改键与配置落盘；"
              "TANKWAR_PERF_LOG 持续记录实测帧率。")

    # ------------------------------------------------------------------
    # P17 开发排坑复盘（成员 B）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 17, "16  /  LESSONS LEARNED", "三个关键坑，以及测试如何帮我们定位", "主讲 B")
    pitfalls = [
        ("01  出生点越界", "筛选出的候选出生数组比开放格数组短，却复用了同一随机分布 → 第二辆坦克落进墙体。",
         "单独为候选数组构造 uniform_int_distribution，并保留最远开放格回退策略。", RED),
        ("02  双人对射僵局", "曾尝试加入子弹—子弹互撞，导致双 AutoPilot 同步对射时子弹在通道中相互抵消、对局死锁。",
         "回归课程三类核心碰撞设计，移除子弹互撞，8 场自动对局全部稳定产出胜负。", AMBER),
        ("03  首版帧率过低", "首版在 1300×884 客户区仅 15–18 FPS，肉眼卡顿明显。",
         "通过三级静态位图缓存 + GDI 文字批处理 + SetDIBitsToDevice 提升至 52–58 FPS。", CYAN),
    ]
    for i, (title, problem, fix, accent) in enumerate(pitfalls):
        y = 1.48 + i * 1.68
        add_rect(slide, 0.62, y, 12.06, 1.42, PANEL, BORDER, True, 0.9)
        add_rect(slide, 0.62, y + 0.20, 0.06, 1.02, accent, None, True)
        add_text(slide, 0.88, y + 0.15, 2.8, 0.38, title, 17, accent, True)
        add_text(slide, 3.75, y + 0.15, 8.55, 0.48, "问题：" + problem, 11.5, MUTED, line_spacing=1.14)
        add_text(slide, 3.75, y + 0.76, 8.55, 0.44, "修复：" + fix, 11.5, TEXT, line_spacing=1.14)
    add_footer(slide, 17)
    add_notes(slide,
              "【成员 B · 约 0:25】三个典型坑均由测试暴露：一是复用错误长度的随机分布导致出生点越界，单独构造分布修复；"
              "二是子弹互撞导致双人自动对射死锁，回归三类碰撞后解决；三是首版 15 FPS 瓶颈，靠缓存与批处理解决。")

    # ------------------------------------------------------------------
    # P18 AI 辅助开发与双人分工（成员 B）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 18, "17  /  PROCESS & TEAMWORK", "AI 辅助提速、测试兜底与双人分工", "主讲 B")
    add_rect(slide, 0.62, 1.50, 5.85, 4.78, PANEL, BORDER, True, 0.9)
    add_text(slide, 0.88, 1.68, 4.8, 0.36, "AI 工具辅助与工程验证", 18.5, CYAN, True)
    add_text(slide, 0.88, 2.08, 5.3, 0.32, "辅助生成初稿 · 人工审查代码 · 全量编译与测试验证", 11.5, MUTED)
    ai_items = [
        ("需求梳理", "从课程任务书提炼功能清单与验收标准"),
        ("代码辅助", "搭建类骨架、算法初稿、UI 排版与设置读写"),
        ("测试脚本", "编写 63 项自测、PowerShell 真窗脚本与日志"),
        ("文档图表", "脚本化生成架构图、类图、设计报告与 PPT"),
    ]
    for i, (head, body) in enumerate(ai_items):
        y = 2.56 + i * 0.82
        add_circle(slide, 0.88, y + 0.02, 0.28, PANEL_2, CYAN, 0.8)
        add_text(slide, 0.88, y + 0.025, 0.28, 0.22, str(i + 1), 10, CYAN, True, PP_ALIGN.CENTER, name="Segoe UI")
        add_text(slide, 1.28, y - 0.02, 1.30, 0.3, head, 12.2, TEXT, True)
        add_text(slide, 2.58, y - 0.02, 3.65, 0.55, body, 10.5, MUTED, line_spacing=1.13)
    add_text(slide, 0.88, 5.90, 5.35, 0.32, "兜底准则：所有改动均通过本地编译 + 63/63 自测 + 真窗实测", 10.2, GREEN, True)

    add_rect(slide, 6.72, 1.50, 5.96, 4.78, PANEL, BORDER, True, 0.9)
    add_text(slide, 6.98, 1.68, 5.2, 0.36, "双人项目分工（答辩各约 6 分钟）", 18.5, AMBER, True)
    add_text(slide, 6.98, 2.08, 5.4, 0.32, "按核心仿真与平台算法清晰切分，提交前填写姓名与学号", 10.5, MUTED)

    roles = [
        ("A", CYAN, "成员 A · 核心引擎与战斗系统（约 6 min）",
         "姓名：________   学号：________\n"
         "模块：main / App 窗口主循环、Game 状态与 AI 调度、\n"
         "      Tank / Bullet 实体操控、Collision 子步反弹与防反"),
        ("B", AMBER, "成员 B · 架构算法、渲染性能与测试（约 6 min）",
         "姓名：________   学号：________\n"
         "模块：TemplateUtils、Maze 随机迷宫与 A* 寻路、\n"
         "      Renderer / UiLayout / Settings、性能优化与 63 项测试"),
    ]
    for i, (label, accent, head, work) in enumerate(roles):
        y = 2.58 + i * 1.72
        add_rect(slide, 6.98, y, 5.44, 1.50, PANEL_2, accent, True, 0.9)
        add_circle(slide, 7.14, y + 0.16, 0.34, PANEL, accent, 0.9)
        add_text(slide, 7.14, y + 0.18, 0.34, 0.22, label, 10.5, accent, True, PP_ALIGN.CENTER, name="Segoe UI")
        add_text(slide, 7.60, y + 0.14, 4.70, 0.30, head, 12.2, accent, True)
        add_text(slide, 7.16, y + 0.56, 5.14, 0.86, work, 10.2, TEXT, line_spacing=1.24)
    add_footer(slide, 18)
    add_notes(slide,
              "【成员 B · 约 0:20】开发中我们用 AI 辅助生成骨架、脚本与图表初稿，但所有代码均经人工审查、编译和 63 项自测兜底。"
              "右侧是双人分工：成员 A 负责 App、Game、Tank/Bullet 与 Collision；我负责架构、Maze、渲染、性能与测试，时长各约 6 分钟。")

    # ------------------------------------------------------------------
    # P19 总结与展望（成员 B）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_header(slide, 19, "18  /  CONCLUSION", "项目总结与后续演进方向", "主讲 B")
    add_rect(slide, 0.62, 1.50, 6.05, 4.86, PANEL, BORDER, True, 0.9)
    add_text(slide, 0.88, 1.67, 4.8, 0.36, "已完成成果", 19, GREEN, True)
    done = [
        "人机 / 同屏双人完整对局，支持暂停与战绩结算",
        "35×24 房间 DFS 迷宫，墙距 ≥ 2 且出生无直视",
        "A* 最短路径、直线视线射击与全弹种概率防反 AI",
        "2.5 px 子步反弹、反弹自伤、正面 1/5 格防御与弹反",
        "点按转向 / 长按 0.2s 移动 + 12 键位与 6 项参数落盘",
        "三级位图缓存 + GDI 文字批处理，实测 52–58 FPS",
        "63/63 无头自测 + 真窗冒烟脚本 + 性能日志闭环",
    ]
    for i, item in enumerate(done):
        y = 2.16 + i * 0.58
        add_text(slide, 0.92, y, 0.3, 0.28, "✓", 14, GREEN, True, name="Segoe UI")
        add_text(slide, 1.30, y, 5.1, 0.34, item, 11.2, TEXT)
    add_rect(slide, 6.95, 1.50, 5.74, 4.86, PANEL, BORDER, True, 0.9)
    add_text(slide, 7.20, 1.67, 4.8, 0.36, "后续演进方向", 19, AMBER, True)
    future = [
        "自适应窗口分辨率与可编辑关卡地图",
        "可破坏掩体墙、增益道具与多弹种武器",
        "固定时间步长累加器与多档 AI 策略难度",
        "战斗音效、背景音乐与更丰富的粒子表现",
        "局域网联机对战与录像回放系统",
    ]
    for i, item in enumerate(future):
        y = 2.22 + i * 0.64
        add_text(slide, 7.20, y, 0.3, 0.28, "→", 14, AMBER, True, name="Segoe UI")
        add_text(slide, 7.58, y, 4.8, 0.34, item, 11.5, TEXT)
    add_rect(slide, 0.62, 6.46, 12.06, 0.38, PANEL_2, BORDER, True, 0.7)
    add_text(slide, 0.80, 6.53, 11.7, 0.24,
             "架构核心价值：无头仿真层独立可测，后续扩展新武器、多敌人或联网同步均无需重写渲染层。", 10.5, MUTED)
    add_footer(slide, 19)
    add_notes(slide,
              "【成员 B · 约 0:15】总结而言，项目交付了可玩、可配、可测的单机坦克大战，实测 52 到 58 FPS、63 项自测全通过。"
              "后续基于解耦架构，可平滑扩展关卡编辑、可破坏墙、音效及联机回放。")

    # ------------------------------------------------------------------
    # P20 现场演示与 Q&A（两人协作）
    # ------------------------------------------------------------------
    slide = new_slide(prs)
    add_rect(slide, 0.54, 1.18, 0.065, 0.7, GREEN)
    add_text(slide, 0.80, 1.06, 6.3, 0.34, "19  /  LIVE DEMO & Q&A", 11, GREEN, True, name="Segoe UI")
    add_text(slide, 0.80, 1.42, 7.0, 0.78, "现场演示（约 1.5 分钟）", 38, TEXT, True)
    add_text(slide, 0.80, 2.20, 6.8, 0.42, "两人配合按以下顺序走完核心功能，随后进入提问环节", 14, MUTED)
    demo = [
        ("01", "启动与设置", "【成员 B】启动 TankWar.exe，演示菜单、A* 路径开关、改绑 F/G 与反弹次数 29 并保存"),
        ("02", "人机对战", "【成员 A】按 M 进入，演示迷宫、A* 寻路、点按转向 / 长按移动与连续射击"),
        ("03", "反弹与防反", "【成员 A】演示撞墙反弹、正面 1/5 格普通护盾减伤、精准弹反光效与 Esc 暂停"),
        ("04", "双人与结算", "【成员 B】返回菜单按 Q 进入双人对战，展示 HUD 血条/FPS 与对局战绩结算"),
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
    add_text(slide, 8.48, 3.16, 3.85, 1.45,
             "欢迎针对以下内容提问：\n"
             "· 成员 A：App 主循环、Game 仿真、\n"
             "  Tank/Bullet、Collision 与防反 AI\n"
             "· 成员 B：Maze/A*、Renderer 优化、\n"
             "  Settings 配置与 63 项自动测试",
             11.5, MUTED, line_spacing=1.35)
    add_text(slide, 8.48, 5.36, 3.7, 0.36, "TANK WAR  /  TOPIC 05", 11, AMBER, True, name="Segoe UI")
    add_text(slide, 8.48, 5.72, 3.7, 0.32, "2026.12  ·  双人答辩版", 11, FAINT, name="Segoe UI")
    add_page_badge(slide, 20, "双人协作")

    add_notes(slide,
              "【两人协作 · 约 1:30（各 0:45）】下面进入约 1 分半钟的现场实机演示。\n"
              "【成员 B（0:45）】先启动 bin/TankWar.exe 展示主菜单，进入设置页开启 A* 路径显示，"
              "把玩家一开火键重绑为 F、防御键改为 G、子弹反弹次数从 28 调到 29 并保存验证 tankwar.cfg；"
              "随后返回菜单演示 Q 键快速进入双人对战与最终战绩结算，同时请老师留意顶部中央实时 FPS。\n"
              "【成员 A（0:45）】在人机对战中演示随机迷宫、方向键点按原地转向与长按 0.2 秒起步，"
              "演示连续开火、子弹撞墙反弹，重点触发一次正面 1/5 格普通护盾减伤和精准弹反光效，最后按 Esc 展示暂停。\n"
              "【合】我们的汇报与演示到此结束，感谢各位老师聆听，欢迎针对代码实现与设计细节提问！")

    output = DOCS / "答辩PPT.pptx"
    prs.save(output)
    print(f"Saved {output} with {len(prs.slides)} slides")


if __name__ == "__main__":
    build()
