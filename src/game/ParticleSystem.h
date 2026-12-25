#pragma once

#include <random>
#include <vector>

#include "common/GameProfile.h"
#include "common/TemplateUtils.h"

namespace tw {

struct Particle
{
    Vec2f pos;
    Vec2f velocity;
    float lifeSeconds = 0.3f;
    float maxLifeSeconds = 0.3f;
    float size = 2.0f;
    int color = 3; // 0 玩家一，1 玩家二，2 电脑，3 白光，4 烟雾
};

// 特效独享随机数序列，修改粒子数量不会改变电脑的防御决策。
class ParticleSystem
{
public:
    void Reset(unsigned seed);
    void Update(float dtSeconds);
    void SpawnHitParticles(const Vec2f& pos, int color, int count);
    void SpawnExplosion(const Vec2f& pos, int color);
    const std::vector<Particle>& All() const { return particles_; }

private:
    std::vector<Particle> particles_;
    std::mt19937 effectRng_;
};

} // 命名空间 tw
