#include "Collision.h"

#include <algorithm>
#include <cmath>

#include "Maze.h"

namespace tw {

// 点积给出弹心在炮口方向的有符号距离，二维叉积绝对值给出到朝向轴的横向距离。
bool InGuardZone(const Vec2f& tankPos, Direction direction, const Vec2f& bulletPos,
                 float tankRadius, float bulletRadius, float cellSize, float guardDepthCells)
{
    const Vec2f forward = DirectionVector(direction);
    const Vec2f relative = bulletPos - tankPos;
    const float ahead = relative.x * forward.x + relative.y * forward.y;
    const float lateral = std::fabs(relative.x * forward.y - relative.y * forward.x);
    const float guardNear = tankRadius;
    const float guardFar = guardNear + cellSize * guardDepthCells;
    return ahead >= guardNear && ahead <= guardFar && lateral <= tankRadius + bulletRadius;
}

// 把这一步的路程拆成若干小步。先试着横着走、再试着竖着走，哪个方向撞墙就把那个方向速度反向。
// 撞墙次数用完后立刻停止，不再触发这一小步后面的护盾或命中判定。
bool AdvanceBulletWithBounce(const Maze& maze, Vec2f& position, Vec2f& velocity, float dtSeconds,
                             float radius, bool& bounced, int& bounceCount, int maxBounces,
                             const std::function<bool()>& afterStep)
{
    if (!std::isfinite(dtSeconds) || dtSeconds <= 0.0f ||
        !std::isfinite(radius) || radius <= 0.0f ||
        !std::isfinite(position.x) || !std::isfinite(position.y) ||
        bounceCount < 0 || bounceCount > maxBounces)
        return false;

    const float speedPxPerS = static_cast<float>(velocity.Length());
    if (!std::isfinite(speedPxPerS) || speedPxPerS < 1e-6f)
        return false;

    float remaining = speedPxPerS * dtSeconds;
    if (!std::isfinite(remaining) || remaining > kBulletSpeedPxPerS * kBulletLifeSeconds)
        return false;

    bool didBounce = false;
    while (remaining > 1e-4f)
    {
        const float step = std::min(remaining, kCollisionStepPx);
        remaining -= step;

        bool hitX = false;
        bool hitY = false;

        if (std::fabs(velocity.x) > 1e-4f)
        {
            const Vec2f candidate(position.x + velocity.x * (step / speedPxPerS), position.y);
            if (maze.CircleHitsWall(candidate, radius))
            {
                hitX = true;
            }
            else
            {
                position.x = candidate.x;
            }
        }

        if (std::fabs(velocity.y) > 1e-4f)
        {
            const Vec2f candidate(position.x, position.y + velocity.y * (step / speedPxPerS));
            if (maze.CircleHitsWall(candidate, radius))
            {
                hitY = true;
            }
            else
            {
                position.y = candidate.y;
            }
        }

        if (hitX)
        {
            velocity.x = -velocity.x;
            didBounce = true;
            ++bounceCount;
        }
        if (hitY)
        {
            velocity.y = -velocity.y;
            didBounce = true;
            ++bounceCount;
        }

        if (hitX || hitY)
            bounced = true;
        if (bounceCount > maxBounces || (afterStep && !afterStep()))
            break;
    }

    return didBounce;
}

} // 命名空间 tw
