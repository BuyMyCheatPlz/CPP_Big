#include "Game.h"

#include <algorithm>
#include <cmath>
#include <utility>

#include "common/RandomIndex.h"

namespace tw {

namespace {

Direction DirectionToward(const Cell& from, const Cell& to)
{
    if (std::abs(to.col - from.col) >= std::abs(to.row - from.row))
        return to.col >= from.col ? Direction::Right : Direction::Left;
    return to.row >= from.row ? Direction::Down : Direction::Up;
}

std::pair<Cell, Cell> SelectSpawns(const Maze& maze, unsigned seed)
{
    // 先随机选取一个开放格，再用实际可走的距离筛选另一辆坦克的出生点。
    const std::vector<Cell> openCells = maze.AllOpenCells();
    std::mt19937 rng(seed);
    const Cell first = openCells[PickIndex(rng, openCells.size())];
    const Matrix2D<int> distances = maze.DistanceField(first);

    // 优先避免开局直接对射。没有合适位置时，退回到距首个出生点最远的格子。
    std::vector<Cell> candidates;
    int maximumDistance = 0;
    for (const Cell& cell : openCells)
    {
        const int distance = distances(cell.col, cell.row);
        maximumDistance = std::max(maximumDistance, distance);
        if (cell != first && distance >= kMinSpawnDistanceCells && !maze.HasLineOfSight(first, cell))
            candidates.push_back(cell);
    }
    if (candidates.empty())
    {
        for (const Cell& cell : openCells)
        {
            if (cell != first && distances(cell.col, cell.row) == maximumDistance)
                candidates.push_back(cell);
        }
    }
    if (candidates.empty())
        candidates = openCells;
    return {first, candidates[PickIndex(rng, candidates.size())]};
}

} // 匿名命名空间

// 重开时重置实体、方向按压时长、时间余量及随机序列。
// 种子为零时从系统计时器取值，传入非零种子可重现指定开局。
void Game::Start(GameMode mode, const Settings& settings, unsigned seed)
{
    mode_ = mode;
    settings_ = settings;
    settings_.Validate();

    if (seed == 0)
    {
        LARGE_INTEGER counter = {};
        ::QueryPerformanceCounter(&counter);
        seed = static_cast<unsigned>((counter.QuadPart ^ (counter.QuadPart >> 32)) ^
                                     static_cast<unsigned long long>(::GetTickCount()));
        if (seed == 0)
            seed = 0x5A17u;
    }
    seed_ = seed;

    maze_.Generate(seed_);
    aiRng_.seed(seed_ ^ 0xB07D3F15u);
    effects_.Reset(seed_);

    tanks_.assign(2, Tank{});
    bullets_.clear();
    aiPath_.clear();
    result_ = GameResult();
    pendingSeconds_ = 0.0;
    elapsedSeconds_ = 0.0f;
    aiFireDelaySeconds_ = kAiFirstShotSeconds;
    nextBulletId_ = 1;
    aiGuardHeld_ = false;
    aiGuardSuppressPerfect_ = false;
    for (int player = 0; player < 2; ++player)
    {
        for (int direction = 0; direction < kDirectionCount; ++direction)
        {
            directionHoldSeconds_[player][direction] = 0.0f;
            directionTurn_[player][direction] = false;
        }
    }

    const auto [first, second] = SelectSpawns(maze_, seed_);
    for (int i = 0; i < 2; ++i)
    {
        Tank& tank = tanks_[i];
        tank.id = i;
        tank.isBot = (mode_ == GameMode::Ai && i == 1);
        tank.cell = (i == 0) ? first : second;
        tank.targetCell = tank.cell;
        tank.pos = CellCenter(tank.cell);
        tank.moving = false;
        tank.dir = (i == 0) ? DirectionToward(first, second) : DirectionToward(second, first);
        tank.maxHp = settings_.maxHealth;
        tank.hp = tank.maxHp;
        tank.speedPxPerS = tank.isBot ? kBotSpeedPxPerS : kPlayerSpeedPxPerS;
    }
}

// 一次窗口刷新可能推进零个或多个固定逻辑步。补算时共用这次输入，一旦分出胜负就停止。
void Game::Update(const InputState& input, float dtSeconds)
{
    if (result_.finished || tanks_.empty() || !std::isfinite(dtSeconds) || dtSeconds <= 0.0f)
        return;

    // 保留不足一个逻辑步的余量。卡顿后限制单帧补算时间，避免一次执行过多步。
    pendingSeconds_ += std::min(dtSeconds, kMaxFrameSeconds);
    while (pendingSeconds_ >= kTickSeconds && !result_.finished)
    {
        pendingSeconds_ -= kTickSeconds;
        Step(input);
    }
}

// 先推进已有移动，再根据新输入确定朝向和防御。子弹结算必须晚于举盾，
// 否则本步刚按下的防御键会晚一步生效。全部子弹处理完毕后才判断胜负。
void Game::Step(const InputState& input)
{
    constexpr float dtSeconds = static_cast<float>(kTickSeconds);
    elapsedSeconds_ += dtSeconds;
    UpdateTimers(dtSeconds);
    AdvanceTanks(dtSeconds);

    // 先处理玩家一开火，让电脑能在同一步内发现刚发射的子弹。
    UpdateTankInput(0, input, dtSeconds);
    if (mode_ == GameMode::Ai)
        UpdateAi();
    else
        UpdateTankInput(1, input, dtSeconds);

    UpdateGuard(0, input.guard[0], true, dtSeconds);
    if (mode_ == GameMode::Ai)
        UpdateGuard(1, aiGuardHeld_, !aiGuardSuppressPerfect_, dtSeconds);
    else
        UpdateGuard(1, input.guard[1], true, dtSeconds);

    UpdateBullets(dtSeconds);
    effects_.Update(dtSeconds);
    FinishIfNeeded();
}

void Game::UpdateTimers(float dtSeconds)
{
    for (Tank& tank : tanks_)
    {
        tank.fireCooldownSeconds = std::max(0.0f, tank.fireCooldownSeconds - dtSeconds);
        tank.hitFlashSeconds = std::max(0.0f, tank.hitFlashSeconds - dtSeconds);
        tank.muzzleFlashSeconds = std::max(0.0f, tank.muzzleFlashSeconds - dtSeconds);
        tank.guardFlashSeconds = std::max(0.0f, tank.guardFlashSeconds - dtSeconds);
        tank.parryFlashSeconds = std::max(0.0f, tank.parryFlashSeconds - dtSeconds);
    }
    aiFireDelaySeconds_ = std::max(0.0f, aiFireDelaySeconds_ - dtSeconds);
}

// 同时检查双方的击毁状态，让同一步内的相互击毁记为平局。
void Game::FinishIfNeeded()
{
    if (result_.finished)
        return;

    const bool firstDown = tanks_[0].destroyed;
    const bool secondDown = tanks_[1].destroyed;
    if (!firstDown && !secondDown)
        return;

    result_.finished = true;
    result_.winner = (firstDown && secondDown) ? -1 : (firstDown ? 1 : 0);
    result_.seconds = elapsedSeconds_;
}

} // 命名空间 tw
