#pragma once

#include <functional>

#include "common/GameTypes.h"

namespace tw {

class Maze;

// 两圆相切也算命中。比较距离的平方可省去开方。
inline bool CirclesIntersect(const Vec2f& a, float radiusA, const Vec2f& b, float radiusB)
{
    const float radius = radiusA + radiusB;
    return DistanceSquared(a, b) <= radius * radius;
}

// 炮口生成的子弹可能与发射者重叠，首次反弹前免于自伤。
inline bool BulletCanHurtTank(int owner, bool bounced, int tankIndex)
{
    return tankIndex != owner || bounced;
}

// 把弹心投影到坦克朝向，防御带从车体前缘向外延伸，纵深以格为单位。
// 侧向半宽包含子弹半径。是否举盾、子弹是否正在靠近由战斗逻辑判断。
bool InGuardZone(const Vec2f& tankPos, Direction direction, const Vec2f& bulletPos,
                 float tankRadius, float bulletRadius, float cellSize, float guardDepthCells);

// 按距离拆分子步，分别处理横向和纵向撞墙。每个有效子步后调用 afterStep，
// 回调可以反转速度，返回 false 则立即停止。本函数的返回值只表示是否发生过撞墙反射。
bool AdvanceBulletWithBounce(const Maze& maze, Vec2f& position, Vec2f& velocity, float dtSeconds,
                             float radius, bool& bounced, int& bounceCount, int maxBounces,
                             const std::function<bool()>& afterStep = {});

} // 命名空间 tw
