#pragma once

// 棋盘左上角为原点，横轴向右、纵轴向下，距离以像素计。
// 对局时间用秒，配置文件中的时长用毫秒，防御概率用百分数。
namespace tw {

// 棋盘尺寸由行列数和单格边长推导，窗口还要为顶部状态栏和底部操作提示留出空间。
constexpr int kCols = 35;
constexpr int kRows = 24;
constexpr int kMinWallGap = 2;
constexpr int kCell = 31;
constexpr int kBoardWidth = kCols * kCell;
constexpr int kBoardHeight = kRows * kCell;

constexpr int kWindowWidth = 1300;
constexpr int kWindowHeight = 884;
constexpr int kBoardX = (kWindowWidth - kBoardWidth) / 2;
constexpr int kBoardY = 82;
constexpr int kHudHeight = 78;
constexpr int kFooterY = kBoardY + kBoardHeight + 20;

// 菜单、设置与覆盖层共用逻辑画布。绘制时按比例放大，鼠标命中检测时按相同比例还原。
constexpr int kUiWidth = 1000;
constexpr int kUiHeight = 680;
constexpr float kUiScale = static_cast<float>(kWindowWidth) / static_cast<float>(kUiWidth);
static_assert(kWindowWidth > 0 && kWindowHeight > 0 && kUiWidth > 0 && kUiHeight > 0);
static_assert(kWindowWidth * kUiHeight == kWindowHeight * kUiWidth,
              "Window and UI canvas must share the same aspect ratio");

static_assert(kCell > 0 && kRows > 0 && kCols > 0 && kMinWallGap > 0);
static_assert(kBoardWidth <= kWindowWidth && kBoardY >= kHudHeight && kFooterY < kWindowHeight,
              "Board, HUD and footer must fit inside the client area");

struct SettingRange
{
    int minimum;
    int initial;
    int maximum;
    int step;

    constexpr bool Valid() const
    {
        return minimum <= initial && initial <= maximum && step > 0 &&
               (initial - minimum) % step == 0 && (maximum - minimum) % step == 0;
    }

    constexpr int Clamp(int value) const
    {
        return value < minimum ? minimum : (value > maximum ? maximum : value);
    }
};

// 步长只约束设置按钮。旧配置在合法范围内可以保留介于两个档位之间的值。
constexpr SettingRange kHealth       {20, 100, 300, 10};
constexpr SettingRange kFireMs       {100, 250, 1500, 50};
constexpr SettingRange kBounces      {0, 28, 50, 1};
constexpr SettingRange kParryMs      {50, 200, 500, 50};
constexpr SettingRange kGuardPercent {0, 70, 100, 5};
constexpr SettingRange kParryPercent {0, 20, 100, 5};

static_assert(kHealth.Valid() && kHealth.minimum > 0, "Invalid health settings");
static_assert(kFireMs.Valid() && kFireMs.minimum > 0, "Invalid firing interval");
static_assert(kBounces.Valid() && kBounces.minimum >= 0, "Invalid bounce budget");
static_assert(kParryMs.Valid() && kParryMs.minimum > 0, "Invalid parry window");
static_assert(kGuardPercent.Valid() && kParryPercent.Valid() &&
              kGuardPercent.minimum == 0 && kGuardPercent.maximum == 100 &&
              kParryPercent.minimum == 0 && kParryPercent.maximum == 100,
              "AI decisions use one roll in [0, 100)");

constexpr float SecondsFromMs(int ms) { return static_cast<float>(ms) / 1000.0f; }

constexpr int kSimulationHz = 60;
static_assert(kSimulationHz > 0, "Simulation frequency must be positive");
constexpr double kTickSeconds = 1.0 / kSimulationHz;
constexpr float kMaxFrameSeconds = 0.05f;
static_assert(kMaxFrameSeconds >= kTickSeconds);

constexpr float kTankRadiusPx = 10.0f;
constexpr float kTankGraphicScale = 0.95f;
constexpr float kPlayerSpeedPxPerS = 160.0f;
constexpr float kBotSpeedPxPerS = 118.0f;
constexpr float kTurnMoveHoldSeconds = 0.20f;
constexpr int kMinSpawnDistanceCells = 12;
static_assert(kTankRadiusPx > 0.0f && 2.0f * kTankRadiusPx < kCell, "Tank must fit in a cell");
static_assert(kPlayerSpeedPxPerS > 0.0f && kBotSpeedPxPerS > 0.0f && kTurnMoveHoldSeconds >= 0.0f);

constexpr float kBulletRadiusPx = 4.5f;
constexpr float kBulletSpeedPxPerS = 360.0f;
constexpr float kFireSpawnOffsetPx = 12.0f;
constexpr float kBulletLifeSeconds = 14.0f;
constexpr int kMaxBullets = 64;
constexpr int kBulletDamage = 10;
constexpr float kGuardZoneCells = 0.2f;
constexpr float kGuardDepthPx = kCell * kGuardZoneCells;
constexpr float kCollisionStepPx = 2.5f;
static_assert(kBulletRadiusPx > 0.0f && 2.0f * kBulletRadiusPx < kCell, "Bullet must fit in a cell");
static_assert(kBulletSpeedPxPerS > 0.0f && kMaxBullets > 0 && kBulletLifeSeconds > 0.0f);
static_assert(kBulletDamage > 0 && kBulletDamage % 2 == 0, "A block must halve integer damage exactly");
static_assert(kCollisionStepPx > 0.0f && kCollisionStepPx <= kBulletRadiusPx,
              "Collision loop needs a positive step no larger than a bullet radius");

// 每个逻辑步里坦克先走一步，子弹再按小步向前检测。
// 迎面靠近时，两者合计的步长不能大于防御带厚度，防止子弹直接跨过去没触发护盾。
constexpr float kMaxTankSpeedPxPerS =
    kPlayerSpeedPxPerS > kBotSpeedPxPerS ? kPlayerSpeedPxPerS : kBotSpeedPxPerS;
static_assert(kCollisionStepPx + kMaxTankSpeedPxPerS * kTickSeconds <= kGuardDepthPx,
              "A head-on approach can skip the guard band");

constexpr float kAiFirstShotSeconds = 0.75f;
constexpr float kAiReactionSeconds = 0.38f;
constexpr float kAiNormalGuardLeadSeconds = 0.80f;
constexpr float kAiPerfectGuardLeadFactor = 0.85f;
constexpr float kAiThreatHorizonSeconds = 2.0f;
static_assert(kAiPerfectGuardLeadFactor > 0.0f && kAiPerfectGuardLeadFactor <= 1.0f);
static_assert(kAiThreatHorizonSeconds >= kAiNormalGuardLeadSeconds && kAiNormalGuardLeadSeconds >= 0.0f);

constexpr float kHitFlashSeconds = 0.18f;
constexpr float kMuzzleFlashSeconds = 0.09f;
constexpr float kGuardFlashSeconds = 0.24f;
constexpr float kParryFlashSeconds = 0.35f;
constexpr int kMaxParticles = 700;
static_assert(kHitFlashSeconds > 0.0f && kMuzzleFlashSeconds > 0.0f &&
              kGuardFlashSeconds > 0.0f && kParryFlashSeconds > 0.0f && kMaxParticles > 0);

} // 命名空间 tw
