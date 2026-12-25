# TankWar 源码索引

从 [main.cpp](main.cpp) 开始，按下面的目录查找实现。项目共有 20 个 C++ 实现文件和 14 个头文件。
[架构图](../README.md#architecture) · [运行流程与子弹示例](../README.md#flow) · [各功能要求与实现](../README.md#features) · [构建](../README.md#run) · [测试](../README.md#tests)

## 建议阅读顺序

1. 读 `app/App.cpp` 中的 `Run` 和 `Tick`，确认何时读取输入、更新对局和绘制窗口。
2. 跟进 `game/Game.cpp` 的 `Start → Update → Step`，在 `game/Game.h` 对照坦克、子弹和对局状态。
3. 选一条功能路径追踪。寻路从 `GameAi.cpp` 进入 `world/Maze.cpp`，子弹从 `GameCombat.cpp` 进入 `world/Collision.cpp`，并通过回调返回 `ResolveContact`。
4. 在 `render/RendererBattle.cpp` 查看结果怎样被画出来。在 `testing/SelfTest.cpp` 搜索相应的测试名称，用固定种子核对结果。

## app · 应用与输入

| 接口与实现 | 主要职责 |
|---|---|
| [App.h](app/App.h) · [App.cpp](app/App.cpp) | Win32 窗口、输入和帧率日志 |
| [AppCapture.cpp](app/AppCapture.cpp) | 离线截图 |
| [AppSettings.cpp](app/AppSettings.cpp) | 设置交互和保存反馈 |

## game · 对局规则

| 接口与实现 | 主要职责 |
|---|---|
| [Game.h](game/Game.h) · [Game.cpp](game/Game.cpp) | 对局状态、出生点、固定步长调度和胜负判定 |
| [GameMovement.cpp](game/GameMovement.cpp) | 移动、转向与格子占用 |
| [GameCombat.cpp](game/GameCombat.cpp) | 开火、防御、子弹接触和伤害 |
| [GameAi.cpp](game/GameAi.cpp) | 寻路决策与威胁识别 |
| [ParticleSystem.h](game/ParticleSystem.h) · [ParticleSystem.cpp](game/ParticleSystem.cpp) | 特效及其独立随机数流 |

## world · 地图与碰撞

| 接口与实现 | 主要职责 |
|---|---|
| [Maze.h](world/Maze.h) · [Maze.cpp](world/Maze.cpp) | 随机 DFS、BFS 距离场、A*、视线、圆—墙格碰撞 |
| [Collision.h](world/Collision.h) · [Collision.cpp](world/Collision.cpp) | 圆—圆、自伤规则、子弹子步反弹、正面防御带判定 |

## common · 参数与公共定义

| 接口与实现 | 主要职责 |
|---|---|
| [GameProfile.h](common/GameProfile.h) | 参数、单位和编译期约束 |
| [GameTypes.h](common/GameTypes.h) · [GameTypes.cpp](common/GameTypes.cpp) | 公共类型、设置、键位校验和配置文件读写 |
| [TemplateUtils.h](common/TemplateUtils.h) | `Vec2T<T>` / `Matrix2D<T>` / `ClampValue<T>` |
| [RandomIndex.h](common/RandomIndex.h) | 地图和出生点的跨编译器随机索引 |

## render · 界面与绘制

| 接口与实现 | 主要职责 |
|---|---|
| [Renderer.h](render/Renderer.h) · [Renderer.cpp](render/Renderer.cpp) | 绘制调度与背景缓存 |
| [MenuScene.cpp](render/MenuScene.cpp) | 主菜单落日与坦克插画的分层绘制和缓存 |
| [RendererBattle.cpp](render/RendererBattle.cpp) | 棋盘、坦克、HUD 与护盾 |
| [RendererScreens.cpp](render/RendererScreens.cpp) | 菜单、设置及覆盖层 |
| [RenderDrawing.h](render/RenderDrawing.h) · [RenderDrawing.cpp](render/RenderDrawing.cpp) | GDI+ 图形和 GDI 文字批处理 |
| [UiLayout.h](render/UiLayout.h) · [UiLayout.cpp](render/UiLayout.cpp) | 菜单/设置/覆盖层点击区域 |

## testing · 模拟输入与自动测试

| 接口与实现 | 主要职责 |
|---|---|
| [AutoPilot.h](testing/AutoPilot.h) · [AutoPilot.cpp](testing/AutoPilot.cpp) | 测试与截图用的输入生成器 |
| [SelfTest.h](testing/SelfTest.h) · [SelfTest.cpp](testing/SelfTest.cpp) | 内置 75 项自动测试 |

## 新增源码时

同目录的头文件直接按文件名包含，跨目录引用以 `src` 为搜索根，例如 `#include "world/Maze.h"`。
MinGW 脚本会递归扫描本目录。Visual Studio 需要把新增文件登记到 [工程文件](../TankWar.vcxproj) 和 [筛选器](../TankWar.vcxproj.filters)。
窗口自动化脚本位于仓库的 [tests](../tests/) 目录，`testing` 中的 C++ 代码则随游戏编译进同一个可执行文件。
