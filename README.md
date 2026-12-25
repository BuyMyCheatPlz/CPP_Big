# TankWar · 单机版坦克大战

C++ 程序设计实践 · 课题 5 ｜ C++17 · Win32 · GDI / GDI+ ｜ Windows x64

双击 [bin/TankWar.exe](bin/TankWar.exe)，按 **M** 开始默认的人机对战，按 **Q** 直接进入双人对战。玩家一用 **W A S D** 控制方向，**Q** 开火，**E** 防御。按 **Esc** 暂停。

[项目架构](#architecture) · [运行流程](#flow) · [功能要求与实现](#features) · [操作与构建](#run) · [测试与复现](#tests) · [课程材料](#materials)

<a id="architecture"></a>

## 一、项目架构

**对局中按住 Q 后，谁决定要不要发射，谁判断命中，谁把结果画出来？**

`App` 读取按键，`Game` 根据冷却时间和场上弹量决定能否发射，`Collision` 与 `Maze` 提供几何判断，`Game` 结算伤害，`Renderer` 读取结果绘图。

### 1.1 源码如何分层

[程序入口](src/main.cpp) 位于 `src` 根目录，其他源码按职责分成六个目录。完整清单见 [源码索引](src/README.md)。

| 目录 | 负责什么 | 建议先读 |
|---|---|---|
| [app](src/app/) | 管理 Win32 窗口、消息、菜单状态、键鼠输入、设置与离线截图 | [App.h](src/app/App.h) · [`App::Run`](src/app/App.cpp#L111) |
| [game](src/game/) | 持有本局状态，调度移动、电脑决策、射击、防御、伤害和粒子 | [Game.h](src/game/Game.h) · [`Game::Step`](src/game/Game.cpp#L129) |
| [world](src/world/) | 生成地图，回答能否通行、最短路径是什么、几何上是否相交 | [Maze.h](src/world/Maze.h) · [Collision.h](src/world/Collision.h) |
| [render](src/render/) | 根据只读对局状态绘制菜单、棋盘、坦克、状态栏和结算层 | [`Renderer::Render`](src/render/Renderer.cpp#L108) · [`Renderer::DrawGame`](src/render/RendererBattle.cpp#L96) |
| [common](src/common/) | 统一参数、坐标、方向、输入、配置读写、向量与矩阵模板 | [GameProfile.h](src/common/GameProfile.h) · [GameTypes.h](src/common/GameTypes.h) |
| [testing](src/testing/) | 生成模拟玩家输入，用固定种子复现对局，核对结果并输出报告 | [`AutoPilot::Think`](src/testing/AutoPilot.cpp#L18) · [`RunSelfTests`](src/testing/SelfTest.cpp#L104) |

```mermaid
flowchart TD
    Entry["main.cpp · 启动分支"] --> App["app · 窗口与输入"]
    Entry --> Test["testing · 自测"]
    App -->|InputState 和经过时间| Game["game · 对局规则"]
    Test -->|固定种子和模拟输入| Game
    Game -->|查询地形、寻路与碰撞| World["world · 棋盘和几何"]
    App -->|界面状态和对局只读引用| Render["render · 画面合成"]
    Render -->|读取实体和统计| Game
    Game --> Common["common · 参数、类型与模板"]
    World --> Common
```

图中箭头表示主要调用或读取关系。`GameMovement.cpp`、`GameAi.cpp`、`GameCombat.cpp` 分别实现同一个 `Game` 类的不同成员函数，共用一份对局数据。`App` 与 `Renderer` 也按职责拆分实现文件。项目仍使用 Windows 虚拟键码和系统计时接口。

### 1.2 哪些数据决定一局游戏

| 数据 | 谁维护 | 关键含义 |
|---|---|---|
| `Screen`、`GameMode` | `App` | 前者区分菜单、设置、对战、暂停、结算，后者决定第二辆坦克由电脑还是玩家控制 |
| `Settings` | 设置页与 `Game::Start` | 界面维护用户配置，开局校验并复制一份给本局，玩家和电脑读取相同的规则 |
| `InputState` | `App::ReadInput` 或 `AutoPilot::Think` | 每名玩家各有上、下、左、右、开火、防御六个布尔状态 |
| `Tank` | `Game` | `cell` 是已到达的格子，`targetCell` 是正在前往的格子，`pos` 是连续变化的像素位置 |
| `Bullet` | `Game` | `id` 在本局中标识子弹，`owner` 记录发射者，`bounces` 累计反弹，`aiGuardMode` 缓存电脑首次决策 |
| `GameResult` | `Game` | 保存结束标记、胜者、用时、射击、命中和两种格挡次数 |
| `RenderState` | `App::RenderStateNow` | 把鼠标位置、帧率、改键提示和动画时间交给绘制层 |

**坐标约定**　棋盘左上角是局部原点，向右为 x 正方向，向下为 y 正方向。`Cell{col, row}` 用于寻路和占格，`Vec2f` 用于移动、判碰和绘图。`CellCenter` 将格坐标换成像素中心，例如第 0 列第 0 行的格心为 `(15.5, 15.5)`。绘制时再加棋盘在窗口中的偏移。

**时间约定**　对局内部用秒，配置文件中的发射间隔和精准窗口用毫秒。`SecondsFromMs` 统一换算。角色速度与弹速均以像素每秒表示。

<a id="flow"></a>

## 二、运行流程

### 2.1 从启动到开局

[`wWinMain`](src/main.cpp#L14) 解析命令行。普通启动初始化 GDI+，创建 `App` 并进入消息循环。`--selftest` 直接运行测试，不创建窗口。`--capture` 初始化绘图环境后调用 [`App::CaptureScreens`](src/app/AppCapture.cpp#L48)，用预设输入推进实际对局并保存图片。

```mermaid
flowchart LR
    M["主菜单"] -->|设置| S["设置"]
    S -->|保存并返回| M
    M -->|选择模式并开始| P["对战"]
    P -->|Esc、失焦或最小化| H["暂停"]
    H -->|继续| P
    H -->|返回菜单| M
    P -->|至少一方被击毁| R["结算"]
    R -->|再来一局| P
    R -->|返回菜单| M
```

菜单确认后，[`App::StartGame`](src/app/App.cpp#L289) 记录模式并调用 [`Game::Start`](src/game/Game.cpp#L55)。对局依次校验设置、选定随机种子、生成迷宫、清空上一局的实体与计时、选择出生点、设置双方生命值和初始朝向。随后应用使旧棋盘缓存失效，切入 `Playing`。常规开局传入零种子，由系统计时器生成新种子。测试传入非零种子，便于重放。

### 2.2 从一次窗口刷新到一个逻辑步

[`App::Run`](src/app/App.cpp#L111) 先分发 Windows 消息，再读取高精度计时器。[`App::Tick`](src/app/App.cpp#L278) 只在 `Playing` 状态采样按键并更新对局。暂停后仍然可以重绘菜单和遮罩，坦克、子弹和冷却时间保持不变。

[`Game::Update`](src/game/Game.cpp#L113) 忽略非正时间、NaN 和无穷值。每次最多向 `pendingSeconds_` 累积 **50 ms**，每满 **1/60 秒**执行一次 `Step`，余量留给下一帧。一次刷新要补算多个逻辑步时，它们共用本次采样的输入。超过 50 ms 的部分不会继续追赶。

| 顺序 | `Game::Step` 中的调用 | 为什么按这个顺序 |
|---|---|---|
| 1 | `UpdateTimers`、`AdvanceTanks` | 先扣除冷却并完成已有移动，新决策可使用刚到达的格子 |
| 2 | `UpdateTankInput(0, …)` | 先处理玩家一的转向、起步和开火 |
| 3 | `UpdateAi` 或 `UpdateTankInput(1, …)` | 电脑此时能看到玩家一刚发射的子弹，双人模式则读取玩家二输入 |
| 4 | `UpdateGuard` | 先确定双方是否举盾，让这一步刚按下的防御键及时生效 |
| 5 | `UpdateBullets` → `ResolveContact` | 每个子步先处理墙体，再处理护盾与车体接触 |
| 6 | `ParticleSystem::Update`、`FinishIfNeeded` | 所有子弹结算完再判断胜负，保留双方同一步被击毁的平局情况 |

### 2.3 跟踪一颗子弹

假设玩家一面向右方开火，玩家二静止、面向左方且一直按住防御，精准窗口已经结束。

1. [`App::ReadInput`](src/app/App.cpp#L252) 将 Q 键状态写入 `input.fire[0]`。[`Game::UpdateTankInput`](src/game/GameMovement.cpp#L36) 据此尝试开火。
2. [`Game::TryFire`](src/game/GameCombat.cpp#L39) 检查冷却和弹量。成功后在车体中心右侧 12 px 处创建子弹，速度为 `(360, 0)`，`owner = 0`。
3. 在一段无墙的直线上，弹心每个逻辑步前进 `360 / 60 = 6 px`。[`AdvanceBulletWithBounce`](src/world/Collision.cpp#L25) 将这 6 px 分为 **2.5、2.5、1 px**，每次移动后都调用接触判定。
4. 若弹心起初距玩家二中心 18 px，第一次子步后距离变成 15.5 px。它已进入防御带，但尚未接触车体。[`Game::ResolveContact`](src/game/GameCombat.cpp#L91) 记一次普通格挡，扣 5 点生命并销毁子弹，余下 3.5 px 不再推进。
5. [`Renderer::DrawGame`](src/render/RendererBattle.cpp#L96) 从更新后的状态读取生命值和护盾闪光。若这次扣血使生命归零，`App::Tick` 会切换到结算界面。

这个例子也解释了为什么要分两级推进。**固定逻辑步**让相同持续时间的操作可复现，**碰撞子步**让子弹在一次逻辑步内也能及时接触较薄的防御带。

<a id="features"></a>

## 三、各功能要求与实现

按项目的课程需求对照表，基础功能包括两种对战模式、键鼠操作、随机场景、连续射击、碰撞、寻路、游戏设置、图形绘制及帧率显示。点按转向、生命值、精准反射和电脑防御是本项目加入的扩展玩法。

### 3.1 人机对战、双人对战与键鼠输入

**要求**　两种模式共用地图和战斗规则，支持鼠标选项、键盘快捷键以及按住连续操作。

**实现**　[`App::HandleMessage`](src/app/App.cpp#L555) 分发窗口消息。[`App::OnKeyDown`](src/app/App.cpp#L312) 用 `WM_KEYDOWN` 的重复标志过滤长按产生的重复菜单操作。[`App::OnMouseDown`](src/app/App.cpp#L409) 将坐标除以 1.3，在 [UiLayout.cpp](src/render/UiLayout.cpp) 定义的逻辑矩形中判断点击位置。点击未选卡片切换模式，琥珀色边框和勾号标出当前选择。点击“开始对战”或再次点击已选卡片都能开局。

对战中，`GetAsyncKeyState` 的高位表示当前按键是否按住。玩家一始终读取第一套键位，第二辆坦克在人机模式下由 [`Game::UpdateAi`](src/game/GameAi.cpp#L11) 控制，双人模式下读取第二套键位。失焦或最小化时自动暂停。菜单里的 Q 是双人快捷键，对局里的 Q 才是玩家一的默认开火键。

[`Renderer::BuildMenuScene`](src/render/MenuScene.cpp#L219) 在启动时绘制并缓存远山、落日、坦克和前景。插画单独使用固定随机种子，不消耗对局随机数。[`Renderer::DrawMenu`](src/render/RendererScreens.cpp#L52) 在左侧绘制模式、按钮和操作提示，悬停时只改变控件外观。

![主菜单的两种对战方式](screenshots/01_menu.png)

### 3.2 随机迷宫、墙间距与出生点

**要求**　每局生成可通行的随机地图，横向和纵向的两墙之间至少留两格，尽量避免双方出生后立即对射。

**实现**　[`Maze::Generate`](src/world/Maze.cpp#L41) 从一块全是墙的 35 × 24 棋盘开始，先挖出 11 × 7 个房间。每个房间占 2 × 2 格，房间之间留一格厚的墙。门洞与房间等宽，所以开门后不会留下单格缝隙。

| 阶段 | 使用的算法 | 为什么这样做 |
|---|---|---|
| 打通房间 | 随机深度优先搜索（DFS） | 用栈记录回溯路径，每次向未访问的相邻房间开门。访问完 77 个房间后，任意两个房间之间都有通路 |
| 增加绕行路线 | 检查右侧和下侧相邻房间，各以 14% 的概率尝试开门 | 在已有连通树上补充环路，同一相邻关系只检查一次 |
| 检查通道 | [`Maze::HasWallGapAtLeast`](src/world/Maze.cpp#L156) | 逐行逐列统计两堵墙之间连续的开放格，自测还会放入已知的一格窄缝验证检查器 |
| 选择出生点 | [`SelectSpawns`](src/game/Game.cpp#L20) 和 [`Maze::DistanceField`](src/world/Maze.cpp#L264) | 随机选第一格，再用广度优先搜索（BFS）求实际最短步数。优先从距离至少 12 步且无直线视野的格子中抽取第二格，候选为空时选最远格 |

地图使用 [RandomIndex.h](src/common/RandomIndex.h) 将随机数映射到候选索引，减少不同标准库在相同种子下生成不同地图的情况。

### 3.3 坦克移动、占格与点按转向

**要求**　坦克沿四个方向逐格移动，可以原地转向，不能穿墙、对穿或抢占同一个目标格。

**实现**　[`Game::UpdateTankInput`](src/game/GameMovement.cpp#L36) 记录按下方向键那一刻是否需要转向。例如坦克朝上时轻点右键，只转向右侧。继续按住满 0.20 秒才起步。若先松开再按右键，此时已朝右，可以立即起步。

[`Game::TryStartStep`](src/game/GameMovement.cpp#L104) 先改变朝向，再检查目标格。因此即使前面是墙也可以转向瞄准。[`Game::CellBlockedByOther`](src/game/GameMovement.cpp#L94) 同时保护对方的出发格和已预订的目标格。通过检查后，[`Game::AdvanceTanks`](src/game/GameMovement.cpp#L10) 按速度向目标格心推进，剩余距离不足一个逻辑步的位移时直接到达格心。玩家速度为 160 px/s，电脑为 118 px/s。

### 3.4 自动寻路、视线与电脑射击

**要求**　电脑能绕开墙体接近玩家，获得射击机会后自动瞄准并开火。玩家可以显示寻路结果。

**实现**　[`Maze::HasLineOfSight`](src/world/Maze.cpp#L368) 要求双方在同一行或同一列，且中间没有墙。电脑到达格心后如果看得到玩家，就朝向玩家并尝试开火。移动途中保持原方向，只有已经对准时才会射击。首发延迟为 0.75 秒，成功开火后的反应间隔为 0.38 秒，同时还要满足通用开火冷却。

没有直线视野时，[`Maze::FindPath`](src/world/Maze.cpp#L292) 使用 A* 搜索。优先队列先取 `f = g + h` 最小的格子，分数相同时优先取 `h` 较小的格子。

- `g` 是从起点走到当前格已知的最少步数。
- `h = |列差| + |行差|` 是曼哈顿距离。每步只能沿一条轴走一格，忽略墙体后算出的距离不会高估真实代价。
- 找到更短路线时更新前驱。到达目标后沿前驱回溯并反转，得到包含起点和终点的路径。`path[0]` 是当前位置，`path[1]` 才是下一格。

缓存路径为空或起终点已改变时才重算。[`Renderer::DrawAiPath`](src/render/RendererBattle.cpp#L155) 只负责画出缓存路径，关闭显示不影响电脑决策。

![人机对战中的路径、生命条与帧率](screenshots/03_gameplay_ai.png)

### 3.5 连发、反弹与三类碰撞

**要求**　按住开火键可连续发射。子弹撞墙反弹，反弹后能够击中原发射者，场上弹量和反弹次数有限。

**实现**　[`Game::TryFire`](src/game/GameCombat.cpp#L39) 仅在坦克存活、冷却结束且场上少于 64 发子弹时创建新弹。发射成功后才增加射击统计并重置冷却。[`Game::UpdateBullets`](src/game/GameCombat.cpp#L62) 先淘汰飞行时间超过 14 秒的子弹，再推进其余子弹。遍历期间只标记失效，最后统一移除，避免碰撞回调中的引用失效。

| 碰撞对象 | 如何判断 | 如何处理 |
|---|---|---|
| 坦克与墙、另一辆坦克 | 目标格必须开放，且未被对方占用或预订 | 拒绝移动，保留新的朝向 |
| 子弹与墙 | [`Maze::CircleHitsWall`](src/world/Maze.cpp#L401) 在弹心周围筛选墙格，比较弹心到墙矩形最近点的距离与子弹半径 | 分别试探 x、y 方向，受阻分量反向，每个反向分量累计一次反弹 |
| 子弹与坦克 | 先判断迎面防御，再用 [`CirclesIntersect`](src/world/Collision.h#L12) 判断两圆心距离的平方是否小于或等于两半径之和的平方 | 命中时结算伤害。[`BulletCanHurtTank`](src/world/Collision.h#L19) 只在子弹首次反弹前保护原发射者 |

`maxBounces` 表示允许的反弹次数。计数**超过**上限才移除，因此设为 0 时首次撞墙就会销毁子弹。精准防御反射也占用一次额度。子弹之间互相穿过。

### 3.6 生命值与正面防御（扩展）

**要求**　普通格挡减半伤害，精准格挡免伤并反射。只有从车头方向靠近的子弹才有机会被拦下。

**实现**　[`Game::UpdateGuard`](src/game/GameCombat.cpp#L18) 只在防御键由松开变为按下时开启精准窗口。松开即清零，持续按住不会刷新。[`InGuardZone`](src/world/Collision.cpp#L11) 把弹心相对车体中心的位置投影到朝向轴和侧向轴。用当前参数计算，前向距离必须在 **10～16.2 px** 之间，侧向距离不超过 **14.5 px**。接触判定还检查速度是否指向坦克，防止刚反射出去的子弹再次触发同一面盾。

| 接触状态 | 默认扣血 | 子弹去向 |
|---|---:|---|
| 无防御或未进入防御带，命中车体 | 10 | 移除 |
| 正面普通防御 | 5 | 移除，记录普通格挡 |
| 正面精准防御 | 0 | 反转速度，保留原发射者，未超反弹上限时继续推进 |

| 普通防御 | 精准防御 |
|---|---|
| ![普通防御的正面盾弧](screenshots/03b_guard_normal.png) | ![精准反射的扩散光效](screenshots/03c_guard_perfect.png) |

**电脑怎样举盾**　[`Game::FindAiThreat`](src/game/GameAi.cpp#L108) 对所有存活子弹沿当前速度直线外推，检查 2 秒内能否到达正面防御带。它会继续追踪仍有效的目标，否则选择预计最早到达的一颗。预测不预演未来撞墙，真正的反弹仍由碰撞系统处理。

[`Game::UpdateAiGuard`](src/game/GameAi.cpp#L57) 首次锁定一颗子弹时只抽取一次 0～99 的整数，结果保存在 `Bullet::aiGuardMode`。默认 0～19 为精准、20～89 为普通、90～99 为忽略。两项配置之和超过 100% 时，精准优先。普通防御在预计到达前 0.8 秒内举盾并关闭精准窗口，精准防御在剩余时间不超过窗口长度的 85% 时举盾。电脑也会防御自己反弹回来的子弹。

### 3.7 游戏设置与配置保存

**要求**　允许双方重新绑定按键、调整对战参数、切换寻路显示，重启后仍使用保存的设置。

**实现**　[GameProfile.h](src/common/GameProfile.h) 定义数值范围，[GameTypes.h](src/common/GameTypes.h) 中的 `kNumericSettings` 把配置文件键名、成员字段、范围和界面标签关联起来。[`App::OnSettingsClick`](src/app/AppSettings.cpp#L48) 与 [`Renderer::DrawSettings`](src/render/RendererScreens.cpp#L110) 使用相同顺序和按钮矩形，保证点中的参数就是屏幕显示的参数。左侧每行对照两名玩家的同一动作，右侧按表中单位显示参数。改键冲突时底栏提示原因，可直接按另一个键。

![键位对照与对战规则](screenshots/02_settings.png)

| 选项 | 配置文件键名 | 默认值 | 范围 | 按钮步长 |
|---|---|---:|---|---:|
| 最大生命值 | `MaxHealth` | 100 | 20～300 | 10 |
| 连续发射间隔 | `FireIntervalMs` | 250 ms | 100～1500 ms | 50 ms |
| 反弹次数 | `MaxBounces` | 28 | 0～50 | 1 |
| 精准窗口 | `ParryWindowMs` | 200 ms | 50～500 ms | 50 ms |
| 电脑普通防御 | `AIGuardPercent` | 70% | 0～100% | 5 个百分点 |
| 电脑精准防御 | `AIParryPercent` | 20% | 0～100% | 5 个百分点 |

- [`Settings::CanBind`](src/common/GameTypes.cpp#L44) 拒绝 Esc、无效键码和同一玩家内的重复键。界面改键失败时保留原键位并继续等待。两名玩家之间允许共用键位。
- [`Settings::Load`](src/common/GameTypes.cpp#L121) 在候选配置上完成解析和校验。数字格式错误的行会被忽略，合法整数超出范围时限制到边界。按钮步长不限制文件中已有的中间值，例如 420 ms。某位玩家的绑定校验失败时，只重置这位玩家的整套键位。
- [`Settings::Save`](src/common/GameTypes.cpp#L148) 先写同目录临时文件，关闭成功后替换 `bin/tankwar.cfg`。路径显示由 `ShowAiPath` 控制，默认关闭。

### 3.8 坦克绘制、画面合成与帧率显示

**要求**　画出可辨认的坦克、迷宫、子弹与战斗反馈，同时显示双方血量、对局时间及实际帧率。

**实现**　[`Renderer::DrawTankShape`](src/render/RendererBattle.cpp#L224) 先将坐标原点移至坦克中心，再按朝向旋转，使用 GDI+ 绘制履带、车体、炮塔、炮管和标记。玩家一、玩家二、电脑分别使用青绿、琥珀和红色。[`Renderer::DrawGuardShield`](src/render/RendererBattle.cpp#L340) 用防御带外缘确定盾弧半径，闪光与扩散动画不改变碰撞范围。

[`Renderer::EnsureMazeCache`](src/render/RendererBattle.cpp#L15) 缓存不随帧变化的墙体和地面。每帧叠加路径、子弹、坦克和粒子，再绘制状态栏。[`FlushTextQueue`](src/render/RenderDrawing.cpp#L193) 集中提交同一图层的 GDI 文字，暂停或结算遮罩绘制前先提交下层文字。[`App::RenderToWindow`](src/app/App.cpp#L222) 把离屏位图一次性送到窗口。

**对战界面**　顶部的两条生命条从左右两端向中央延伸，每格表示最大生命的 10%，格内按实际生命比例填充。双方的坦克标识在遮挡对手或子弹时暂时隐藏。[`Renderer::DrawFooter`](src/render/RendererBattle.cpp#L471) 显示当前绑定的按键，长键名会自动缩小。暂停时中央面板保留双方生命和时间，结算时切换为双方统计。

![双人对战和实际键位](screenshots/04_gameplay_pvp.png)

**帧率与逻辑频率**　`QueryPerformanceCounter` 测量实际经过时间。累计至少 0.4 秒后，程序用刷新次数除以累计秒数，把结果传给 [`Renderer::DrawHud`](src/render/RendererBattle.cpp#L442)。逻辑固定为 60 Hz，屏幕显示的 FPS 可以低于 60。离线截图中显示的是设置的目标帧率。

### 3.9 伤害统计与胜负结算

**要求**　一方生命值归零后结束对局，支持平局、重新开始和返回菜单。

**实现**　[`Game::DamageTank`](src/game/GameCombat.cpp#L153) 将扣血后的生命值下限设为零，首次击毁时停止移动并触发爆炸。命中统计记在原发射者名下，包括反弹后的自伤。精准反射没有扣血，单独记录在 `perfectGuards`。

[`Game::FinishIfNeeded`](src/game/Game.cpp#L168) 在逻辑步末尾统一检查双方。只有一方被击毁时另一方获胜，两方都被击毁时记平局。[`Renderer::DrawOverlay`](src/render/RendererScreens.cpp#L190) 显示胜负、用时以及双方的命中数和开火数。重新开始会沿用模式并生成新的一局。

### 3.10 面向对象、泛型编程与参数约束

**要求**　用类封装各自负责的数据和操作，复用不同算法中的公共结构，能在修改参数时尽早发现矛盾。

**实现**　`App` 组合 `Game` 和 `Renderer`，`Game` 持有 `Maze`、坦克、子弹和 [ParticleSystem](src/game/ParticleSystem.h)。粒子系统独立维护随机数序列，调整爆炸粒子数量不会改变电脑的防御决策。

[TemplateUtils.h](src/common/TemplateUtils.h) 中的 `Vec2T<T>` 复用向量运算，`Matrix2D<T>` 以相同的列行索引存放墙格和 BFS 距离表，`ClampValue<T>` 用于限制数值。编译器通过 `static_assert` 检查默认值、步长、几何尺寸与整数减伤等关系。

以迎面防御为例，坦克每个逻辑步先移动一次，子弹随后分段推进。第一次接触检测前，双方最大接近距离为 `160 / 60 + 2.5 ≈ 5.17 px`，小于 `31 × 0.2 = 6.2 px` 的防御带深度。若修改速度或格宽使这个条件不再成立，[参数约束](src/common/GameProfile.h) 会阻止构建。动态轨迹仍由对局测试验证。

<a id="run"></a>

## 四、操作与构建

### 4.1 默认操作

| 场景 | 操作 |
|---|---|
| 主菜单 | `↑` / `↓` 或 `1` / `2` 选择模式，点击“开始对战”或按 `M`、`Enter` 开始，`Q` 直接双人对战 |
| 玩家一 | `W A S D` 控制方向，`Q` 开火，`E` 防御 |
| 玩家二 | 方向键控制方向，`Enter` 开火，空格防御 |
| 对局与暂停 | `Esc` 暂停或继续，暂停时 `R` 重开、`M` 返回菜单 |
| 结算 | `R` 或 `Enter` 重开，`M` 或 `Esc` 返回菜单 |
| 设置 | 点击按键框后按新键，`Esc` 取消捕获。未捕获时按 `Esc` 保存并返回 |

可以重绑的是每名玩家的六个对局动作。菜单、暂停和结算使用固定快捷键。游戏固定为 1300 × 884 客户区，仅支持本机人机或双人同屏对战。

### 4.2 编译运行

已编译的程序和资源位于 `bin`。复制到其他 Windows x64 电脑时请一起复制 `bin/assets`。主菜单插画由程序绘制。设置页的背景图片缺失时，程序会使用内置网格背景。

**Visual Studio**　安装 C++ 桌面开发组件与 Windows SDK，打开 [TankWar.sln](TankWar.sln)，选择 `Release | x64`。工程默认使用 VS 2022 的 v143 工具集，本机验证使用 v145 覆盖构建。解决方案资源管理器的筛选器与源码子目录同名。

**MinGW-w64**　确认 `g++` 和 `windres` 已加入 PATH，在仓库根目录执行以下命令。

```powershell
.\build\build_mingw.bat
.\bin\TankWar.exe
```

两种方式均使用 C++17，默认输出 `bin/TankWar.exe`。MinGW 脚本递归收集 `src` 下的所有 `.cpp`。新增文件时还需同步 [VS 工程](TankWar.vcxproj) 和 [工程筛选器](TankWar.vcxproj.filters)，不同目录下的实现文件请使用不同文件名，以免目标文件重名。

<a id="tests"></a>

## 五、测试与复现

### 5.1 自动检查

在仓库根目录执行以下命令。`Start-Process -Wait` 会等待图形子系统程序退出，避免读到上一次自测的报告。

```powershell
$test = Start-Process .\bin\TankWar.exe -ArgumentList '--selftest' -Wait -PassThru
$test.ExitCode
Get-Content .\bin\selftest_report.txt
```

本次 MinGW-w64 GCC 16.1.0 和 MSVC v145 Release x64 均返回 0，**75 项检查全部通过**。参见 [完整报告](docs/selftest_report.txt) 和 [测试记录](docs/测试记录.md)。

| 要验证的行为 | [SelfTest.cpp](src/testing/SelfTest.cpp) 如何验证 |
|---|---|
| 迷宫可达且没有单格窄缝 | 检查 40 张随机地图，再用人为构造的窄缝作为反例 |
| A* 确实找到最短路 | 检查 180 组起终点，核对端点、相邻格、通行性，以及路径边数是否等于 BFS 距离 |
| 对局能够正常结束 | 模拟 5 局人机和 3 局双人对战，检查胜负、生命值、弹量和反弹上限 |
| 防御不因一次慢帧失效 | 种子 4，生命值 20，反弹上限 8，电脑防御概率均为 0。玩家持续举盾 239 步后复制现场，分别推进一次 50 ms 和三次 1/60 秒，两边都格挡一次且剩余 15 点生命 |
| 同一颗子弹不会重新抽取防御决策 | 记录首次锁定时的子弹编号与决策，要求出现重新锁定，并核对前后结果 |

### 5.2 离线截图、窗口测试和性能日志

```powershell
Start-Process .\bin\TankWar.exe -WorkingDirectory $PWD -ArgumentList '--capture', 'build\capture' -Wait
.\tests\gui_smoke_test.ps1 -WindowOnly
```

离线模式生成 8 张场景图。`-WindowOnly` 验证窗口消息、暂停与恢复、设置点击和改键保存。省略该开关可增加前台键盘测试，需要游戏窗口持续拥有焦点。脚本在 `build/tmp` 中创建独立运行副本，避免覆盖正式配置。两种窗口测试都需要可交互桌面。

设置环境变量 `TANKWAR_PERF_LOG` 为可写文件路径后启动程序，可每隔约 0.4 秒记录界面编号和 FPS。[历史性能日志](docs/perf_gui.log) 仅代表当时的运行环境。

<a id="materials"></a>

## 六、课程材料

源码分层和测试数据以本页及 [源码索引](src/README.md) 为准。设计报告、幻灯片与讲稿保留先前交付版本，其中的旧目录和 63 项测试记录对应重构前的代码。

| 交付物 | 位置 |
|---|---|
| 可执行程序（含 `assets`） | [`bin/TankWar.exe`](bin/TankWar.exe) |
| Visual Studio 2022 解决方案 | [`TankWar.sln`](TankWar.sln) / [`TankWar.vcxproj`](TankWar.vcxproj) |
| MinGW 构建脚本 | [`build/build_mingw.bat`](build/build_mingw.bat) |
| C++ 源代码（全部集中在 [`src/`](src/)） | [`src/`](src/)（20 个 `.cpp` + 14 个头文件） |
| 源代码清单 | [`src/README.md`](src/README.md) |
| 代码说明 | [`docs/代码说明.md`](docs/代码说明.md) |
| 设计报告（DOCX / PDF，约 10500 汉字，28 页） | [`docs/设计报告.docx`](docs/设计报告.docx) / [`docs/设计报告.pdf`](docs/设计报告.pdf) |
| 答辩 PPT（20 页，含讲稿备注）及 PDF | [`docs/答辩PPT.pptx`](docs/答辩PPT.pptx) / [`docs/答辩PPT.pdf`](docs/答辩PPT.pdf) |
| 界面设计规范板（初稿）与当前说明 | [`docs/images/ui_design_board.png`](docs/images/ui_design_board.png)、[`docs/UI设计说明.md`](docs/UI设计说明.md) |
| 测试记录与自动测试报告 | [`docs/测试记录.md`](docs/测试记录.md)、[`docs/selftest_report.txt`](docs/selftest_report.txt) |
| 真实窗口自动化测试脚本 | [`tests/gui_smoke_test.ps1`](tests/gui_smoke_test.ps1) |
| 运行截图 | [`screenshots/`](screenshots/)（1300×884） |
| 答辩讲稿 | [`docs/答辩讲稿.md`](docs/答辩讲稿.md) |

> 报告封面、答辩 PPT 标题页和分工表中的**姓名、学号、班级、答辩人**留空，
> 提交前请按实际情况填写。报告中“分工说明”按 1～3 人组队要求预留了表格，
> 可按实际组队情况增删。

本项目使用 AI 编程助手辅助代码、测试、图和文档的初稿。具体说明见设计报告第 8 章及 [答辩讲稿](docs/答辩讲稿.md)。
