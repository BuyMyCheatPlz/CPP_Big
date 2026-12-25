# 将答辩幻灯片的演讲者备注导出为 Markdown 讲稿（双人 12 分钟 · 大白话清晰版）。
# 以幻灯片备注为准，自动生成双人分工时间总表，避免讲稿与页面内容脱节。

from __future__ import annotations

from pathlib import Path

from pptx import Presentation

ROOT = Path(__file__).resolve().parent.parent
PPTX = ROOT / "docs" / "答辩PPT.pptx"
OUTPUT = ROOT / "docs" / "答辩讲稿.md"

# (页面标题, 主讲人, 核心对应代码模块, 建议时长秒数)
SLIDE_META = [
    ("单机版坦克大战游戏设计与实现", "成员 B", "开场与双人分工介绍", 20),
    ("项目全貌：完成十项课程要求 + 四项扩展玩法", "成员 B", "功能清单与扩展玩法", 30),
    ("技术选择与基础代码：不依赖第三方库，按职责分 6 个目录", "成员 B", "`common/`（`GameProfile` / `TemplateUtils` / `RandomIndex`）", 25),
    ("系统分层架构", "成员 B", "逻辑与画面分离的整体结构", 25),
    ("Maze 模块：不卡坦克的随机迷宫与 A* 找路", "成员 B", "`world/Maze.h/.cpp`（房间生成、出生点、A*、视线）", 35),
    ("App 程序主控：三种启动方式、主循环与两种按键读取", "成员 A", "`main.cpp`、`app/App.h/.cpp`", 50),
    ("核心类与对象关系", "成员 A", "`App` 管理关系、`Game` 拆分结构、`AutoPilot`", 35),
    ("游戏主流程与固定 60Hz 更新", "成员 A", "`game/Game.cpp`（`Start` / `Update` / `Step`）", 45),
    ("坦克、子弹与粒子数据设计，以及“轻点转向 / 长按移动”", "成员 A", "`Tank` / `Bullet` / `ParticleSystem`、`GameMovement.cpp`", 50),
    ("Collision 模块：三类碰撞与 2.5 像素小步检测", "成员 A", "`world/Collision.h/.cpp`、自伤规则与编译期检查", 50),
    ("正面防御与精准反弹：只护车头前方 1/5 格", "成员 A", "`InGuardZone`、`UpdateGuard`、`ResolveContact`", 45),
    ("电脑坦克决策与防反流程", "成员 A", "`game/GameAi.cpp`（视线射击、A* 追击、概率防御）", 40),
    ("画面绘制与按钮布局：画得好看，点得准确", "成员 B", "`render/`（`Renderer` / `MenuScene` / `UiLayout`）", 30),
    ("设置界面与配置文件：12 个键位、6 项参数、安全保存", "成员 B", "`app/AppSettings.cpp`、`GameTypes.cpp`、`tankwar.cfg`", 25),
    ("流畅度优化：把帧率从 15 FPS 提到 58 FPS", "成员 B", "图片缓存、文字集中绘制、`SetDIBitsToDevice`", 35),
    ("三层测试验证：75 项自动检查 + 真窗口脚本 + 帧率日志", "成员 B", "`testing/SelfTest.cpp`、`AutoPilot`、`gui_smoke_test.ps1`", 30),
    ("开发踩过的三个坑，以及怎么解决", "成员 B", "出生点越界、跨盾与双人死锁、15 FPS 卡顿", 25),
    ("开发协作方式与双人分工", "成员 B", "辅助工具把关与双人分工表", 20),
    ("已完成内容与后续改进计划", "成员 B", "项目总结与后续完善方向", 15),
    ("现场演示与 Q&A", "双人协作", "实机演示（A 0:45 + B 0:45）与老师提问", 90),
]

CHECKLIST = """---

## 演示前检查清单

- [ ] 运行 `bin/TankWar.exe --selftest`，确认退出码为 0、报告为 `75/75`。
- [ ] 删除或备份 `bin/tankwar.cfg`，让现场演示从默认键位开始。
- [ ] 两位同学提前演练交接点：**第 5 页 → 第 6 页（B 交 A）**、**第 12 页 → 第 13 页（A 交 B）**、**第 20 页演示配合**。
- [ ] 打开 `docs/答辩PPT.pptx` 或 `docs/答辩PPT.pdf`，确认 20 页翻页与主讲人标签显示正常。
- [ ] 成员 B 提前试一遍设置页：改绑 `F / G`、把反弹次数调到 `29`、打开 A* 路径显示并保存。
- [ ] 成员 A 提前熟悉人机对战里的“轻点转向 / 长按 0.2 秒起步”、正面举盾和 0.2 秒精准反弹手感。
- [ ] 如果教室投影仪分辨率不高，直接用默认窗口演示，不要拉伸窗口；PPT 为 16:9 比例。
"""


def fmt_mmss(seconds: int) -> str:
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def main() -> None:
    presentation = Presentation(PPTX)

    total_a = sum(sec for _, spk, _, sec in SLIDE_META if spk == "成员 A") + 45
    total_b = sum(sec for _, spk, _, sec in SLIDE_META if spk == "成员 B") + 45
    ppt_a = sum(sec for _, spk, _, sec in SLIDE_META if spk == "成员 A")
    ppt_b = sum(sec for _, spk, _, sec in SLIDE_META if spk == "成员 B")
    total_all = sum(sec for _, _, _, sec in SLIDE_META)

    lines = [
        "# 答辩讲稿（双人 12 分钟 · 大白话清晰版 · 与 PPT 备注同步）",
        "",
        "> 本讲稿由 `docs/答辩PPT.pptx` 的演讲者备注自动导出，页码和内容与 PPT 完全一致。",
        "",
        "## 双人分工与时间分配总览",
        "",
        "| 角色 | 负责代码模块 | 负责页码 | PPT 讲解 | 现场演示 | 合计时间 |",
        "|---|---|---|---:|---:|---:|",
        f"| **成员 A** | `main`、`app/`（窗口与主循环）、`game/`（对局、坦克/子弹/粒子、电脑 AI）、`world/Collision`（碰撞反弹与防御） | 第 6–12 页（连续 7 页） | {fmt_mmss(ppt_a)} | 00:45 | **{fmt_mmss(total_a)}** |",
        f"| **成员 B** | 概览与需求、`common/`（参数、模板与设置）、架构、`world/Maze`（迷宫与 A*）、`render/`（画面与流畅度优化）、`testing/`（75 项测试）、复盘与总结 | 第 1–5 页 + 第 13–19 页（共 12 页） | {fmt_mmss(ppt_b)} | 00:45 | **{fmt_mmss(total_b)}** |",
        f"| **合计** | 全部 6 个目录（20 个 `.cpp` + 14 个 `.h`）+ 实机演示 | 共 20 页 | {fmt_mmss(ppt_a + ppt_b)} | 01:30 | **{fmt_mmss(total_all)}** |",
        "",
        "### 逐页节奏表",
        "",
        "| 页码 | 主讲人 | 页面主题 | 对应代码 | 建议时长 | 累计时间 |",
        "|---:|---|---|---|---:|---:|",
    ]

    cumulative = 0
    for idx, (title, speaker, module, sec) in enumerate(SLIDE_META, start=1):
        cumulative += sec
        lines.append(f"| {idx:02d} | {speaker} | {title} | {module} | {fmt_mmss(sec)} | {fmt_mmss(cumulative)} |")

    lines.append("")
    lines.append("---")
    lines.append("")

    chars_a = 0
    chars_b = 0
    for index, slide in enumerate(presentation.slides):
        if index < len(SLIDE_META):
            title, speaker, module, sec = SLIDE_META[index]
        else:
            title, speaker, module, sec = f"第 {index + 1} 页", "未分配", "", 30
        note = slide.notes_slide.notes_text_frame.text.strip()
        if speaker == "成员 A":
            chars_a += len(note)
        elif speaker == "成员 B":
            chars_b += len(note)
        lines.extend([
            f"## 第 {index + 1} 页 · {title}（{speaker} · 建议 {fmt_mmss(sec)}）",
            "",
            note or "（本页暂无备注）",
            "",
        ])

    lines.append(CHECKLIST)
    OUTPUT.write_text("\n".join(lines), encoding="utf-8")
    print(
        f"Saved {OUTPUT} with {len(presentation.slides)} slide notes "
        f"(PPT A={fmt_mmss(ppt_a)}/{chars_a}字, B={fmt_mmss(ppt_b)}/{chars_b}字, Total={fmt_mmss(total_all)})"
    )


if __name__ == "__main__":
    main()
