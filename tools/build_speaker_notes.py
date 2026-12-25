# 将答辩幻灯片的演讲者备注导出为 Markdown 讲稿（双人 12 分钟版）。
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
    ("两种模式、十项基础需求与四项扩展机制", "成员 B", "项目概览与需求全覆盖", 30),
    ("技术路线：C++17 + Win32 + 泛型基础层", "成员 B", "技术栈、`TemplateUtils.h`", 25),
    ("系统分层架构", "成员 B", "四层单向依赖、仿真与表现解耦", 25),
    ("Maze 模块：连通迷宫、无直视出生与 A* 寻路", "成员 B", "`Maze.h/.cpp`（DFS/BFS/A*/视线）", 35),
    ("App 宿主：三入口分发、60Hz 主循环与双轨输入", "成员 A", "`main.cpp`、`App.h/.cpp`", 50),
    ("核心类与结构体关系", "成员 A", "`App` 组合根、`Game` 组合对象", 35),
    ("游戏主流程与 Game::Update 单帧调用链", "成员 A", "`Game::Start` / `Game::Update`", 45),
    ("Tank / Bullet 实体模型与“点按转向 / 长按移动”", "成员 A", "`Tank` / `Bullet` / `Particle`、操控手感", 50),
    ("Collision 模块：三类碰撞与 2.5 px 子步分离轴反弹", "成员 A", "`Collision.h/.cpp`、自伤规则", 50),
    ("正面防御与精准弹反：1/5 格窄带判定", "成员 A", "`InGuardZone`、`UpdateGuard`、`UpdateBullets`", 45),
    ("电脑坦克决策与防反流程", "成员 A", "`Game::UpdateAi`、`UpdateAiGuard`、`FindAiThreat`", 40),
    ("Renderer 渲染管线与 UiLayout 统一坐标", "成员 B", "`Renderer.h/.cpp`、`UiLayout.h/.cpp`", 30),
    ("Settings 配置系统：12 键位、6 项参数与即时落盘", "成员 B", "`GameTypes.h/.cpp`、`tankwar.cfg`", 25),
    ("渲染性能优化：从 15 FPS 提升到 58 FPS", "成员 B", "三级位图缓存、GDI 文字批处理、`SetDIBitsToDevice`", 35),
    ("三层质量保障：63 项自测 + 真窗脚本 + 性能日志", "成员 B", "`SelfTest.cpp`、`AutoPilot.cpp`、`gui_smoke_test.ps1`", 30),
    ("三个关键坑，以及测试如何帮我们定位", "成员 B", "出生点越界、双人互撞僵局、15 FPS 瓶颈", 25),
    ("AI 辅助提速、测试兜底与双人分工", "成员 B", "AI 协作流程与双人分工表", 20),
    ("项目总结与后续演进方向", "成员 B", "成果清单与后续扩展规划", 15),
    ("现场演示与 Q&A", "双人协作", "实机演示（A 0:45 + B 0:45）与答疑", 90),
]

CHECKLIST = """---

## 演示前检查清单

- [ ] 运行 `bin/TankWar.exe --selftest`，确认退出码为 0、报告为 `63/63`。
- [ ] 删除或备份 `bin/tankwar.cfg`，让现场演示从默认键位开始。
- [ ] 两位同学提前演练交接点：**P05 → P06（B 交 A）**、**P12 → P13（A 交 B）**、**P20 实机配合**。
- [ ] 打开 `docs/答辩PPT.pptx` 或 `docs/答辩PPT.pdf`，确认 20 页翻页与主讲人徽章显示正常。
- [ ] 成员 B 提前确认设置页可顺利重绑 `F / G`、调整反弹次数到 `29` 并开启 A* 路径显示。
- [ ] 成员 A 提前熟悉人机对战中的“点按转向 / 长按 0.2s 移动”、普通护盾与 0.2s 精准弹反触发时机。
- [ ] 若投影仪分辨率较低，优先使用窗口模式演示，不要拉伸窗口；PPT 为 16:9 标准比例。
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
        "# 答辩讲稿（双人 12 分钟版 · 与 PPT 备注同步）",
        "",
        "> 本讲稿由 `docs/答辩PPT.pptx` 的演讲者备注自动导出，页面编号与 PPT 页码严格一致。",
        "",
        "## 双人分工与时间分配总览",
        "",
        "| 角色 | 负责代码模块 | 负责页码 | PPT 讲解时长 | 现场演示配合 | 合计时间 |",
        "|---|---|---|---:|---:|---:|",
        f"| **成员 A** | `main`、`App`、`Game`、`Tank / Bullet`、`Collision`（含防反与 AI 调度） | 第 6–12 页（连续 7 页） | {fmt_mmss(ppt_a)} | 00:45 | **{fmt_mmss(total_a)}** |",
        f"| **成员 B** | 概览与需求、`TemplateUtils`、分层架构、`Maze / A*`、`Renderer / UiLayout`、`Settings`、性能优化、`SelfTest / AutoPilot`、排坑与总结 | 第 1–5 页 + 第 13–19 页（共 12 页） | {fmt_mmss(ppt_b)} | 00:45 | **{fmt_mmss(total_b)}** |",
        f"| **合计** | 全部 10 组 C++ 源码模块 + 实机演示 | 共 20 页 | {fmt_mmss(ppt_a + ppt_b)} | 01:30 | **{fmt_mmss(total_all)}** |",
        "",
        "### 逐页节奏表",
        "",
        "| 页码 | 主讲人 | 页面主题 | 对应模块 | 建议时长 | 累计时间 |",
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
