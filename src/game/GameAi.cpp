#include "Game.h"

#include <algorithm>
#include <cmath>
#include <limits>

namespace tw {

// 到达格心后才允许改向。有直线视野时优先瞄准，否则按 A* 路径迈出下一步。
// 移动途中只有炮口已经对准时才能开火，同时受反应延迟与发射冷却约束。
void Game::UpdateAi()
{
    Tank& bot = tanks_[1];
    Tank& player = tanks_[0];
    if (bot.destroyed || player.destroyed)
    {
        aiGuardHeld_ = false;
        aiGuardSuppressPerfect_ = false;
        return;
    }

    const bool lineOfSight = maze_.HasLineOfSight(bot.cell, player.cell);

    if (!bot.moving)
    {
        if (lineOfSight)
        {
            const Direction aim = DirectionBetweenCells(bot.cell, player.cell);
            bot.dir = aim;
            if (aiFireDelaySeconds_ <= 0.0f && TryFire(1))
                aiFireDelaySeconds_ = kAiReactionSeconds;
        }
        else
        {
            if (aiPath_.empty() || aiPath_.front() != bot.cell || aiPath_.back() != player.cell)
                RecomputeAiPath();

            if (aiPath_.size() >= 2)
            {
                const Direction direction = DirectionBetweenCells(bot.cell, aiPath_[1]);
                TryStartStep(1, direction);
            }
        }
    }
    else if (lineOfSight && aiFireDelaySeconds_ <= 0.0f)
    {
        const Direction aim = DirectionBetweenCells(bot.cell, player.cell);
        if (bot.dir == aim && TryFire(1))
            aiFireDelaySeconds_ = kAiReactionSeconds;
    }

    UpdateAiGuard();
}

// 决策随子弹保存，举盾时机按当前预计到达时间重新计算。
// 普通防御需显式关闭精准窗口，避免提前举盾被误算成精准反射。
void Game::UpdateAiGuard()
{
    Tank& bot = tanks_[1];
    if (bot.destroyed)
    {
        aiGuardHeld_ = false;
        aiGuardSuppressPerfect_ = false;
        return;
    }

    float timeToGuardSeconds = 0.0f;
    Bullet* threat = FindAiThreat(timeToGuardSeconds);
    if (!threat)
    {
        bot.aiThreatBulletId = -1;
        bot.aiGuardMode = 0;
        aiGuardHeld_ = false;
        aiGuardSuppressPerfect_ = false;
        return;
    }

    if (threat->aiGuardMode < 0)
    {
        // 一颗子弹只抽一次。精准防御优先，普通防御最多占用余下的概率区间。
        const int roll = static_cast<int>(aiRng_() % 100u);
        if (roll < settings_.aiParryPercent)
            threat->aiGuardMode = 2;
        else if (roll < settings_.aiParryPercent + settings_.aiGuardPercent)
            threat->aiGuardMode = 1;
        else
            threat->aiGuardMode = 0;
    }
    bot.aiThreatBulletId = threat->id;
    bot.aiGuardMode = threat->aiGuardMode;

    aiGuardHeld_ = false;
    aiGuardSuppressPerfect_ = false;
    if (bot.aiGuardMode == 1 && timeToGuardSeconds <= kAiNormalGuardLeadSeconds)
    {
        aiGuardHeld_ = true;
        aiGuardSuppressPerfect_ = true;
    }
    else if (bot.aiGuardMode == 2 &&
             timeToGuardSeconds <= SecondsFromMs(settings_.parryWindowMs) * kAiPerfectGuardLeadFactor)
    {
        aiGuardHeld_ = true;
    }
}

// 把子弹位置和速度换算到坦克的前后、左右方向，估算飞到护盾前缘的时间和左右偏差。
// 这里只按当前飞行方向直线估算，不提前算未来撞墙；最终有没有打中以实际碰撞检测为准。
Bullet* Game::FindAiThreat(float& timeToGuardSeconds)
{
    const Tank& bot = tanks_[1];
    const Vec2f direction = DirectionVector(bot.dir);
    const float widthPx = kTankRadiusPx + kBulletRadiusPx;
    const float guardFarPx = kTankRadiusPx + kGuardDepthPx;

    Bullet* nearest = nullptr;
    Bullet* current = nullptr;
    float nearestTimeSeconds = std::numeric_limits<float>::max();
    float currentTimeSeconds = nearestTimeSeconds;

    for (Bullet& bullet : bullets_)
    {
        // 只看当前轨迹，电脑自己发射的子弹也可能撞墙或被反射后返回。
        if (!bullet.alive)
            continue;

        const Vec2f relative = bullet.pos - bot.pos;
        const float forwardPx = relative.x * direction.x + relative.y * direction.y;
        if (forwardPx < kTankRadiusPx)
            continue;

        const float forwardSpeedPxPerS = bullet.velocity.x * direction.x + bullet.velocity.y * direction.y;
        if (forwardSpeedPxPerS >= -1.0f)
            continue;

        const float approachSpeedPxPerS = -forwardSpeedPxPerS;
        float timeSeconds = 0.0f;
        if (forwardPx > guardFarPx)
            timeSeconds = (forwardPx - guardFarPx) / approachSpeedPxPerS;
        if (timeSeconds > kAiThreatHorizonSeconds)
            continue;

        const float lateralSpeedPxPerS = bullet.velocity.x * direction.y - bullet.velocity.y * direction.x;
        const float signedLateralPx = relative.x * direction.y - relative.y * direction.x;
        const float predictedLateralPx = signedLateralPx + lateralSpeedPxPerS * timeSeconds;
        if (std::fabs(predictedLateralPx) > widthPx)
            continue;

        if (bullet.id == bot.aiThreatBulletId)
        {
            current = &bullet;
            currentTimeSeconds = timeSeconds;
        }
        if (timeSeconds < nearestTimeSeconds)
        {
            nearestTimeSeconds = timeSeconds;
            nearest = &bullet;
        }
    }

    // 已锁定的目标仍有威胁时继续跟踪，避免后来的子弹打断举盾时机。
    if (current)
    {
        timeToGuardSeconds = currentTimeSeconds;
        return current;
    }

    timeToGuardSeconds = nearest ? nearestTimeSeconds : 0.0f;
    return nearest;
}

void Game::RecomputeAiPath()
{
    const Tank& bot = tanks_[1];
    const Tank& player = tanks_[0];
    aiPath_ = maze_.FindPath(bot.cell, player.cell);
}

} // 命名空间 tw
