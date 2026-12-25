#include "AutoPilot.h"

namespace tw {

namespace {

void SetDirectionInput(InputState& input, int player, Direction direction)
{
    input.up[player] = direction == Direction::Up;
    input.down[player] = direction == Direction::Down;
    input.left[player] = direction == Direction::Left;
    input.right[player] = direction == Direction::Right;
}

} // 匿名命名空间

// 测试玩家只通过按键表达意图。直线可达时瞄准射击，否则沿寻路结果选择下一格。
InputState AutoPilot::Think(const Game& game, int player)
{
    InputState input;
    const Tank& self = game.GetTank(player);
    const Tank& enemy = game.GetTank(1 - player);
    if (self.destroyed || enemy.destroyed)
        return input;

    const Maze& maze = game.GetMaze();
    const bool lineOfSight = maze.HasLineOfSight(self.cell, enemy.cell);

    if (lineOfSight)
    {
        const Direction aim = DirectionBetweenCells(self.cell, enemy.cell);
        if (!self.moving)
        {
            SetDirectionInput(input, player, aim);
            input.fire[player] = true;
        }
        else if (self.dir == aim)
        {
            input.fire[player] = true;
        }
        return input;
    }

    if (self.moving)
        return input;

    if (path_.empty() || path_.front() != self.cell || !hasGoal_ || goal_ != enemy.cell)
    {
        path_ = maze.FindPath(self.cell, enemy.cell);
        goal_ = enemy.cell;
        hasGoal_ = true;
    }

    if (path_.size() >= 2)
    {
        const Direction next = DirectionBetweenCells(self.cell, path_[1]);
        SetDirectionInput(input, player, next);
    }
    return input;
}

} // 命名空间 tw
