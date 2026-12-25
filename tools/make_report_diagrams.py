# 报告插图使用较窄的 1250 × 800 画布，字号大于幻灯片插图，
# 便于在 A4 纸上阅读。

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_doc_images import Diagram, THEMES, OUT  # noqa: E402


def report_architecture():
    d = Diagram("report_architecture", "light", 1250, 800)
    t = d.theme
    d.title("系统分层架构", "表现层、业务层、算法数据层相互解耦，核心规则可脱离窗口独立测试")

    bands = [
        (112, "表现层", "交互与绘制", t["accent"]),
        (312, "业务层", "对局规则", t["amber"]),
        (512, "算法数据", "路径与配置", t["accent2"]),
    ]
    for y, label, label2, accent in bands:
        d.box(36, y, 1178, 174, fill=t["band"], border=t["border"], radius=18)
        d.draw.rounded_rectangle((d.s(48), d.s(y + 42), d.s(148), d.s(y + 132)),
                                 radius=d.s(14), fill=accent)
        d.text(98, y + 67, label, 20, t["title_bg"], True, anchor="ma")
        d.text(98, y + 99, label2, 15, t["title_bg"], True, anchor="ma")

    def card_row(y, items):
        for (x, title, l1, l2, accent) in items:
            d.box(x, y, 322, 120, shadow=True)
            d.draw.rounded_rectangle((d.s(x + 16), d.s(y + 15), d.s(x + 60), d.s(y + 20)), radius=d.s(3), fill=accent)
            d.text(x + 16, y + 28, title, 24, t["text"], True)
            d.text(x + 16, y + 65, l1, 19, t["muted"])
            d.text(x + 16, y + 91, l2, 19, t["muted"])

    card_row(142, [
        (160, "App", "窗口与消息循环", "输入采集 / 调度", t["accent"]),
        (502, "Renderer", "GDI+ 图形 · GDI 文本", "背景缓存 / 自绘", t["accent"]),
        (844, "UiLayout", "按钮与命中区域", "菜单 / 设置共用", "#5E7BCD"),
    ])
    card_row(342, [
        (160, "Game", "状态机与胜负", "坦克 / 子弹 / 粒子", t["amber"]),
        (502, "Collision / AI", "圆—矩形 · 圆—圆", "视线 / A* / 开火", t["red"]),
        (844, "数据与输入", "Tank / Bullet / Particle", "InputState / Result", t["amber"]),
    ])
    card_row(542, [
        (160, "Maze", "随机 DFS 迷宫", "墙格 / 视线 / 距离场", t["accent2"]),
        (502, "A* Pathfinding", "曼哈顿启发式", "优先队列求最短路", t["accent2"]),
        (844, "Settings", "键位 / 生命 / 防御 / 反弹", "INI 持久化 / 校验", "#8A6BBE"),
    ])

    d.arrow(321, 262, 321, 342, label="每帧 Update", label_offset=(86, -10))
    d.arrow(482, 202, 500, 202)
    d.arrow(650, 262, 482, 340, dashed=True, label="只读状态", label_offset=(58, -18))
    d.arrow(321, 462, 321, 542, label="寻路 / 碰撞", label_offset=(82, -10))

    d.box(36, 704, 1178, 48, fill=t["panel"], border=t["border"], radius=12)
    d.text(58, 715, "Windows API：Win32 窗口消息  ·  GDI 文本与位图呈现  ·  GDI+ 矢量绘制  ·  winmm / dwmapi", 17, t["text"])
    d.text(36, 766, "说明：App 负责窗口、输入和调度；Game 不直接访问窗口或设备上下文；Renderer 只读对局状态。", 14, t["muted"])
    return d.finish()


def report_modules():
    d = Diagram("report_modules", "light", 1250, 800)
    t = d.theme
    d.title("功能模块划分", "菜单、初始化、对局循环、结算构成业务主线；AI、碰撞、渲染与设置各自内聚")

    root_x, root_y, root_w, root_h = 455, 128, 340, 72
    d.draw.rounded_rectangle((d.s(root_x), d.s(root_y), d.s(root_x + root_w), d.s(root_y + root_h)),
                             radius=d.s(36), fill=t["accent"])
    d.text(root_x + root_w / 2, root_y + 20, "单机版坦克大战", 24, t["title_bg"], True)
    d.text(root_x + root_w / 2, root_y + 48, "C++17 · Win32 · GDI/GDI+", 12, t["title_bg"], False, anchor="ma")

    groups = [
        ("游戏流程", t["accent"], ["模式选择", "随机地图", "对局初始化", "结算与重开"]),
        ("对战与 AI", t["amber"], ["键盘移动", "连续射击", "碰撞与子弹反弹", "A* / 视线 / 自动射击"]),
        ("界面与设置", t["purple"], ["动态菜单", "键位重绑", "参数调节", "暂停与提示"]),
        ("表现与质量", t["accent2"], ["GDI+ 绘制", "FPS 显示", "配置持久化", "自动测试"]),
    ]
    group_w, gap, group_y, group_h = 270, 18, 274, 430
    start_x = (1250 - (group_w * 4 + gap * 3)) / 2
    for i, (name, accent, items) in enumerate(groups):
        x = start_x + i * (group_w + gap)
        d.arrow(root_x + root_w / 2, root_y + root_h, x + group_w / 2, group_y - 14,
                color=accent, width=2.0, head=8)
        d.box(x, group_y, group_w, group_h, radius=20)
        d.draw.rounded_rectangle((d.s(x + 16), d.s(group_y + 16), d.s(x + group_w - 16), d.s(group_y + 80)),
                                 radius=d.s(13), fill=accent)
        d.text(x + group_w / 2, group_y + 28, name, 22, t["title_bg"], True, anchor="ma")
        for j, item in enumerate(items):
            yy = group_y + 118 + j * 75
            d.draw.rounded_rectangle((d.s(x + 16), d.s(yy), d.s(x + group_w - 16), d.s(yy + 52)),
                                     radius=d.s(11), fill=t["panel2"], outline=t["border"], width=d.s(1))
            d.draw.ellipse((d.s(x + 28), d.s(yy + 21), d.s(x + 38), d.s(yy + 31)), fill=accent)
            d.text(x + 48, yy + 12, item, 18, t["text"])

    d.text(625, 735, "输入层统一生成 InputState；渲染层只读 Game；设置直接影响移动、开火、生命与防御。", 16, t["muted"], anchor="ma")
    return d.finish()


def report_classes():
    d = Diagram("report_classes", "light", 1250, 800)
    t = d.theme
    d.title("核心类与结构体关系", "窗口、规则、算法与绘制职责分离；AutoPilot 仅用于测试和截图")

    def uml(x, y, w, h, name, stereotype, lines, accent):
        d.box(x, y, w, h, shadow=True)
        d.draw.rounded_rectangle((d.s(x + 1), d.s(y + 1), d.s(x + w - 1), d.s(y + 40)),
                                 radius=d.s(14), fill=accent)
        d.draw.rectangle((d.s(x + 1), d.s(y + 26), d.s(x + w - 1), d.s(y + 41)), fill=accent)
        d.text(x + w / 2, y + 13, name, 23, t["title_bg"], True, anchor="ma")
        d.text(x + w - 12, y + 10, stereotype, 11, t["title_bg"], True, anchor="ra")
        yy = y + 51
        for line in lines:
            d.text(x + 14, yy, line, 18, t["text"])
            yy += 25

    uml(40, 122, 360, 170, "App", "窗口 / 输入", [
        "- hwnd, game, renderer, settings",
        "+ Run(): 消息循环",
        "+ Tick() / OnKeyDown()",
        "+ OnMouseDown() / CaptureScreens()",
    ], t["accent"])
    uml(850, 122, 360, 170, "Renderer", "表现层", [
        "- menuBackground, gameBackdrop",
        "- mazeCache, textQueue",
        "+ Render() / DrawGame()",
        "+ DrawMenu() / DrawHud()",
    ], t["accent"])
    uml(425, 326, 400, 190, "Game", "核心规则", [
        "- maze, tanks[2], bullets, aiPath",
        "- particles, result, seed, time",
        "+ Start() / Update()",
        "+ TryFire() / DamageTank() / UpdateGuard()",
        "+ UpdateAiGuard() / FinishIfNeeded()",
    ], t["amber"])
    uml(40, 596, 350, 160, "Settings", "配置", [
        "- 键位[2][6], fireIntervalMs",
        "- maxHealth, maxBounces, parry / AI %",
        "+ Load() / Save() / Validate()",
    ], t["purple"])
    uml(425, 596, 400, 160, "Maze", "算法数据", [
        "- wall_: Matrix2D<unsigned char>, seed",
        "+ Generate() / FindPath()",
        "+ HasLineOfSight() / CircleHitsWall()",
    ], t["accent2"])
    uml(860, 596, 350, 160, "数据与输入", "struct / enum", [
        "Tank / Bullet / Particle",
        "InputState / GameResult / Screen",
        "AutoPilot 复用 InputState 驱动测试",
    ], "#7B6CC2")

    d.arrow(400, 198, 850, 198, label="调用渲染", label_offset=(0, -22))
    d.arrow(400, 230, 425, 360, label=None)
    d.arrow(220, 292, 220, 596, dashed=True, label="读写配置", label_offset=(56, -10))
    d.arrow(625, 516, 625, 596, label="寻路 / 视线 / 碰撞", label_offset=(-92, -3))
    d.arrow(825, 390, 860, 650, dashed=True, label="组合数据", label_offset=(68, 20))
    d.arrow(825, 360, 900, 292, dashed=True, label="只读", label_offset=(58, -14))
    d.text(40, 776, "说明：Game 通过 Settings 读取键位、生命、防御参数与反弹上限；AutoPilot 不是正式对局的一部分。", 14, t["muted"])
    return d.finish()


def report_flow():
    d = Diagram("report_flow", "light", 1250, 800)
    t = d.theme
    d.title("游戏主流程", "菜单选择模式 → 初始化随机对局 → 循环输入与碰撞 → 击毁后结算")

    def node(x, y, w, h, title, sub="", accent=None, shape="box"):
        accent = accent or t["accent"]
        if shape == "oval":
            d.draw.rounded_rectangle((d.s(x), d.s(y), d.s(x + w), d.s(y + h)),
                                     radius=d.s(h / 2), fill=accent)
            d.text(x + w / 2, y + h / 2 - 15, title, 23, t["title_bg"], True, anchor="ma")
        elif shape == "diamond":
            pts = [(d.s(x + w / 2), d.s(y)), (d.s(x + w), d.s(y + h / 2)),
                   (d.s(x + w / 2), d.s(y + h)), (d.s(x), d.s(y + h / 2))]
            d.draw.polygon(pts, fill=t["panel"], outline=accent)
            d.draw.line(pts + [pts[0]], fill=accent, width=d.s(2))
            d.text(x + w / 2, y + h / 2 - 13, title, 20, t["text"], True, anchor="ma")
        else:
            d.box(x, y, w, h, border=accent, shadow=True)
            d.text(x + w / 2, y + 14, title, 22, t["text"], True, anchor="ma")
            if sub:
                d.text(x + w / 2, y + 45, sub, 17, t["muted"], False, anchor="ma")

    # 第一行
    node(110, 132, 300, 86, "开始", shape="oval", accent=t["accent"])
    node(470, 132, 300, 100, "主菜单", "鼠标选择 / M / Q")
    node(830, 132, 300, 100, "初始化对局", "随机迷宫 · 随机出生点")
    # 第二行从右向左排列
    node(830, 352, 300, 100, "主循环（每帧）", "输入 → Update → Render")
    node(470, 352, 300, 100, "输入 / AI", "键盘 · 视线 · A* · 防御")
    node(110, 352, 300, 100, "移动 / 开火", "格子移动 · 冷却约束")
    # 第三行
    node(110, 572, 300, 100, "子弹 / 护盾 / 碰撞", "反弹 · 自伤 · 精准反射")
    node(470, 558, 300, 126, "坦克被击毁？", shape="diamond", accent=t["red"])
    node(830, 572, 300, 100, "结算", "胜者 · 用时 · 命中")

    d.arrow(410, 175, 468, 175)
    d.arrow(770, 175, 828, 175)
    d.arrow(980, 232, 980, 348)
    d.arrow(828, 400, 772, 400)
    d.arrow(470, 400, 412, 400)
    d.arrow(260, 452, 260, 568)
    d.arrow(410, 622, 468, 622)
    d.arrow(770, 622, 828, 622)
    d.text(798, 600, "是", 16, t["red"], True)

    # 从判断分支返回主循环。
    d.poly_arrow([(620, 558), (620, 520), (980, 520), (980, 454)])
    d.text(640, 496, "否", 16, t["amber"], True)

    d.text(1152, 692, "R / Enter 再来一局\nM / Esc 返回菜单", 13, t["muted"], False, anchor="ra")
    d.text(40, 748, "说明：窗口失去焦点时自动暂停；子弹与坦克的碰撞使用圆形判定，坦克只能沿通道逐格移动。", 14, t["muted"])
    return d.finish()


def main():
    report_architecture()
    report_modules()
    report_classes()
    report_flow()
    print("Generated report diagrams in", OUT)


if __name__ == "__main__":
    main()
