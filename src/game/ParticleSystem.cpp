#include "ParticleSystem.h"

#include <algorithm>
#include <cmath>

namespace tw {

void ParticleSystem::Reset(unsigned seed)
{
    particles_.clear();
    effectRng_.seed(seed ^ 0xA5A5A5A5u);
}

// 粒子按剩余寿命淡出。超出容量时先移除最早产生的粒子，优先保留最新命中的反馈。
void ParticleSystem::Update(float dtSeconds)
{
    for (Particle& particle : particles_)
    {
        particle.lifeSeconds -= dtSeconds;
        particle.pos += particle.velocity * dtSeconds;
        const float damping = std::max(0.0f, 1.0f - 2.2f * dtSeconds);
        particle.velocity *= damping;
    }

    particles_.erase(std::remove_if(particles_.begin(), particles_.end(),
                                    [](const Particle& particle) { return particle.lifeSeconds <= 0.0f; }),
                     particles_.end());

    if (particles_.size() > kMaxParticles)
        particles_.erase(particles_.begin(), particles_.begin() + (particles_.size() - kMaxParticles));
}

void ParticleSystem::SpawnHitParticles(const Vec2f& pos, int color, int count)
{
    std::uniform_real_distribution<float> angle(0.0f, 6.2831853f);
    std::uniform_real_distribution<float> speedPxPerS(45.0f, 150.0f);
    std::uniform_real_distribution<float> lifeSeconds(0.18f, 0.42f);
    std::uniform_real_distribution<float> size(1.2f, 2.8f);

    for (int i = 0; i < count; ++i)
    {
        const float radians = angle(effectRng_);
        const float magnitude = speedPxPerS(effectRng_);
        Particle particle;
        particle.pos = pos;
        particle.velocity = Vec2f(std::cos(radians) * magnitude, std::sin(radians) * magnitude);
        particle.maxLifeSeconds = lifeSeconds(effectRng_);
        particle.lifeSeconds = particle.maxLifeSeconds;
        particle.size = size(effectRng_);
        particle.color = (i % 3 == 0) ? 3 : color;
        particles_.push_back(particle);
    }
}

void ParticleSystem::SpawnExplosion(const Vec2f& pos, int color)
{
    std::uniform_real_distribution<float> angle(0.0f, 6.2831853f);
    std::uniform_real_distribution<float> speedPxPerS(70.0f, 300.0f);
    std::uniform_real_distribution<float> lifeSeconds(0.35f, 1.0f);
    std::uniform_real_distribution<float> size(2.0f, 5.5f);

    for (int i = 0; i < 34; ++i)
    {
        const float radians = angle(effectRng_);
        const float magnitude = speedPxPerS(effectRng_);
        Particle particle;
        particle.pos = pos;
        particle.velocity = Vec2f(std::cos(radians) * magnitude, std::sin(radians) * magnitude);
        particle.maxLifeSeconds = lifeSeconds(effectRng_);
        particle.lifeSeconds = particle.maxLifeSeconds;
        particle.size = size(effectRng_);
        particle.color = (i % 5 == 0) ? 3 : ((i % 3 == 0) ? 4 : color);
        particles_.push_back(particle);
    }

    for (int i = 0; i < 12; ++i)
    {
        const float radians = angle(effectRng_);
        const float magnitude = speedPxPerS(effectRng_) * 0.18f;
        Particle smoke;
        smoke.pos = pos;
        smoke.velocity = Vec2f(std::cos(radians) * magnitude, std::sin(radians) * magnitude - 18.0f);
        smoke.maxLifeSeconds = 0.9f;
        smoke.lifeSeconds = smoke.maxLifeSeconds;
        smoke.size = 9.0f;
        smoke.color = 4;
        particles_.push_back(smoke);
    }
}

} // 命名空间 tw
