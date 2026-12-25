#pragma once

#ifndef NOMINMAX
#define NOMINMAX
#endif
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>

#include <cmath>
#include <string>
#include <string_view>

#include "GameProfile.h"
#include "TemplateUtils.h"

namespace tw {

enum class Direction : int
{
    Up = 0,
    Right = 1,
    Down = 2,
    Left = 3
};

constexpr int kDirectionCount = 4;
// 方向按顺时针编号，输入数组按此顺序索引。编号加二再对四取余得到反方向。
static_assert(kDirectionCount == 4 && static_cast<int>(Direction::Up) == 0 &&
              static_cast<int>(Direction::Right) == 1 && static_cast<int>(Direction::Down) == 2 &&
              static_cast<int>(Direction::Left) == 3, "Direction order must remain clockwise");

enum class GameMode
{
    Ai,
    TwoPlayers
};

enum class Screen
{
    Menu,
    Settings,
    Playing,
    Paused,
    Result
};

enum KeyField
{
    KeyUp = 0,
    KeyDown = 1,
    KeyLeft = 2,
    KeyRight = 3,
    KeyFire = 4,
    KeyGuard = 5,
    KeyFieldCount = 6
};

struct Cell
{
    int col = 0;
    int row = 0;

    bool operator==(const Cell& other) const { return col == other.col && row == other.row; }
    bool operator!=(const Cell& other) const { return !(*this == other); }
};

inline Cell operator+(const Cell& a, const Cell& b) { return Cell{a.col + b.col, a.row + b.row}; }

inline Cell DirectionCell(Direction d)
{
    switch (d)
    {
    case Direction::Up: return Cell{0, -1};
    case Direction::Right: return Cell{1, 0};
    case Direction::Down: return Cell{0, 1};
    default: return Cell{-1, 0};
    }
}

inline Vec2f DirectionVector(Direction d)
{
    switch (d)
    {
    case Direction::Up: return Vec2f(0.0f, -1.0f);
    case Direction::Right: return Vec2f(1.0f, 0.0f);
    case Direction::Down: return Vec2f(0.0f, 1.0f);
    default: return Vec2f(-1.0f, 0.0f);
    }
}

// 绘图以正上方为零度，在纵轴向下的窗口坐标中按顺时针旋转。
inline float DirectionAngleDeg(Direction d)
{
    switch (d)
    {
    case Direction::Up: return 0.0f;
    case Direction::Right: return 90.0f;
    case Direction::Down: return 180.0f;
    default: return 270.0f;
    }
}

inline Direction OppositeDirection(Direction d)
{
    return static_cast<Direction>((static_cast<int>(d) + 2) % kDirectionCount);
}

inline Direction DirectionBetweenCells(const Cell& from, const Cell& to)
{
    if (to.row < from.row) return Direction::Up;
    if (to.row > from.row) return Direction::Down;
    if (to.col > from.col) return Direction::Right;
    return Direction::Left;
}

// 逻辑格坐标以左上角为基准，增加半格后得到碰撞和绘制使用的像素中心。
inline Vec2f CellCenter(const Cell& cell)
{
    return Vec2f((cell.col + 0.5f) * kCell, (cell.row + 0.5f) * kCell);
}

inline Cell CellOfPoint(const Vec2f& point)
{
    return Cell{static_cast<int>(std::floor(point.x / kCell)),
                static_cast<int>(std::floor(point.y / kCell))};
}

inline bool IsAligned(const Cell& a, const Cell& b)
{
    return a.col == b.col || a.row == b.row;
}

inline float DistanceSquared(const Vec2f& a, const Vec2f& b)
{
    const float dx = a.x - b.x;
    const float dy = a.y - b.y;
    return dx * dx + dy * dy;
}

// 用户配置包含两套键位、对局参数和路径显示开关。窗口在开局时把设置传给对局。
struct Settings
{
    UINT up[2] = { static_cast<UINT>('W'), static_cast<UINT>(VK_UP) };
    UINT down[2] = { static_cast<UINT>('S'), static_cast<UINT>(VK_DOWN) };
    UINT left[2] = { static_cast<UINT>('A'), static_cast<UINT>(VK_LEFT) };
    UINT right[2] = { static_cast<UINT>('D'), static_cast<UINT>(VK_RIGHT) };
    UINT fire[2] = { static_cast<UINT>('Q'), static_cast<UINT>(VK_RETURN) };
    UINT guard[2] = { static_cast<UINT>('E'), static_cast<UINT>(VK_SPACE) };

    int fireIntervalMs = kFireMs.initial;
    int maxHealth = kHealth.initial;
    int maxBounces = kBounces.initial;
    int parryWindowMs = kParryMs.initial;
    int aiGuardPercent = kGuardPercent.initial;
    int aiParryPercent = kParryPercent.initial;
    bool showAiPath = false;

    static Settings Defaults() { return Settings(); }

    UINT GetKey(int player, int field) const;
    void SetKey(int player, int field, UINT key);

    bool CanBind(int player, int field, UINT key) const;
    void Validate();
    bool Load(const std::wstring& path);
    bool Save(const std::wstring& path) const;
};

// 校验、文件读写与设置面板共用这张表。排列顺序对应面板从左到右、从上到下的六个控件。
struct NumericSetting
{
    const char* name;
    int Settings::*value;
    SettingRange range;
    const wchar_t* label;
    const wchar_t* unit;
};

inline constexpr NumericSetting kNumericSettings[] = {
    {"MaxHealth", &Settings::maxHealth, kHealth, L"最大生命值", L" 点"},
    {"FireIntervalMs", &Settings::fireIntervalMs, kFireMs, L"开火间隔", L" ms"},
    {"MaxBounces", &Settings::maxBounces, kBounces, L"反弹次数", L" 次"},
    {"ParryWindowMs", &Settings::parryWindowMs, kParryMs, L"精准窗口", L" ms"},
    {"AIGuardPercent", &Settings::aiGuardPercent, kGuardPercent, L"AI 普通防御", L"%"},
    {"AIParryPercent", &Settings::aiParryPercent, kParryPercent, L"AI 精准防御", L"%"}
};
constexpr int kSettingCount = sizeof(kNumericSettings) / sizeof(kNumericSettings[0]);

constexpr bool UniqueSettings()
{
    for (int i = 0; i < kSettingCount; ++i)
        for (int j = 0; j < i; ++j)
            if (kNumericSettings[i].value == kNumericSettings[j].value ||
                std::string_view(kNumericSettings[i].name) == kNumericSettings[j].name)
                return false;
    return true;
}
static_assert(UniqueSettings(), "Each setting requires a unique config name and field");

struct InputState
{
    bool up[2] = { false, false };
    bool down[2] = { false, false };
    bool left[2] = { false, false };
    bool right[2] = { false, false };
    bool fire[2] = { false, false };
    bool guard[2] = { false, false };
};

struct GameResult
{
    bool finished = false;
    int winner = -1; // 对局结束后，−1 表示平局，0 表示玩家一，1 表示玩家二或电脑
    float seconds = 0.0f;
    int shots[2] = { 0, 0 };
    int hits[2] = { 0, 0 };
    int guardBlocks[2] = { 0, 0 };
    int perfectGuards[2] = { 0, 0 };
};

// 将虚拟键码转换成界面上的短标签。
std::wstring KeyDisplayName(UINT vk);
std::wstring ExeDirectory();
std::wstring FindGameFile(const std::wstring& relativePath);

} // 命名空间 tw
