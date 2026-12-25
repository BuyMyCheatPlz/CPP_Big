#include "SelfTest.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>
#include <map>
#include <string>
#include <vector>

#include "AutoPilot.h"
#include "world/Collision.h"
#include "game/Game.h"
#include "common/GameTypes.h"
#include "world/Maze.h"
#include "common/TemplateUtils.h"
#include "render/UiLayout.h"

using namespace tw;

namespace {

class TestRunner
{
public:
    void Section(const std::string& title)
    {
        lines_.push_back("");
        lines_.push_back("[" + title + "]");
    }

    void Check(bool condition, const std::string& name)
    {
        if (condition)
        {
            ++passed_;
            lines_.push_back("  [PASS] " + name);
        }
        else
        {
            ++failed_;
            lines_.push_back("  [FAIL] " + name);
        }
    }

    void Info(const std::string& text)
    {
        lines_.push_back("  " + text);
    }

    int Passed() const { return passed_; }
    int Failed() const { return failed_; }
    const std::vector<std::string>& Lines() const { return lines_; }

private:
    int passed_ = 0;
    int failed_ = 0;
    std::vector<std::string> lines_;
};

Maze OpenTestMaze()
{
    std::vector<std::string> rows(kRows, std::string(kCols, '.'));
    for (int y = 0; y < kRows; ++y)
    {
        rows[y][0] = '#';
        rows[y][kCols - 1] = '#';
    }
    for (int x = 0; x < kCols; ++x)
    {
        rows[0][x] = '#';
        rows[kRows - 1][x] = '#';
    }
    return Maze::FromAscii(rows);
}

InputState MergeInputs(const InputState& first, const InputState& second)
{
    InputState merged;
    for (int i = 0; i < 2; ++i)
    {
        const InputState& source = i == 0 ? first : second;
        merged.up[i] = source.up[i];
        merged.down[i] = source.down[i];
        merged.left[i] = source.left[i];
        merged.right[i] = source.right[i];
        merged.fire[i] = source.fire[i];
        merged.guard[i] = source.guard[i];
    }
    return merged;
}

std::string Format(const char* format, double value)
{
    char buffer[128] = {};
    std::snprintf(buffer, sizeof(buffer), format, value);
    return buffer;
}

} // 匿名命名空间

// 用固定种子重放可复现的场景。寻路以广度优先搜索为参照，战斗用生命值和事件计数核对结果。
bool RunSelfTests(const std::wstring& reportPath)
{
    TestRunner runner;

    runner.Section("Templates and basic math");
    runner.Check(ClampValue(9, 1, 5) == 5, "ClampValue caps the upper bound");
    runner.Check(ClampValue(-2, 0, 4) == 0, "ClampValue raises the lower bound");
    {
        Matrix2D<int> matrix(4, 3, -1);
        matrix(2, 1) = 42;
        runner.Check(matrix.Width() == 4 && matrix.Height() == 3, "Matrix2D stores its dimensions");
        runner.Check(matrix(2, 1) == 42 && matrix(0, 0) == -1, "Matrix2D element access and fill value");
    }
    runner.Check(std::fabs(Vec2f(3.0f, 4.0f).Length() - 5.0) < 1e-5, "Vec2f length is computed correctly");
    runner.Check(KeyDisplayName('Q') == L"Q" && KeyDisplayName(VK_UP) == L"↑",
                 "Key captions are localised");

    runner.Section("Settings");
    {
        Settings s = Settings::Defaults();
        s.fireIntervalMs = 20;
        s.maxHealth = 999;
        s.maxBounces = 99;
        s.parryWindowMs = 999;
        s.aiGuardPercent = 999;
        s.aiParryPercent = -5;
        s.up[0] = 0;
        s.Validate();
        runner.Check(s.fireIntervalMs == 100, "Fire interval is clamped to at least 100 ms");
        runner.Check(s.maxHealth == kHealth.maximum && s.maxBounces == kBounces.maximum &&
                         s.parryWindowMs == kParryMs.maximum &&
                         s.aiGuardPercent == 100 && s.aiParryPercent == 0,
                     "Health, bounce, parry and AI probability limits are clamped");
        runner.Check(s.up[0] == 'W', "Invalid key binding falls back to the default");

        const std::wstring path = ExeDirectory() + L"\\selftest_settings.cfg";
        Settings saved = Settings::Defaults();
        saved.up[0] = 'I';
        saved.down[0] = 'K';
        saved.left[0] = 'J';
        saved.right[0] = 'L';
        saved.fire[0] = 'U';
        saved.fire[1] = VK_SPACE;
        saved.guard[1] = VK_RETURN;
        saved.fireIntervalMs = 420;
        saved.maxHealth = 240;
        saved.maxBounces = 7;
        saved.parryWindowMs = 350;
        saved.aiGuardPercent = 75;
        saved.aiParryPercent = 45;
        saved.guard[0] = 'R';
        saved.showAiPath = true;
        const bool wrote = saved.Save(path);
        Settings loaded;
        const bool read = loaded.Load(path);
        const bool equal = loaded.up[0] == 'I' && loaded.down[0] == 'K' && loaded.left[0] == 'J' &&
                           loaded.right[0] == 'L' && loaded.fire[0] == 'U' &&
                           loaded.fire[1] == VK_SPACE && loaded.guard[1] == VK_RETURN && loaded.fireIntervalMs == 420 &&
                           loaded.maxHealth == 240 && loaded.maxBounces == 7 &&
                           loaded.parryWindowMs == 350 && loaded.aiGuardPercent == 75 &&
                           loaded.aiParryPercent == 45 && loaded.guard[0] == 'R' && loaded.showAiPath;
        runner.Check(wrote && read && equal, "Settings survive a write/read round trip");
        FILE* malformed = ::_wfopen(path.c_str(), L"wt");
        if (malformed)
        {
            std::fputs("P1Up=27\nP1Fire=87\nP2Fire=70\nMaxHealth=150bad\nFireIntervalMs=420\n"
                       "MaxBounces=99999999999999\nParryWindowMs=-50\nShowAiPath=7\n", malformed);
            std::fclose(malformed);
        }
        Settings recovered;
        runner.Check(malformed && recovered.Load(path) && recovered.up[0] == 'W' && recovered.fire[0] == 'Q' &&
                         recovered.fire[1] == 'F' && recovered.fireIntervalMs == 420 &&
                         recovered.maxHealth == kHealth.initial && recovered.maxBounces == kBounces.initial &&
                         recovered.parryWindowMs == kParryMs.initial && !recovered.showAiPath,
                     "Malformed numbers and key conflicts do not invalidate unrelated settings");
        ::DeleteFileW(path.c_str());
        runner.Check(!recovered.Load(path) && recovered.fireIntervalMs == 420,
                     "A failed load preserves the last valid settings");

        const auto layout = GetSettingsLayout();
        bool validControls = true;
        for (int i = 0; i < kSettingCount; ++i)
        {
            const auto& control = layout.parameters[i];
            const auto& option = kNumericSettings[i];
            validControls = validControls && Settings{}.*option.value == option.range.initial &&
                            control.Adjustment(control.minus.x + 1, control.minus.y + 1) == -1 &&
                            control.Adjustment(control.plus.x + 1, control.plus.y + 1) == 1 &&
                            option.range.Clamp(option.range.maximum + option.range.step) == option.range.maximum &&
                            option.range.Clamp(option.range.minimum - option.range.step) == option.range.minimum;
        }
        runner.Check(validControls, "All settings controls use matching defaults, click regions and limits");
    }

    runner.Section("Random maze generation");
    int connectedMazes = 0;
    int totalOpen = 0;
    for (unsigned seed = 1; seed <= 40; ++seed)
    {
        Maze maze;
        maze.Generate(seed);
        bool borderSolid = true;
        for (int x = 0; x < kCols; ++x)
            borderSolid = borderSolid && maze.IsWall(x, 0) && maze.IsWall(x, kRows - 1);
        for (int y = 0; y < kRows; ++y)
            borderSolid = borderSolid && maze.IsWall(0, y) && maze.IsWall(kCols - 1, y);

        const std::vector<Cell> cells = maze.AllOpenCells();
        totalOpen += static_cast<int>(cells.size());
        const Cell reference = cells.empty() ? Cell{ 0, 0 } : cells.front();
        const Matrix2D<int> distances = maze.DistanceField(reference);
        bool allReachable = true;
        for (const Cell& cell : cells)
            allReachable = allReachable && distances(cell.col, cell.row) >= 0;

        if (borderSolid && allReachable && maze.HasWallGapAtLeast(kMinWallGap) && cells.size() > 80)
            ++connectedMazes;
    }
    // 主动构造一格宽的窄缝作为反例，防止墙距检查器始终返回通过。
    Maze narrow = OpenTestMaze();
    narrow.SetWall(5, 5, true);
    narrow.SetWall(7, 5, true);
    const bool narrowRejected = !narrow.HasWallGapAtLeast(kMinWallGap);
    runner.Check(connectedMazes == 40 && narrowRejected,
                 "40 generated mazes are connected with minimum wall gap of 2");
    runner.Check(totalOpen / 40 > 100, "Maze density leaves enough open cells for movement");
    runner.Info("Average open cells per maze: " + std::to_string(totalOpen / 40));

    runner.Section("A* shortest path");
    int checkedPaths = 0;
    int optimalPaths = 0;
    for (unsigned seed = 1; seed <= 15; ++seed)
    {
        Maze maze;
        maze.Generate(seed);
        const std::vector<Cell> cells = maze.AllOpenCells();
        for (int sample = 0; sample < 12; ++sample)
        {
            const Cell start = cells[(seed * 17 + sample * 31) % cells.size()];
            const Cell goal = cells[(seed * 43 + sample * 19 + 3) % cells.size()];
            if (start == goal)
                continue;
            const std::vector<Cell> path = maze.FindPath(start, goal);
            const Matrix2D<int> distance = maze.DistanceField(start);
            const int expectedEdges = distance(goal.col, goal.row);
            bool valid = !path.empty() && path.front() == start && path.back() == goal;
            valid = valid && expectedEdges >= 0 && static_cast<int>(path.size()) == expectedEdges + 1;
            for (std::size_t i = 1; valid && i < path.size(); ++i)
            {
                const Cell d{ path[i].col - path[i - 1].col, path[i].row - path[i - 1].row };
                const bool adjacent = std::abs(d.col) + std::abs(d.row) == 1;
                valid = valid && adjacent && maze.IsOpen(path[i].col, path[i].row);
            }
            ++checkedPaths;
            if (valid)
                ++optimalPaths;
        }
    }
    runner.Check(checkedPaths > 100 && optimalPaths == checkedPaths,
                 "A* path is valid and matches BFS length for every sampled pair");
    runner.Info("Paths checked: " + std::to_string(checkedPaths));

    runner.Section("Collision helpers and bullet reflection");
    {
        runner.Check(CirclesIntersect(Vec2f(0.0f, 0.0f), 5.0f, Vec2f(8.0f, 0.0f), 4.0f),
                     "Two circles at distance 8 with radii 5 and 4 intersect");
        runner.Check(!CirclesIntersect(Vec2f(0.0f, 0.0f), 5.0f, Vec2f(9.1f, 0.0f), 4.0f),
                     "Two circles at distance 9.1 with radii 5 and 4 do not intersect");
        runner.Check(!BulletCanHurtTank(0, false, 0), "A fresh bullet cannot hurt its owner");
        runner.Check(BulletCanHurtTank(0, true, 0), "A bounced bullet can hurt its owner");
        runner.Check(BulletCanHurtTank(0, false, 1), "A fresh bullet can hurt the other tank");

        const Maze maze = OpenTestMaze();
        Vec2f position = CellCenter(Cell{ kCols - 2, kRows / 2 });
        Vec2f velocity(kBulletSpeedPxPerS, 0.0f);
        bool bounced = false;
        int bounceCount = 0;
        const bool rightBounce = AdvanceBulletWithBounce(maze, position, velocity, 0.25f,
                                                          kBulletRadiusPx, bounced, bounceCount,
                                                          kBounces.initial);
        runner.Check(rightBounce && bounced && velocity.x < 0.0f,
                     "A bullet heading right reflects from the right wall");
        runner.Check(position.x <= static_cast<float>(kCols * kCell) - kBulletRadiusPx + 0.01f,
                     "Bullet never penetrates the right wall");

        position = CellCenter(Cell{ kCols / 2, kRows - 2 });
        velocity = Vec2f(0.0f, kBulletSpeedPxPerS);
        bounced = false;
        bounceCount = 0;
        const bool bottomBounce = AdvanceBulletWithBounce(maze, position, velocity, 0.25f,
                                                           kBulletRadiusPx, bounced, bounceCount,
                                                           kBounces.initial);
        runner.Check(bottomBounce && bounced && velocity.y < 0.0f,
                     "A bullet heading down reflects from the bottom wall");

        position = Vec2f(465.0f, 315.0f);
        velocity = Vec2f(kBulletSpeedPxPerS, 0.0f);
        bounced = false;
        bounceCount = 0;
        const bool shortMove = AdvanceBulletWithBounce(maze, position, velocity, 0.02f,
                                                        kBulletRadiusPx, bounced, bounceCount,
                                                        kBounces.initial);
        runner.Check(!shortMove && !bounced && velocity.x > 0.0f,
                     "A short move inside a corridor does not bounce");

        Maze blocked = OpenTestMaze();
        blocked.SetWall(16, kRows / 2, true);
        runner.Check(!blocked.HasLineOfSight(Cell{ 8, kRows / 2 }, Cell{ kCols - 3, kRows / 2 }),
                     "Line of sight is blocked by a wall cell");
        runner.Check(blocked.HasLineOfSight(Cell{ 8, kRows / 2 }, Cell{ 15, kRows / 2 }),
                     "Line of sight along an open row is true");
        runner.Check(!blocked.HasLineOfSight(Cell{ 8, kRows / 2 }, Cell{ 12, kRows / 2 + 4 }),
                     "Diagonal cells are not treated as aligned line of sight");
    }

    runner.Section("Game setup");
    {
        Settings settings = Settings::Defaults();
        settings.maxHealth = 60;
        Game game;
        game.Start(GameMode::Ai, settings, 12345);
        const Tank& first = game.GetTank(0);
        const Tank& second = game.GetTank(1);
        runner.Check(game.GetMaze().IsOpen(first.cell.col, first.cell.row) &&
                         game.GetMaze().IsOpen(second.cell.col, second.cell.row),
                     "Both tanks spawn in open cells");
        runner.Check(first.cell != second.cell, "Tanks do not share a starting cell");
        runner.Check(!game.GetMaze().HasLineOfSight(first.cell, second.cell),
                     "Starting positions are not in direct line of sight");
        runner.Check(first.hp == 60 && second.hp == 60, "Health setting is applied to both tanks");
        runner.Check(first.pos == CellCenter(first.cell) && second.pos == CellCenter(second.cell),
                     "Tanks start at the exact centre of their cells");
        runner.Check(game.GetBullets().empty() && !game.Finished(), "A new match starts clean and unfinished");
        runner.Check(second.isBot, "Second tank is computer controlled in AI mode");
    }

    runner.Section("Automated matches (full simulation)");
    {
        Settings settings = Settings::Defaults();
        settings.maxHealth = 20;
        settings.fireIntervalMs = 200;
        settings.maxBounces = 8;
        settings.showAiPath = true;
        runner.Info("Automated matches use MaxBounces=" + std::to_string(settings.maxBounces));

        struct Match { GameMode mode; unsigned seed; };
        const Match matches[] = {
            { GameMode::Ai, 101 }, { GameMode::Ai, 202 }, { GameMode::Ai, 303 },
            { GameMode::Ai, 404 }, { GameMode::Ai, 505 },
            { GameMode::TwoPlayers, 707 }, { GameMode::TwoPlayers, 808 },
            { GameMode::TwoPlayers, 909 }
        };

        int finished = 0;
        for (const Match& match : matches)
        {
            Game game;
            game.Start(match.mode, settings, match.seed);
            AutoPilot firstPilot;
            AutoPilot secondPilot;
            bool corrupted = false;
            for (int frame = 0; frame < 60 * 90 && !game.Finished(); ++frame)
            {
                InputState input = firstPilot.Think(game, 0);
                if (match.mode == GameMode::TwoPlayers)
                {
                    const InputState second = secondPilot.Think(game, 1);
                    input = MergeInputs(input, second);
                }
                game.Update(input, 1.0f / 60.0f);
                corrupted = corrupted || game.GetBullets().size() > static_cast<std::size_t>(kMaxBullets) ||
                            game.GetTank(0).hp < 0 || game.GetTank(1).hp < 0;
                for (const Bullet& bullet : game.GetBullets())
                    corrupted = corrupted || bullet.bounces > settings.maxBounces;
            }
            if (game.Finished())
                ++finished;
            runner.Check(game.Finished() && !corrupted,
                         std::string(match.mode == GameMode::Ai ? "AI match" : "Two-player match") +
                             " finishes cleanly (seed " + std::to_string(match.seed) + ")");
            if (game.Finished())
            {
                const GameResult& result = game.Result();
                runner.Check(result.winner >= -1 && result.winner <= 1 && result.seconds > 0.0f,
                             "Result is valid (seed " + std::to_string(match.seed) + ")");
                runner.Check(game.GetBullets().size() <= static_cast<std::size_t>(kMaxBullets),
                             "Bullet count stays bounded (seed " + std::to_string(match.seed) + ")");
                runner.Info("Match seed " + std::to_string(match.seed) + ": winner=" +
                            std::to_string(result.winner) + ", time=" +
                            Format("%.2f", result.seconds) + "s, shots=" +
                            std::to_string(result.shots[0] + result.shots[1]) + ", hits=" +
                            std::to_string(result.hits[0] + result.hits[1]));
            }
        }
        runner.Check(finished == static_cast<int>(sizeof(matches) / sizeof(matches[0])),
                     "All automated matches reach a decisive result");
    }

    runner.Section("Guard and perfect guard");
    {
        // 分别取正面、后方、侧面和超出距离的点，验证防御带的方向与深度。
        const Vec2f tankPos(100.0f, 100.0f);
        const float frontOffset = kTankRadiusPx + kGuardDepthPx * 0.5f;
        const bool frontIn = InGuardZone(tankPos, Direction::Right, tankPos + Vec2f(frontOffset, 0.0f),
                                        kTankRadiusPx, kBulletRadiusPx, static_cast<float>(kCell), kGuardZoneCells);
        const bool backOut = InGuardZone(tankPos, Direction::Right, tankPos + Vec2f(-frontOffset, 0.0f),
                                         kTankRadiusPx, kBulletRadiusPx, static_cast<float>(kCell), kGuardZoneCells);
        const bool sideOut = InGuardZone(tankPos, Direction::Right, tankPos + Vec2f(0.0f, frontOffset),
                                         kTankRadiusPx, kBulletRadiusPx, static_cast<float>(kCell), kGuardZoneCells);
        const float farOffset = kTankRadiusPx + kGuardDepthPx * 1.5f;
        const bool farOut = InGuardZone(tankPos, Direction::Right, tankPos + Vec2f(farOffset, 0.0f),
                                        kTankRadiusPx, kBulletRadiusPx, static_cast<float>(kCell), kGuardZoneCells);
        runner.Check(frontIn && !backOut && !sideOut && !farOut,
                     "Guard zone covers only the front 1/5-cell band");

        // 持续按住防御直到精准窗口结束，验证正面普通格挡只扣一半生命值。
        Settings guardSettings = Settings::Defaults();
        guardSettings.maxHealth = 20;
        guardSettings.aiGuardPercent = 0;
        guardSettings.aiParryPercent = 0;
        guardSettings.maxBounces = 8;
        Game guardGame;
        guardGame.Start(GameMode::Ai, guardSettings, 1);
        InputState holdGuard;
        holdGuard.guard[0] = true;
        bool guardSeen = false;
        bool damageHalved = false;
        for (int frame = 0; frame < 60 * 20 && !guardGame.Finished(); ++frame)
        {
            const int hpBefore = guardGame.GetTank(0).hp;
            const int guardBefore = guardGame.Result().guardBlocks[0];
            guardGame.Update(holdGuard, 1.0f / 60.0f);
            if (guardGame.Result().guardBlocks[0] > guardBefore)
            {
                guardSeen = true;
                damageHalved = (hpBefore - guardGame.GetTank(0).hp) == (kBulletDamage / 2);
                break;
            }
        }
        runner.Check(guardSeen && damageHalved, "Holding guard halves front damage");

        // 用确定的概率分别验证普通防御与精准防御，消除随机波动。
        Settings normalSettings = guardSettings;
        normalSettings.aiGuardPercent = 100;
        Game normalGame;
        normalGame.Start(GameMode::Ai, normalSettings, 101);
        AutoPilot normalPilot;
        for (int frame = 0; frame < 60 * 30 && !normalGame.Finished(); ++frame)
            normalGame.Update(normalPilot.Think(normalGame, 0), 1.0f / 60.0f);

        // 本局玩家始终不开火，电脑拦下的只能是自己射出后返回的子弹。
        Settings ownSettings = normalSettings;
        ownSettings.maxHealth = 300;
        ownSettings.maxBounces = 50;
        ownSettings.parryWindowMs = 500;
        Game ownGame;
        ownGame.Start(GameMode::Ai, ownSettings, 4);
        InputState ownInput;
        bool ownGuardSeen = false;
        for (int frame = 0; frame < 60 * 45; ++frame)
        {
            ownInput.guard[0] = ((frame / 12) % 2 == 0);
            ownGame.Update(ownInput, 1.0f / 60.0f);
            if (ownGame.Result().guardBlocks[1] > 0)
            {
                ownGuardSeen = true;
                break;
            }
            if (ownGame.Finished())
                break;
        }
        runner.Check(normalGame.Result().guardBlocks[1] > 0 && normalGame.Result().perfectGuards[1] == 0 &&
                         ownGuardSeen,
                     "AI normal guard covers player shots and its own returning shots");

        Settings parrySettings = guardSettings;
        parrySettings.aiGuardPercent = 0;
        parrySettings.aiParryPercent = 100;
        Game parryGame;
        parryGame.Start(GameMode::Ai, parrySettings, 1);
        AutoPilot parryPilot;
        bool parrySeen = false;
        bool parryNoDamage = false;
        bool perfectBounceCounted = false;
        for (int frame = 0; frame < 60 * 30 && !parryGame.Finished(); ++frame)
        {
            const int aiHealthBefore = parryGame.GetTank(1).hp;
            const int parryBefore = parryGame.Result().perfectGuards[1];
            const std::vector<Bullet> bulletsBefore = parryGame.GetBullets();
            parryGame.Update(parryPilot.Think(parryGame, 0), 1.0f / 60.0f);
            if (parryGame.Result().perfectGuards[1] > parryBefore)
            {
                parrySeen = true;
                parryNoDamage = (parryGame.GetTank(1).hp == aiHealthBefore);
                for (const Bullet& after : parryGame.GetBullets())
                {
                    for (const Bullet& before : bulletsBefore)
                    {
                        if (before.id == after.id && after.owner == 0 && after.bounces > before.bounces)
                            perfectBounceCounted = true;
                    }
                }
                break;
            }
        }
        runner.Check(parrySeen && parryNoDamage && perfectBounceCounted,
                     "AI perfect guard negates damage and counts the reflected bounce");
    }

    runner.Section("Turn in place and hold to move");
    {
        Settings settings = Settings::Defaults();
        settings.aiGuardPercent = 0;
        settings.aiParryPercent = 0;
        const float dtSeconds = 1.0f / 60.0f;
        const int tapFrames = static_cast<int>(kTurnMoveHoldSeconds / dtSeconds / 2.0f);
        const int holdFrames = static_cast<int>(std::ceil(kTurnMoveHoldSeconds / dtSeconds)) + 3;

        Game tapGame;
        tapGame.Start(GameMode::Ai, settings, 1);
        const Tank start = tapGame.GetTank(0);
        InputState up;
        up.up[0] = true;
        for (int frame = 0; frame < tapFrames; ++frame)
            tapGame.Update(up, dtSeconds);
        const Tank& tapped = tapGame.GetTank(0);
        const bool turnedOnly = tapped.dir == Direction::Up && !tapped.moving && tapped.cell == start.cell;
        for (int frame = tapFrames; frame < holdFrames; ++frame)
            tapGame.Update(up, dtSeconds);
        const bool heldMoved = tapGame.GetTank(0).moving || tapGame.GetTank(0).cell != start.cell;
        runner.Check(turnedOnly && heldMoved,
                     "Tapping a new direction turns in place; holding starts movement");

        Game sameGame;
        sameGame.Start(GameMode::Ai, settings, 1);
        InputState tapUp;
        tapUp.up[0] = true;
        for (int frame = 0; frame < tapFrames; ++frame)
            sameGame.Update(tapUp, dtSeconds);
        sameGame.Update(InputState(), dtSeconds);
        InputState sameUp;
        sameUp.up[0] = true;
        sameGame.Update(sameUp, dtSeconds);
        const Tank& sameTank = sameGame.GetTank(0);
        runner.Check(sameTank.dir == Direction::Up && sameTank.moving,
                     "Pressing the tank's current direction starts movement immediately");
    }

    runner.Section("Simulation invariants");
    {
        Settings settings;
        settings.fire[0] = settings.up[0];
        settings.guard[0] = VK_ESCAPE;
        settings.Validate();
        runner.Check(settings.fire[0] != settings.up[0] && settings.guard[0] != VK_ESCAPE,
                     "Validation rejects conflicting keys and the reserved pause key");

        settings.maxHealth = 20;
        settings.maxBounces = 8;
        settings.aiParryPercent = 0;
        settings.aiGuardPercent = 0;
        Game game;
        InputState hold;
        hold.guard[0] = true;
        game.Start(GameMode::Ai, settings, 4);
        game.Update(hold, std::numeric_limits<float>::quiet_NaN());
        game.Update(hold, std::numeric_limits<float>::infinity());
        runner.Check(game.Elapsed() == 0.0f && !game.GetTank(0).guarding,
                     "Non-finite frame times leave the match untouched");

        game.Update(hold, 0.5f * static_cast<float>(kTickSeconds));
        const bool pending = game.Elapsed() == 0.0f;
        game.Update(hold, 0.5f * static_cast<float>(kTickSeconds));
        runner.Check(pending && game.Elapsed() == static_cast<float>(kTickSeconds),
                     "Two half ticks advance exactly one simulation tick");

        Settings snapshot;
        snapshot.fireIntervalMs = 1;
        game.Start(GameMode::TwoPlayers, snapshot, 9);
        snapshot.fireIntervalMs = kFireMs.maximum;
        InputState fire;
        fire.fire[0] = true;
        game.Update(fire, static_cast<float>(kTickSeconds));
        runner.Check(game.GetTank(0).fireCooldownSeconds == SecondsFromMs(kFireMs.minimum),
                     "A match stores validated rules independently of menu edits");

        // 种子 4 的这一帧曾出现子弹直接跨过防御带的情况，对比相同总时长的两种更新方式。
        game.Start(GameMode::Ai, settings, 4);
        constexpr float tick = 1.0f / 60.0f;
        for (int i = 0; i < 239; ++i)
            game.Update(hold, tick);
        Game slow = game;
        slow.Update(hold, 0.05f);
        for (int i = 0; i < 3; ++i)
            game.Update(hold, tick);
        runner.Check(game.GetTank(0).hp == 15 && game.Result().guardBlocks[0] == 1 &&
                         slow.GetTank(0).hp == game.GetTank(0).hp &&
                         slow.Result().guardBlocks[0] == game.Result().guardBlocks[0],
                     "A 50 ms frame resolves the same blocks and damage as three 60 Hz ticks");

        settings.maxHealth = 300;
        settings.aiParryPercent = 75;
        settings.parryWindowMs = 500;
        settings.maxBounces = kBounces.initial;
        game.Start(GameMode::Ai, settings, 4);
        std::map<int, int> decisions;
        bool consistent = true;
        int previous = -1;
        int reacquired = 0;
        for (int i = 0; i < 3600 && !game.Finished(); ++i)
        {
            hold.guard[0] = i % 20 != 0;
            game.Update(hold, tick);
            const Tank& bot = game.GetTank(1);
            const int id = bot.aiThreatBulletId;
            if (id >= 0 && id != previous)
            {
                const auto entry = decisions.emplace(id, bot.aiGuardMode);
                if (!entry.second)
                {
                    ++reacquired;
                    consistent = consistent && entry.first->second == bot.aiGuardMode;
                }
            }
            previous = id;
        }
        runner.Check(reacquired > 0 && consistent, "Reacquiring a bullet preserves its first AI guard decision");
    }

    runner.Section("Projectile sampling");
    {
        const Maze maze = OpenTestMaze();
        const Vec2f tankPos = CellCenter(Cell{10, 10});
        Vec2f pos = tankPos + Vec2f(22.0f, 0.0f);
        Vec2f velocity(-kBulletSpeedPxPerS, 0.0f);
        bool reflected = false;
        int bounces = 0;
        int samples = 0;
        AdvanceBulletWithBounce(maze, pos, velocity, 0.05f, kBulletRadiusPx, reflected, bounces,
                                kBounces.initial, [&] {
            ++samples;
            return !InGuardZone(tankPos, Direction::Right, pos, kTankRadiusPx,
                                kBulletRadiusPx, kCell, kGuardZoneCells);
        });
        runner.Check(samples > 1 && InGuardZone(tankPos, Direction::Right, pos, kTankRadiusPx,
                                                kBulletRadiusPx, kCell, kGuardZoneCells),
                     "Long travel stops on the first sub-step inside a shield");
        const Vec2f before = pos;
        AdvanceBulletWithBounce(maze, pos, velocity, std::numeric_limits<float>::infinity(),
                                kBulletRadiusPx, reflected, bounces, kBounces.initial);
        runner.Check(pos == before && !reflected && bounces == 0, "Invalid projectile time cannot move a bullet");

        pos = CellCenter(Cell{kCols - 2, kRows / 2});
        velocity = Vec2f(kBulletSpeedPxPerS, 0.0f);
        bool beyondBudget = false;
        AdvanceBulletWithBounce(maze, pos, velocity, 0.1f, kBulletRadiusPx, reflected, bounces, 0, [&] {
            beyondBudget = beyondBudget || reflected;
            return true;
        });
        runner.Check(reflected && bounces == 1 && !beyondBudget,
                     "An exhausted bounce budget stops before another contact");
    }

    const int total = runner.Passed() + runner.Failed();
    std::vector<std::string> output;
    char header[256] = {};
    std::snprintf(header, sizeof(header),
                  "TankWar automated self-test report\n"
                  "==================================\n"
                  "Total checks: %d   Passed: %d   Failed: %d\n",
                  total, runner.Passed(), runner.Failed());
    output.push_back(header);
    output.insert(output.end(), runner.Lines().begin(), runner.Lines().end());

    FILE* file = ::_wfopen(reportPath.c_str(), L"wt");
    if (file)
    {
        for (const std::string& line : output)
        {
            std::fputs(line.c_str(), file);
            std::fputs("\n", file);
        }
        std::fclose(file);
    }

    return runner.Failed() == 0;
}
