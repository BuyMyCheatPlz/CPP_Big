#pragma once

#include <random>
#include <vector>

#include "world/Collision.h"
#include "common/GameTypes.h"
#include "world/Maze.h"
#include "ParticleSystem.h"

namespace tw {

// 位置相对棋盘左上角，用像素表示，速度向量的单位为像素每秒。
struct Tank
{
    int id = 0;
    Vec2f pos;
    Cell cell;
    Cell targetCell;
    bool moving = false;
    bool isBot = false;
    Direction dir = Direction::Up;
    int hp = kHealth.initial;
    int maxHp = kHealth.initial;
    float fireCooldownSeconds = 0.0f;
    float hitFlashSeconds = 0.0f;
    float muzzleFlashSeconds = 0.0f;
    bool guarding = false;
    float guardParrySeconds = 0.0f;
    float guardFlashSeconds = 0.0f;
    float parryFlashSeconds = 0.0f;
    int aiThreatBulletId = -1;
    int aiGuardMode = 0; // 0 忽略，1 普通防御，2 精准防御
    bool destroyed = false;
    float speedPxPerS = kPlayerSpeedPxPerS;
};

struct Bullet
{
    int id = 0;
    Vec2f pos;
    Vec2f velocity;
    int owner = 0;
    float ageSeconds = 0.0f;
    int bounces = 0;
    bool bounced = false;
    bool alive = true;
    // 把决策保存在子弹上，短暂丢失目标或反弹后重新锁定时仍沿用首次结果。
    int aiGuardMode = -1; // −1 表示电脑尚未锁定过这颗子弹
};

// 窗口、自动测试和离线截图共用同一套对局规则。渲染器通过只读接口访问状态。
class Game
{
public:
    // 开局校验并保存设置副本，之后修改菜单只影响下一局。
    void Start(GameMode mode, const Settings& settings, unsigned seed = 0);
    void Update(const InputState& input, float dtSeconds);

    bool Finished() const { return result_.finished; }
    const GameResult& Result() const { return result_; }
    GameMode Mode() const { return mode_; }
    const Maze& GetMaze() const { return maze_; }
    const Tank& GetTank(int index) const { return tanks_[static_cast<std::size_t>(index)]; }
    const std::vector<Bullet>& GetBullets() const { return bullets_; }
    const std::vector<Particle>& GetParticles() const { return effects_.All(); }
    const std::vector<Cell>& AiPath() const { return aiPath_; }
    float Elapsed() const { return elapsedSeconds_; }
    unsigned Seed() const { return seed_; }

private:
    void Step(const InputState& input);
    void UpdateTimers(float dtSeconds);
    void AdvanceTanks(float dtSeconds);
    void UpdateTankInput(int index, const InputState& input, float dtSeconds);
    void UpdateGuard(int index, bool held, bool allowPerfect, float dtSeconds);
    void UpdateAi();
    void RecomputeAiPath();
    void UpdateAiGuard();
    Bullet* FindAiThreat(float& timeToGuardSeconds);
    bool BulletHitsGuardZone(const Tank& tank, const Bullet& bullet) const;
    void TryStartStep(int index, Direction direction);
    bool TryFire(int index);
    bool CellBlockedByOther(int index, const Cell& cell) const;
    void UpdateBullets(float dtSeconds);
    void DamageTank(int index, int owner, int damage);
    void ResolveContact(Bullet& bullet);
    void FinishIfNeeded();

    Maze maze_;
    std::vector<Tank> tanks_;
    std::vector<Bullet> bullets_;
    ParticleSystem effects_;
    std::vector<Cell> aiPath_;
    std::mt19937 aiRng_;
    GameMode mode_ = GameMode::Ai;
    Settings settings_;
    GameResult result_;
    unsigned seed_ = 0;
    unsigned nextBulletId_ = 1;
    double pendingSeconds_ = 0.0;
    float elapsedSeconds_ = 0.0f;
    float aiFireDelaySeconds_ = kAiFirstShotSeconds;
    bool aiGuardHeld_ = false;
    bool aiGuardSuppressPerfect_ = false;
    float directionHoldSeconds_[2][kDirectionCount] = {};
    bool directionTurn_[2][kDirectionCount] = {};
};

} // 命名空间 tw
