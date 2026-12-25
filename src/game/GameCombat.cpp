#include "Game.h"

#include <algorithm>
#include <cmath>

namespace tw {

namespace {

int ColorForOwner(int owner)
{
    return owner == 0 ? 0 : 2;
}

} // 匿名命名空间

// 仅从松开变为按下时开启精准窗口。持续按住只消耗剩余时间，松开立即清空。
void Game::UpdateGuard(int index, bool held, bool allowPerfect, float dtSeconds)
{
    Tank& tank = tanks_[static_cast<std::size_t>(index)];
    const bool pressed = held && !tank.guarding;
    tank.guarding = held && !tank.destroyed;
    if (!tank.guarding || !allowPerfect)
        tank.guardParrySeconds = 0.0f;
    else if (pressed)
        tank.guardParrySeconds = SecondsFromMs(settings_.parryWindowMs);
    else
        tank.guardParrySeconds = std::max(0.0f, tank.guardParrySeconds - dtSeconds);
}

bool Game::BulletHitsGuardZone(const Tank& tank, const Bullet& bullet) const
{
    return tank.guarding &&
           InGuardZone(tank.pos, tank.dir, bullet.pos, kTankRadiusPx, kBulletRadiusPx,
                       static_cast<float>(kCell), kGuardZoneCells);
}

// 冷却结束且弹量未达上限时才创建子弹。发射成功后再更新统计，避免空扣冷却。
bool Game::TryFire(int index)
{
    Tank& tank = tanks_[static_cast<std::size_t>(index)];
    if (tank.destroyed || tank.fireCooldownSeconds > 0.0f)
        return false;
    if (bullets_.size() >= static_cast<std::size_t>(kMaxBullets))
        return false;

    Bullet bullet;
    bullet.id = static_cast<int>(nextBulletId_++);
    bullet.pos = tank.pos + DirectionVector(tank.dir) * kFireSpawnOffsetPx;
    bullet.velocity = DirectionVector(tank.dir) * kBulletSpeedPxPerS;
    bullet.owner = index;
    bullets_.push_back(bullet);

    result_.shots[index]++;
    tank.fireCooldownSeconds = SecondsFromMs(settings_.fireIntervalMs);
    tank.muzzleFlashSeconds = kMuzzleFlashSeconds;
    return true;
}

// 先淘汰超时子弹，再逐子步处理接触。命中时只标记失效，遍历结束后统一移除，
// 避免使碰撞回调正在使用的子弹引用失效。
void Game::UpdateBullets(float dtSeconds)
{
    for (Bullet& bullet : bullets_)
    {
        if (!bullet.alive)
            continue;

        bullet.ageSeconds += dtSeconds;
        if (bullet.ageSeconds > kBulletLifeSeconds)
        {
            bullet.alive = false;
            continue;
        }

        AdvanceBulletWithBounce(maze_, bullet.pos, bullet.velocity, dtSeconds, kBulletRadiusPx,
                                bullet.bounced, bullet.bounces, settings_.maxBounces, [&] {
            ResolveContact(bullet);
            return bullet.alive;
        });
        if (bullet.bounces > settings_.maxBounces)
            bullet.alive = false;
    }

    bullets_.erase(std::remove_if(bullets_.begin(), bullets_.end(),
                                  [](const Bullet& bullet) { return !bullet.alive; }),
                   bullets_.end());
}

// 只拦截正在靠近的子弹。精准防御反转速度并沿用原发射者，撞墙与反射共用次数上限。
void Game::ResolveContact(Bullet& bullet)
{
    // 护盾和车体的判定区域有重叠。迎面拦截成功后必须跳过同一子步的车体伤害。
    for (int i = 0; i < 2; ++i)
    {
        Tank& tank = tanks_[static_cast<std::size_t>(i)];
        if (tank.destroyed || !tank.guarding)
            continue;

        const Vec2f toTank = tank.pos - bullet.pos;
        if (bullet.velocity.x * toTank.x + bullet.velocity.y * toTank.y <= 0.0f)
            continue;
        if (!BulletHitsGuardZone(tank, bullet))
            continue;

        if (tank.guardParrySeconds > 0.0f)
        {
            ++result_.perfectGuards[i];
            tank.parryFlashSeconds = kParryFlashSeconds;
            tank.guardFlashSeconds = kGuardFlashSeconds;
            effects_.SpawnHitParticles(bullet.pos, 3, 6);

            const Vec2f away = bullet.pos - tank.pos;
            const float distance = static_cast<float>(away.Length());
            const float safeDistance = kTankRadiusPx + kBulletRadiusPx + 1.0f;
            if (distance > 1e-4f && distance < safeDistance)
                bullet.pos = tank.pos + away * (safeDistance / distance);
            bullet.velocity = Vec2f(-bullet.velocity.x, -bullet.velocity.y);
            bullet.bounced = true;
            ++bullet.bounces;
            if (bullet.bounces > settings_.maxBounces)
                bullet.alive = false;
        }
        else
        {
            ++result_.guardBlocks[i];
            tank.guardFlashSeconds = kGuardFlashSeconds;
            effects_.SpawnHitParticles(bullet.pos, 3, 5);
            bullet.alive = false;
            DamageTank(i, bullet.owner, kBulletDamage / 2);
        }
        return;
    }

    for (int i = 0; i < 2; ++i)
    {
        Tank& tank = tanks_[static_cast<std::size_t>(i)];
        if (tank.destroyed)
            continue;
        if (!BulletCanHurtTank(bullet.owner, bullet.bounced, i))
            continue;
        if (!CirclesIntersect(bullet.pos, kBulletRadiusPx, tank.pos, kTankRadiusPx))
            continue;

        bullet.alive = false;
        effects_.SpawnHitParticles(bullet.pos, ColorForOwner(bullet.owner), 8);
        DamageTank(i, bullet.owner, kBulletDamage);
        break;
    }
}

// 命中次数归原发射者，包括反弹后的自伤。生命归零时停止移动，爆炸只触发一次。
void Game::DamageTank(int index, int owner, int damage)
{
    Tank& tank = tanks_[static_cast<std::size_t>(index)];
    if (tank.destroyed || damage <= 0)
        return;

    tank.hp = std::max(0, tank.hp - damage);
    tank.hitFlashSeconds = kHitFlashSeconds;
    result_.hits[ClampValue(owner, 0, 1)]++;

    if (tank.hp == 0)
    {
        tank.destroyed = true;
        tank.moving = false;
        effects_.SpawnExplosion(tank.pos, ColorForOwner(index));
    }
}

} // 命名空间 tw
