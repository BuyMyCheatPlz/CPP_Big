#include "Game.h"

#include <algorithm>
#include <cmath>

namespace tw {

// 移动途中保留出发格和目标格，到达格心时才提交新的逻辑坐标。
// 剩余距离小于单步位移时直接吸附到格心，避免越过目标后反复折返。
void Game::AdvanceTanks(float dtSeconds)
{
    for (Tank& tank : tanks_)
    {
        if (tank.destroyed || !tank.moving)
            continue;

        const Vec2f target = CellCenter(tank.targetCell);
        const Vec2f difference = target - tank.pos;
        const float remaining = static_cast<float>(difference.Length());
        const float step = tank.speedPxPerS * dtSeconds;

        if (remaining <= step + 1e-4f)
        {
            tank.pos = target;
            tank.cell = tank.targetCell;
            tank.moving = false;
        }
        else if (remaining > 1e-5f)
        {
            tank.pos += difference * (step / remaining);
        }
    }
}

// 每个方向独立记录按下瞬间是否需要转向。多个方向同时按住时，按上、下、左、右依次取第一个。
void Game::UpdateTankInput(int index, const InputState& input, float dtSeconds)
{
    Tank& tank = tanks_[static_cast<std::size_t>(index)];
    if (tank.destroyed)
        return;

    const bool held[kDirectionCount] = {
        input.up[index], input.right[index], input.down[index], input.left[index]
    };
    for (int direction = 0; direction < kDirectionCount; ++direction)
    {
        if (!held[direction])
        {
            directionHoldSeconds_[index][direction] = 0.0f;
            directionTurn_[index][direction] = false;
            continue;
        }

        const bool freshPress = directionHoldSeconds_[index][direction] <= 0.0f;
        if (freshPress)
        {
            directionTurn_[index][direction] =
                tank.dir != static_cast<Direction>(direction);
        }
        directionHoldSeconds_[index][direction] += dtSeconds;
    }

    if (!tank.moving)
    {
        bool hasDirection = false;
        Direction direction = Direction::Up;
        if (input.up[index]) { direction = Direction::Up; hasDirection = true; }
        else if (input.down[index]) { direction = Direction::Down; hasDirection = true; }
        else if (input.left[index]) { direction = Direction::Left; hasDirection = true; }
        else if (input.right[index]) { direction = Direction::Right; hasDirection = true; }
        if (hasDirection)
        {
            const int directionIndex = static_cast<int>(direction);
            const bool turnedFromThisPress =
                directionTurn_[index][directionIndex];
            const bool sameDirection = tank.dir == direction && !turnedFromThisPress;
            const bool heldLongEnough =
                directionHoldSeconds_[index][directionIndex] >= kTurnMoveHoldSeconds;

            // 按下时若已同向，可立即起步。转向后的持续按压仍要等满阈值，
            // 否则下一步就会把刚转过来的方向误判为一次新的同向按键。
            if (!sameDirection)
                tank.dir = direction;
            if (sameDirection || heldLongEnough)
                TryStartStep(index, direction);
        }
    }

    if (input.fire[index])
        TryFire(index);
}

// 对方在移动中同时占用出发格和预订的目标格，防止两辆坦克对穿或同时进入一格。
bool Game::CellBlockedByOther(int index, const Cell& cell) const
{
    const Tank& other = tanks_[static_cast<std::size_t>(1 - index)];
    if (other.destroyed)
        return false;
    if (other.cell == cell)
        return true;
    return other.moving && other.targetCell == cell;
}

void Game::TryStartStep(int index, Direction direction)
{
    Tank& tank = tanks_[static_cast<std::size_t>(index)];
    if (tank.destroyed || tank.moving)
        return;

    // 允许朝墙转向以便瞄准，只有目标格可进入时才开始移动。
    tank.dir = direction;
    const Cell next = tank.cell + DirectionCell(direction);
    if (!maze_.IsOpen(next.col, next.row))
        return;
    if (CellBlockedByOther(index, next))
        return;

    tank.targetCell = next;
    tank.moving = true;
}

} // 命名空间 tw
