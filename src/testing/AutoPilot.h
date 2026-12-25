#pragma once

#include <vector>

#include "game/Game.h"

namespace tw {

// 测试与截图用的模拟玩家只提交按键状态，仍走真实玩家的移动、冷却和碰撞流程。
class AutoPilot
{
public:
    InputState Think(const Game& game, int player);

private:
    std::vector<Cell> path_;
    Cell goal_;
    bool hasGoal_ = false;
};

} // 命名空间 tw
