# 生成报告与答辩幻灯片共用的架构图、模块图、类图、流程图和界面规范图。
# 每张图分别导出浅色和深色版本，
# 用于纸质报告和投影展示。

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "images"
OUT.mkdir(parents=True, exist_ok=True)
SHOTS = ROOT / "screenshots"

REGULAR = r"C:\Windows\Fonts\msyh.ttc"
BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

THEMES = {
    "light": {
        "bg": "#F6F8FC",
        "band": "#EDF3FA",
        "panel": "#FFFFFF",
        "panel2": "#F7FAFE",
        "border": "#C7D6E7",
        "text": "#172338",
        "muted": "#5B6F8B",
        "accent": "#0F7D9A",
        "accent2": "#1E8E70",
        "amber": "#C98217",
        "red": "#C74654",
        "purple": "#6B58B8",
        "line": "#53738F",
        "title_bg": "#0E243F",
        "title_text": "#F2F7FF",
    },
    "dark": {
        "bg": "#071120",
        "band": "#0B1B30",
        "panel": "#10243D",
        "panel2": "#0D1D33",
        "border": "#294B72",
        "text": "#E8F0FC",
        "muted": "#91A8C7",
        "accent": "#48DFD0",
        "accent2": "#59D9A0",
        "amber": "#FFB74D",
        "red": "#FF6B78",
        "purple": "#9B8BFF",
        "line": "#68A4CC",
        "title_bg": "#0A182B",
        "title_text": "#F2F7FF",
    },
}


def font(size: float, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(BOLD if bold else REGULAR, int(round(size)))


class Diagram:
    def __init__(self, name: str, theme_name: str, width: int = 1600, height: int = 900, scale: int = 2):
        self.name = name
        self.theme_name = theme_name
        self.theme = THEMES[theme_name]
        self.width = width
        self.height = height
        self.scale = scale
        self.image = Image.new("RGB", (width * scale, height * scale), self.theme["bg"])
        self.draw = ImageDraw.Draw(self.image)

    # 坐标均按最终输出图像的像素传入。
    def s(self, value: float) -> int:
        return int(round(value * self.scale))

    def box(self, x, y, w, h, fill=None, border=None, radius=18, width=2, shadow=False):
        t = self.theme
        fill = fill or t["panel"]
        border = border or t["border"]
        if shadow:
            self.draw.rounded_rectangle(
                (self.s(x + 4), self.s(y + 7), self.s(x + w + 4), self.s(y + h + 7)),
                radius=self.s(radius), fill=self.blend(t["bg"], "#000000", 0.06)
            )
        self.draw.rounded_rectangle(
            (self.s(x), self.s(y), self.s(x + w), self.s(y + h)),
            radius=self.s(radius), fill=fill, outline=border, width=max(1, self.s(width))
        )

    def card(self, x, y, w, h, title, lines, accent=None, title_size=23, body_size=16,
             radius=16, badge=None):
        t = self.theme
        accent = accent or t["accent"]
        self.box(x, y, w, h, shadow=True)
        # 顶部强调色条
        self.draw.rounded_rectangle(
            (self.s(x + 18), self.s(y + 16), self.s(x + 18 + 46), self.s(y + 21)),
            radius=self.s(3), fill=accent
        )
        self.text(x + 18, y + 28, title, title_size, t["text"], True)
        if badge:
            self.text(x + w - 16, y + 28, badge, 13, accent, True, anchor="ra")
        cursor = y + 28 + title_size + 13
        for line in lines:
            self.text(x + 18, cursor, line, body_size, t["muted"])
            cursor += body_size + 8

    def text(self, x, y, text, size, color, bold=False, anchor="la"):
        f = font(size * self.scale, bold)
        self.draw.text((self.s(x), self.s(y)), text, font=f, fill=color, anchor=anchor)

    def pill(self, x, y, w, h, text, fill, text_color, size=16):
        self.draw.rounded_rectangle(
            (self.s(x), self.s(y), self.s(x + w), self.s(y + h)),
            radius=self.s(h / 2), fill=fill
        )
        self.text(x + w / 2, y + h / 2 - 1, text, size, text_color, True, anchor="mm")

    def arrow(self, x1, y1, x2, y2, color=None, width=2.6, dashed=False, head=11, label=None,
              label_offset=(0, -18), label_bg=None):
        t = self.theme
        color = color or t["line"]
        # 缩短连线，给箭头留出空间。
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy)
        if length < 1:
            return
        ux, uy = dx / length, dy / length
        ex, ey = x2 - ux * head, y2 - uy * head
        if dashed:
            dash, gap = 12, 8
            total = math.hypot(ex - x1, ey - y1)
            steps = int(total // (dash + gap)) + 1
            for i in range(steps):
                a = i * (dash + gap)
                b = min(a + dash, total)
                if a >= total:
                    break
                self.draw.line(
                    (self.s(x1 + ux * a), self.s(y1 + uy * a), self.s(x1 + ux * b), self.s(y1 + uy * b)),
                    fill=color, width=max(1, self.s(width))
                )
        else:
            self.draw.line((self.s(x1), self.s(y1), self.s(ex), self.s(ey)),
                           fill=color, width=max(1, self.s(width)))
        # 箭头尖端
        px, py = -uy, ux
        hw = head * 0.5
        self.draw.polygon([
            (self.s(x2), self.s(y2)),
            (self.s(ex + px * hw), self.s(ey + py * hw)),
            (self.s(ex - px * hw), self.s(ey - py * hw)),
        ], fill=color)
        if label:
            lx, ly = (x1 + x2) / 2 + label_offset[0], (y1 + y2) / 2 + label_offset[1]
            bg = label_bg or t["bg"]
            w = self.text_width(label, 14, True) + 16
            h = 24
            self.draw.rounded_rectangle((self.s(lx - w / 2), self.s(ly - h / 2),
                                         self.s(lx + w / 2), self.s(ly + h / 2)),
                                        radius=self.s(8), fill=bg)
            self.text(lx, ly - 1, label, 14, color, True, anchor="mm")

    def poly_arrow(self, points, color=None, width=2.6, head=11):
        t = self.theme
        color = color or t["line"]
        for a, b in zip(points[:-1], points[1:]):
            self.draw.line((self.s(a[0]), self.s(a[1]), self.s(b[0]), self.s(b[1])),
                           fill=color, width=max(1, self.s(width)))
        (x1, y1), (x2, y2) = points[-2], points[-1]
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy)
        if length > 0.01:
            ux, uy = dx / length, dy / length
            ex, ey = x2 - ux * head, y2 - uy * head
            px, py = -uy, ux
            hw = head * 0.5
            self.draw.polygon([
                (self.s(x2), self.s(y2)),
                (self.s(ex + px * hw), self.s(ey + py * hw)),
                (self.s(ex - px * hw), self.s(ey - py * hw)),
            ], fill=color)

    def text_width(self, text, size, bold=False):
        f = font(size * self.scale, bold)
        return self.draw.textlength(text, font=f) / self.scale

    def title(self, title, subtitle=None, dark_banner=True):
        t = self.theme
        if dark_banner:
            self.draw.rectangle((0, 0, self.s(self.width), self.s(106)), fill=t["title_bg"])
            self.draw.rectangle((0, self.s(104), self.s(self.width), self.s(107)), fill=t["accent"])
            self.text(56, 28, title, 34, t["title_text"], True)
            if subtitle:
                self.text(58, 73, subtitle, 16, "#A9BDD8")
        else:
            self.text(56, 36, title, 34, t["text"], True)
            if subtitle:
                self.text(58, 80, subtitle, 16, t["muted"])

    def blend(self, c1, c2, amount):
        def rgb(value):
            value = value.lstrip("#")
            return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))
        a, b = rgb(c1), rgb(c2)
        return "#%02X%02X%02X" % tuple(int(a[i] + (b[i] - a[i]) * amount) for i in range(3))

    def finish(self):
        out = self.image.resize((self.width, self.height), Image.LANCZOS)
        path = OUT / f"{self.name}_{self.theme_name}.png"
        out.save(path, optimize=True)
        return path


def draw_title_slides():
    pass


def architecture(theme: str):
    d = Diagram("architecture", theme)
    t = d.theme
    d.title("系统总体架构", "表现层、业务层、算法数据层分层解耦；核心计算不依赖窗口，可自动测试")

    # 架构分层
    layers = [
        (118, 182, "表现\n交互", "App / Renderer / UiLayout / Assets", t["accent"]),
        (330, 190, "业务\n规则", "Game / Tank / Bullet / Collision / AI", t["amber"]),
        (550, 190, "算法\n数据", "Maze / A* / Settings / TemplateUtils", t["accent2"]),
    ]
    for y, h, label, _, accent in layers:
        d.box(58, y, 1484, h, fill=t["band"], border=t["border"], radius=20)
        d.draw.rounded_rectangle((d.s(70), d.s(y + 34), d.s(174), d.s(y + 34 + 112)),
                                 radius=d.s(14), fill=accent)
        d.text(122, y + 62, label, 20, t["title_bg"], True, anchor="ma")
        d.text(122, y + 124, "层", 13, t["title_bg"], True, anchor="ma")

    # 第一层模块
    d.card(196, 150, 300, 100, "App", ["窗口消息循环", "输入采集与状态调度"], t["accent"], 20, 13)
    d.card(522, 150, 330, 100, "Renderer", ["菜单 / 棋盘 / 坦克 / HUD", "GDI+ 图形、GDI 文本"], t["accent"], 20, 13)
    d.card(878, 150, 250, 100, "UiLayout", ["按钮与命中区域", "菜单 / 设置共用"], "#5E7BCD", 20, 13)
    d.card(1154, 150, 332, 100, "Assets", ["背景图、图标资源", "离线缓存与绘制"], "#5E7BCD", 20, 13)

    # 第二层模块
    d.card(196, 356, 360, 132, "Game", ["对局状态机、输入、胜负", "Tank / Bullet / 粒子效果"], t["amber"], 22, 14)
    d.card(582, 356, 304, 132, "Tank / Bullet", ["位置、方向、冷却、生命 / 防御", "子弹速度、反弹次数"], t["amber"], 22, 14)
    d.card(912, 356, 270, 132, "Collision", ["圆—矩形碰撞", "圆—圆碰撞"], t["red"], 22, 14)
    d.card(1208, 356, 278, 132, "AI Controller", ["视线判断", "A* 路径跟随 / 开火"], t["amber"], 22, 14)

    # 第三层模块
    d.card(196, 576, 320, 132, "Maze", ["随机 DFS 迷宫", "墙格、连通性、距离场"], t["accent2"], 22, 14)
    d.card(542, 576, 270, 132, "A* Pathfinding", ["曼哈顿启发式", "优先队列求最短路径"], t["accent2"], 22, 14)
    d.card(838, 576, 300, 132, "Settings", ["键位、生命、防御 / 反弹", "INI 读写与冲突检查"], "#8A6BBE", 22, 14)
    d.card(1164, 576, 322, 132, "TemplateUtils", ["Vec2<T> / Matrix2D<T>", "ClampValue / 泛型容器"], "#8A6BBE", 22, 14)

    # 底部接口说明
    d.box(58, 772, 1484, 62, fill=t["panel"], border=t["border"], radius=14)
    d.pill(78, 786, 178, 34, "Windows 平台", t["accent"], t["title_bg"], 14)
    d.text(278, 790, "Win32 API   ·   GDI   ·   GDI+   ·   winmm   ·   dwmapi", 18, t["text"], True)

    # 只绘制代表性的依赖关系，避免连线相互遮挡。
    d.arrow(496, 196, 520, 196)
    d.arrow(346, 250, 346, 354, label="每帧 Update", label_offset=(84, -12))
    d.arrow(650, 252, 510, 350, dashed=True, label="只读状态", label_offset=(58, -18))
    d.arrow(350, 488, 350, 572, label="寻路 / 碰撞", label_offset=(86, -10))
    d.arrow(516, 642, 540, 642)

    d.text(58, 852, "实线：调用 / 组合   虚线：只读引用或参数传递", 14, t["muted"])
    return d.finish()


def modules(theme: str):
    d = Diagram("modules", theme)
    t = d.theme
    d.title("功能模块划分", "围绕“菜单 → 对局 → 结算”的主线拆分功能，算法与界面分别封装")

    root_x, root_y, root_w, root_h = 590, 132, 420, 74
    d.draw.rounded_rectangle((d.s(root_x), d.s(root_y), d.s(root_x + root_w), d.s(root_y + root_h)),
                             radius=d.s(37), fill=t["accent"])
    d.text(root_x + root_w / 2, root_y + 22, "单机版坦克大战", 27, t["title_bg"], True)
    d.text(root_x + root_w / 2, root_y + 52, "TANK WAR  ·  C++ / Win32 / GDI+", 13,
           t["title_bg"], True, anchor="ma")

    groups = [
        ("游戏流程", t["accent"], ["模式选择", "随机地图", "对局初始化", "结算与重开"]),
        ("对战逻辑", t["amber"], ["键盘移动", "连续射击", "碰撞检测", "反弹与自伤"]),
        ("电脑 AI", t["red"], ["A* 最短路", "线路追踪", "视线判断", "自动射击"]),
        ("界面与设置", t["purple"], ["动态菜单", "键位重绑", "参数调节", "暂停与提示"]),
        ("表现与质量", t["accent2"], ["GDI+ 绘制", "FPS 显示", "配置持久化", "自动测试"]),
    ]
    group_w, group_gap, group_y, group_h = 275, 24, 278, 500
    start_x = (1600 - (group_w * 5 + group_gap * 4)) / 2
    for i, (name, accent, items) in enumerate(groups):
        x = start_x + i * (group_w + group_gap)
        # 连接线
        d.arrow(root_x + root_w / 2, root_y + root_h, x + group_w / 2, group_y - 12,
                color=accent, width=2.2, head=9)
        d.draw.rounded_rectangle((d.s(x), d.s(group_y), d.s(x + group_w), d.s(group_y + group_h)),
                                 radius=d.s(22), fill=t["panel"], outline=t["border"], width=d.s(2))
        d.draw.rounded_rectangle((d.s(x + 18), d.s(group_y + 18), d.s(x + group_w - 18), d.s(group_y + 88)),
                                 radius=d.s(14), fill=accent)
        d.text(x + group_w / 2, group_y + 28, name, 24, t["title_bg"], True, anchor="ma")
        for j, item in enumerate(items):
            yy = group_y + 132 + j * 84
            d.draw.rounded_rectangle((d.s(x + 20), d.s(yy), d.s(x + group_w - 20), d.s(yy + 56)),
                                     radius=d.s(12), fill=t["panel2"], outline=t["border"], width=d.s(1))
            d.draw.ellipse((d.s(x + 36), d.s(yy + 23), d.s(x + 46), d.s(yy + 33)), fill=accent)
            d.text(x + 58, yy + 12, item, 17, t["text"], False)
    d.text(58, 830, "功能模块之间通过 Game 的公共接口交换状态，渲染器只读对局数据，输入与设置统一换算为 InputState。", 15, t["muted"])
    return d.finish()


def classes(theme: str):
    d = Diagram("classes", theme)
    t = d.theme
    d.title("核心类与结构体关系", "负责窗口、规则、寻路和绘制的对象职责分明，便于替换与测试")

    def uml(x, y, w, h, name, stereotype, members, methods, accent):
        d.box(x, y, w, h, shadow=True)
        d.draw.rounded_rectangle((d.s(x + 1), d.s(y + 1), d.s(x + w - 1), d.s(y + 45)),
                                 radius=d.s(15), fill=accent)
        # 用矩形补齐标题栏底部圆角。
        d.draw.rectangle((d.s(x + 1), d.s(y + 30), d.s(x + w - 1), d.s(y + 46)), fill=accent)
        d.text(x + w / 2, y + 19, name, 21, t["title_bg"], True, anchor="ma")
        if stereotype:
            d.text(x + w - 12, y + 12, stereotype, 11, t["title_bg"], True, anchor="ra")
        line_y = y + 50
        for member in members:
            d.text(x + 14, line_y, member, 13, t["text"])
            line_y += 20
        if methods:
            d.draw.line((d.s(x + 12), d.s(line_y + 4), d.s(x + w - 12), d.s(line_y + 4)),
                        fill=t["border"], width=d.s(1))
            line_y += 12
            for method in methods:
                d.text(x + 14, line_y, method, 13, t["muted"])
                line_y += 20

    uml(70, 150, 430, 195, "App", "窗口/输入", [
        "- hwnd, screen, game, renderer", "- settings, frameBuffer",
        "- waitingForKey / mouse state"
    ], [
        "+ Run(): 消息循环", "+ Tick(dt) / OnKeyDown() / OnMouseDown()", "+ CaptureScreens()"
    ], t["accent"])
    uml(560, 310, 500, 205, "Game", "核心规则", [
        "- maze, tanks[2], bullets, particles", "- aiPath, result, effectRng",
        "- mode, seed, time"
    ], [
        "+ Start(mode, settings, seed)", "+ Update(input, dt, settings)",
        "+ TryFire() / DamageTank() / FinishIfNeeded()"
    ], t["amber"])
    uml(1120, 150, 410, 190, "Renderer", "表现层", [
        "- menuBackground, gameBackdrop", "- mazeCache, cachedSeed",
        "- text queue / GDI font cache"
    ], [
        "+ Render(g, state, settings, game)",
        "+ DrawMenu() / DrawGame() / DrawHud()"
    ], t["accent"])
    uml(70, 610, 420, 190, "Settings", "配置", [
        "- up/down/left/right/fire/guard[2]", "- maxHealth, maxBounces, parry / AI %",
        "- showAiPath"
    ], [
        "+ Load() / Save()", "+ Validate() / GetKey() / SetKey()"
    ], t["purple"])
    uml(560, 610, 470, 190, "Maze", "算法数据", [
        "- wall_: Matrix2D<unsigned char>", "- seed_",
        "- 35x24 grid / 31 px cells"
    ], [
        "+ Generate(seed)", "+ FindPath(a, b) / HasLineOfSight()", "+ CircleHitsWall()"
    ], t["accent2"])
    uml(1110, 610, 420, 190, "AutoPilot", "测试/采集", [
        "- path_, goal_",
        "- 与 Game 公共接口交互"
    ], [
        "+ Think(game, player): InputState",
        "  用真实输入接口驱动自动对局"
    ], t["amber"])

    # 数据结构框
    d.box(1090, 380, 440, 170, shadow=True)
    d.text(1310, 395, "Tank / Bullet / Particle", 18, t["text"], True, anchor="ma")
    d.text(1108, 432, "struct Tank  { pos, dir, hp/maxHp, guarding, ... }", 13, t["muted"])
    d.text(1108, 458, "struct Bullet { id, pos, velocity, owner, bounces }", 13, t["muted"])
    d.text(1108, 484, "struct Particle { pos, velocity, life, color }", 13, t["muted"])
    d.text(1108, 512, "struct InputState / GameResult / Settings", 13, t["muted"])

    # 类间关系
    d.arrow(500, 250, 560, 360, label="调用 Update / 开始对局", label_offset=(92, -38))
    d.arrow(500, 200, 1120, 200, label="调用渲染", label_offset=(0, -22))
    d.arrow(280, 345, 280, 610, label="读写配置", label_offset=(50, -8), dashed=True)
    d.arrow(800, 515, 800, 610, label="寻路 / 视线 / 碰撞", label_offset=(-120, -3))
    d.arrow(1060, 390, 1090, 390)
    d.arrow(1060, 330, 1120, 330, dashed=True)
    d.text(70, 838, "说明：AutoPilot 仅用于自动化测试和截图采集；正式对局由键盘或鼠标通过 InputState 驱动 Game。", 14, t["muted"])
    return d.finish()


def flow_game(theme: str):
    d = Diagram("flow_game", theme)
    t = d.theme
    d.title("游戏主流程", "从菜单选择到对局结束，任何一方坦克被击毁都会进入结算")

    def node(x, y, w, h, title, sub="", accent=None, shape="box"):
        accent = accent or t["accent"]
        if shape == "oval":
            d.draw.rounded_rectangle((d.s(x), d.s(y), d.s(x + w), d.s(y + h)),
                                     radius=d.s(h / 2), fill=accent)
            d.text(x + w / 2, y + h / 2 - 14, title, 21, t["title_bg"], True, anchor="ma")
        elif shape == "diamond":
            points = [(d.s(x + w / 2), d.s(y)), (d.s(x + w), d.s(y + h / 2)),
                      (d.s(x + w / 2), d.s(y + h)), (d.s(x), d.s(y + h / 2))]
            d.draw.polygon(points, fill=t["panel"], outline=accent)
            d.draw.line(points + [points[0]], fill=accent, width=d.s(2))
            d.text(x + w / 2, y + h / 2 - 11, title, 18, t["text"], True, anchor="ma")
        else:
            d.box(x, y, w, h, fill=t["panel"], border=accent, shadow=True)
            d.text(x + w / 2, y + 15, title, 18, t["text"], True, anchor="ma")
            if sub:
                d.text(x + w / 2, y + 45, sub, 12.5, t["muted"], False, anchor="ma")

    # 主流程
    node(700, 126, 200, 52, "开始", shape="oval", accent=t["accent"])
    node(620, 206, 360, 74, "主菜单", "鼠标选择 / M 开始 / Q 快速双人")
    node(620, 310, 360, 94, "初始化对局", "随机迷宫 · 随机出生点 · 生命与冷却")
    node(620, 436, 360, 74, "主循环（每帧）", "输入采集 → Update → Render")
    node(620, 542, 360, 84, "输入 / AI / 移动 / 开火 / 防御", "键盘 + 设置键位；电脑用 A* 寻路")
    node(620, 658, 360, 86, "子弹反弹 · 碰撞 · 伤害", "圆—矩形 / 圆—圆 / 自伤规则")
    node(560, 780, 480, 92, "是否有坦克被击毁？", shape="diamond", accent=t["red"])
    node(1120, 780, 390, 92, "结算", "胜者 · 用时 · 命中 / 开火", accent=t["amber"])

    # 左侧说明卡片
    cards = [
        (250, "模式入口", "人机：M / 双人：M 或 Q", "鼠标单击选中，再次单击开始", t["accent"]),
        (378, "可配置项", "每个玩家的移动键与开火键", "生命 / 反弹 / 精准窗口 / AI 概率", t["purple"]),
        (506, "碰撞检测", "子弹—墙：圆形与矩形（AABB）", "子弹—坦克：圆形与圆形", t["red"]),
        (634, "结束条件", "任意坦克生命归零即结束", "双方同帧被毁则记为平局", t["accent2"]),
    ]
    for y, title, line1, line2, accent in cards:
        d.box(90, y, 380, 100, fill=t["band"], border=t["border"], shadow=True)
        d.draw.rounded_rectangle((d.s(110), d.s(y + 18), d.s(156), d.s(y + 23)), radius=d.s(3), fill=accent)
        d.text(110, y + 32, title, 17, accent, True)
        d.text(110, y + 59, line1, 13, t["text"])
        d.text(110, y + 79, line2, 13, t["muted"])

    # 连接主流程的向下箭头
    d.arrow(800, 178, 800, 202)
    d.arrow(800, 280, 800, 306)
    d.arrow(800, 404, 800, 432)
    d.arrow(800, 510, 800, 538)
    d.arrow(800, 626, 800, 654)
    d.arrow(800, 744, 800, 776)

    # 结算分支
    d.arrow(1040, 826, 1118, 826)
    d.text(1064, 798, "是", 15, t["red"], True)
    d.poly_arrow([(560, 826), (500, 826), (500, 473), (618, 473)])
    d.text(512, 492, "否", 15, t["amber"], True)

    # 在结算卡片内提示重新开始操作。
    d.text(1315, 847, "R / Enter 再来一局  ·  M / Esc 返回菜单", 11.5, t["muted"], False, anchor="ma")
    return d.finish()


def flow_ai(theme: str):
    d = Diagram("flow_ai", theme)
    t = d.theme
    d.title("电脑坦克决策与防御流程", "每帧判断视线与防御；没有视线时沿 A* 最短路推进，有视线时瞄准并尝试开火")

    def node(x, y, w, h, title, sub="", accent=None, shape="box"):
        accent = accent or t["amber"]
        if shape == "oval":
            d.draw.rounded_rectangle((d.s(x), d.s(y), d.s(x + w), d.s(y + h)),
                                     radius=d.s(h / 2), fill=accent)
            d.text(x + w / 2, y + h / 2 - 13, title, 20, t["title_bg"], True, anchor="ma")
        elif shape == "diamond":
            points = [(d.s(x + w / 2), d.s(y)), (d.s(x + w), d.s(y + h / 2)),
                      (d.s(x + w / 2), d.s(y + h)), (d.s(x), d.s(y + h / 2))]
            d.draw.polygon(points, fill=t["panel"], outline=accent)
            d.draw.line(points + [points[0]], fill=accent, width=d.s(2))
            d.text(x + w / 2, y + h / 2 - 14, title, 18, t["text"], True, anchor="ma")
        else:
            d.box(x, y, w, h, fill=t["panel"], border=accent, shadow=True)
            d.text(x + w / 2, y + 15, title, 19, t["text"], True, anchor="ma")
            if sub:
                d.text(x + w / 2, y + 46, sub, 13, t["muted"], False, anchor="ma")

    node(660, 128, 280, 56, "进入 UpdateAi", shape="oval", accent=t["accent"])
    node(600, 226, 400, 88, "双方坦克均存活？", shape="diamond", accent=t["red"])
    node(1130, 212, 340, 82, "本帧直接返回", "主循环负责结算", accent=t["muted"])
    node(600, 376, 400, 96, "存在直线视线？", shape="diamond", accent=t["amber"])
    node(90, 550, 340, 100, "A* 求最短路", "Maze::FindPath")
    node(90, 698, 340, 100, "沿下一格移动", "TryStartStep")
    node(1170, 550, 340, 100, "瞄准玩家", "设置方向 · 等待反应")
    node(1170, 698, 340, 100, "尝试开火", "TryFire + 冷却约束")
    node(650, 812, 300, 54, "返回主循环", shape="oval", accent=t["accent"])

    # 左上角的约束说明
    d.box(90, 150, 390, 225, fill=t["band"], border=t["border"], shadow=True)
    d.draw.rounded_rectangle((d.s(110), d.s(168), d.s(156), d.s(173)), radius=d.s(3), fill=t["amber"])
    d.text(110, 181, "决策约束", 17, t["amber"], True)
    for i, line in enumerate([
        "视线仅限同一行 / 列，且中间无墙格",
        "A* 仅在无视线时重算，返回最短路径",
        "反应延迟 0.38 s，初始延迟 0.75 s",
        "到达格子中心后重算，不可穿过坦克",
        "每帧末尾 UpdateAiGuard：先判精准 20%",
        "再判普通 70%；所有 owner 均可触发",
        "只用正面 1/5 格",
    ]):
        d.text(110, 211 + i * 25, line, 12.5, t["text"])

    # 流程箭头
    d.arrow(800, 184, 800, 222)
    d.arrow(1000, 270, 1126, 254)
    d.text(1050, 236, "否", 15, t["red"], True)
    d.arrow(800, 314, 800, 372)
    d.text(816, 334, "是", 15, t["accent2"], True)

    d.poly_arrow([(600, 424), (520, 424), (520, 490), (260, 490), (260, 546)])
    d.text(532, 446, "否", 15, t["amber"], True)
    d.poly_arrow([(1000, 424), (1340, 424), (1340, 546)])
    d.text(1020, 392, "是", 15, t["amber"], True)

    d.arrow(260, 650, 260, 694)
    d.arrow(1340, 650, 1340, 694)

    d.poly_arrow([(260, 798), (260, 840), (646, 840)])
    d.poly_arrow([(1340, 798), (1340, 840), (954, 840)])

    return d.finish()


def ui_design_board():
    t = THEMES["dark"]
    width, height = 1600, 1060
    image = Image.new("RGB", (width, height), t["bg"])
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, width, 106), fill=t["title_bg"])
    draw.rectangle((0, 104, width, 107), fill=t["accent"])
    f = font(36, True)
    draw.text((56, 25), "界面设计", font=f, fill=t["title_text"])
    draw.text((58, 76), "深色军事科技风 · 青绿玩家 / 琥珀对手 / 红色电脑 · 高对比可读性", font=font(17), fill="#A9BDD8")

    shots = [
        ("screenshots/01_menu.png", "主菜单", 60, 150, 520),
        ("screenshots/03_gameplay_ai.png", "人机对战 + A* 路径", 570, 150, 520),
        ("screenshots/02_settings.png", "游戏设置", 60, 570, 520),
        ("screenshots/04_gameplay_pvp.png", "双人对战", 570, 570, 520),
    ]
    for rel, label, x, y, w in shots:
        path = ROOT / rel
        img = Image.open(path).convert("RGB").resize((w, int(w * 0.68)), Image.LANCZOS)
        image.paste(img, (x, y))
        draw.rectangle((x, y, x + w, y + int(w * 0.68)), outline="#2D4F75", width=2)
        draw.text((x, y + int(w * 0.68) + 10), label, font=font(20, True), fill=t["text"])

    # 右侧的界面参数面板
    x0 = 1120
    draw.rounded_rectangle((x0, 150, 1540, 1010), radius=22, fill="#0C1C31", outline="#2A4A70", width=2)
    draw.text((x0 + 24, 170), "设计规范", font=font(25, True), fill=t["text"])
    draw.text((x0 + 24, 210), "颜色", font=font(16, True), fill=t["muted"])
    palette = [
        ("背景", "#071120", "#071120"), ("面板", "#10243D", "#10243D"),
        ("青绿", "#48DFD0", "#48DFD0"), ("琥珀", "#FFB74D", "#FFB74D"),
        ("警示红", "#FF6B78", "#FF6B78"), ("正文", "#E8F0FC", "#E8F0FC"),
    ]
    for i, (name, value, fill) in enumerate(palette):
        x = x0 + 24 + (i % 2) * 176
        y = 242 + (i // 2) * 58
        draw.rounded_rectangle((x, y, x + 38, y + 38), radius=10, fill=fill, outline="#365B84", width=1)
        draw.text((x + 50, y - 1), name, font=font(16, True), fill=t["text"])
        draw.text((x + 50, y + 21), value, font=font(12), fill=t["muted"])

    draw.text((x0 + 24, 432), "字体", font=font(16, True), fill=t["muted"])
    draw.text((x0 + 24, 460), "Microsoft YaHei UI / Segoe UI", font=font(18, True), fill=t["text"])
    draw.text((x0 + 24, 492), "设计稿 88 / 34 / 14–16 px，运行时统一 ×1.3", font=font(14), fill=t["muted"])
    draw.text((x0 + 24, 544), "布局", font=font(16, True), fill=t["muted"])
    for i, line in enumerate([
        "固定 1300 × 884 客户区（25:17）",
        "棋盘 35 × 24 格，单格 31 px，主视区 1085 × 744",
        "11×7 组合 · 2×2 房间 + 2 格宽门，墙间距 ≥ 2 格",
        "HUD 78 px，底部操作提示与 FPS 状态",
        "鼠标点击卡片选择模式，再点一次或按 M 开始",
    ]):
        draw.text((x0 + 24, 574 + i * 32), "· " + line, font=font(14), fill=t["text"])

    draw.text((x0 + 24, 742), "交互与反馈", font=font(16, True), fill=t["muted"])
    for i, line in enumerate([
        "菜单悬停高亮、选中卡片呼吸边框",
        "按键框等待输入时显示“请按下新按键…”",
        "受击坦克闪白、防御护盾与光效、结果面板统计",
        "A* 路径使用青色虚线与节点圆点",
    ]):
        draw.text((x0 + 24, 772 + i * 32), "· " + line, font=font(14), fill=t["text"])

    image.save(OUT / "ui_design_board.png", optimize=True)


def main():
    for theme in ("light", "dark"):
        architecture(theme)
        modules(theme)
        classes(theme)
        flow_game(theme)
        flow_ai(theme)
    ui_design_board()
    print("Generated diagrams in", OUT)


if __name__ == "__main__":
    main()
