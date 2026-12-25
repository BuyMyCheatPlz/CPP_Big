#include "Renderer.h"

#include <algorithm>
#include <cmath>
#include <cwchar>

#include "RenderDrawing.h"

namespace tw {

using namespace Gdiplus;
using namespace drawing;

// 同一局的地形保持不变，只在缓存失效或地图种子变化时重新绘制墙体和地面。
void Renderer::EnsureMazeCache(const Game& game)
{
    if (mazeCache_ && !mazeDirty_ && cachedSeed_ == game.Seed())
        return;

    mazeCache_.reset(new Bitmap(kBoardWidth, kBoardHeight, PixelFormat32bppPARGB));
    Graphics cache(mazeCache_.get());
    cache.SetSmoothingMode(SmoothingModeAntiAlias);
    cache.SetPixelOffsetMode(PixelOffsetModeHighQuality);
    cache.SetInterpolationMode(InterpolationModeNearestNeighbor);
    RenderMazeBase(cache, game.GetMaze());
    cachedSeed_ = game.Seed();
    mazeDirty_ = false;
}

void Renderer::RenderMazeBase(Graphics& g, const Maze& maze) const
{
    const RectF board(0.0f, 0.0f, static_cast<float>(kBoardWidth), static_cast<float>(kBoardHeight));
    FillVerticalGradient(g, board, Rgb(15, 27, 44), Rgb(8, 15, 27));

    // 浅色网格标出坦克逐格移动的范围。
    Pen floorGrid(Rgb(60, 93, 130, 42), 1.0f);
    for (int x = 1; x < kCols; ++x)
        g.DrawLine(&floorGrid, static_cast<float>(x * kCell), 0.0f, static_cast<float>(x * kCell), static_cast<float>(kBoardHeight));
    for (int y = 1; y < kRows; ++y)
        g.DrawLine(&floorGrid, 0.0f, static_cast<float>(y * kCell), static_cast<float>(kBoardWidth), static_cast<float>(y * kCell));

    // 用格坐标计算固定纹理，重建缓存时地面斑点不会跳动。
    for (int y = 0; y < kRows; ++y)
    {
        for (int x = 0; x < kCols; ++x)
        {
            const unsigned hash = static_cast<unsigned>((x * 73856093u) ^ (y * 19349663u) ^ (maze.Seed() * 83492791u));
            if ((hash % 7u) == 0)
            {
                SolidBrush speck(Rgb(214, 231, 255, 24 + static_cast<int>(hash % 22u)));
                const float px = x * kCell + static_cast<float>(hash % 25u) + 2.0f;
                const float py = y * kCell + static_cast<float>((hash / 7u) % 25u) + 2.0f;
                g.FillEllipse(&speck, px, py, 1.4f, 1.4f);
            }
        }
    }

    // 墙体通过逐格色差和倒角表现厚度，无需读取外部贴图。
    for (int y = 0; y < kRows; ++y)
    {
        for (int x = 0; x < kCols; ++x)
        {
            if (!maze.IsWall(x, y))
                continue;
            const unsigned hash = static_cast<unsigned>((x * 92837111u) ^ (y * 689287499u) ^ (maze.Seed() * 283923481u));
            const int variation = static_cast<int>(hash % 11u) - 5;
            const float left = static_cast<float>(x * kCell);
            const float top = static_cast<float>(y * kCell);
            const RectF tile(left + 1, top + 1, kCell - 2, kCell - 2);
            const RectF face(left + 1, top + 1, tile.Width, tile.Height - 4);
            const Color steel = Rgb(48 + variation, 69 + variation, 94 + variation);
            FillRoundedRect(g, tile, 4, Rgb(24, 37, 58));
            FillRoundedRect(g, face, 4, steel);
            StrokeRoundedRect(g, face, 4, Rgb(106, 139, 173, 110), 1);
            // 只提亮露在走廊一侧的上沿，减少连续墙面上的重复高光。
            if (y > 0 && !maze.IsWall(x, y - 1))
            {
                Pen rim(Rgb(134, 169, 202, 171), 1.5f);
                g.DrawLine(&rim, left + 4, top + 2, left + kCell - 4, top + 2);
            }
            Pen notch(Rgb(25, 41, 64, 132), 2);
            g.DrawLine(&notch, left + 7, top + 20, left + 12, top + 20);
        }
    }

    // 在棋盘左右边缘叠加暗角。
    LinearGradientBrush vignette(RectF(0.0f, 0.0f, 90.0f, static_cast<float>(kBoardHeight)),
                                 Rgb(0, 0, 0, 60), Rgb(0, 0, 0, 0), LinearGradientModeHorizontal);
    g.FillRectangle(&vignette, 0.0f, 0.0f, 90.0f, static_cast<float>(kBoardHeight));
    LinearGradientBrush vignetteRight(RectF(static_cast<float>(kBoardWidth - 90), 0.0f, 90.0f, static_cast<float>(kBoardHeight)),
                                      Rgb(0, 0, 0, 0), Rgb(0, 0, 0, 60), LinearGradientModeHorizontal);
    g.FillRectangle(&vignetteRight, static_cast<float>(kBoardWidth - 90), 0.0f, 90.0f, static_cast<float>(kBoardHeight));
}

// 动态对象裁剪在棋盘内。恢复裁剪区域后再绘制顶部状态和底部操作提示。
void Renderer::DrawGame(Graphics& g, const RenderState& state, const Settings& settings, const Game& game)
{
    const float boardX = static_cast<float>(kBoardX);
    const float boardY = static_cast<float>(kBoardY);

    DrawBackdrop(g, state.animationSeconds, false);

    EnsureMazeCache(game);

    // 阴影先于棋盘缓存绘制，避免遮住地形。
    FillRoundedRect(g, RectF(boardX - 6.0f, boardY - 5.0f, kBoardWidth + 12.0f, kBoardHeight + 12.0f),
                    6.0f, Rgb(0, 0, 0, 100));
    g.DrawImage(mazeCache_.get(), static_cast<int>(boardX), static_cast<int>(boardY),
                kBoardWidth, kBoardHeight);

    DrawBoardFrame(g, state);

    const GraphicsState clipState = g.Save();
    g.SetClip(RectF(boardX, boardY, static_cast<float>(kBoardWidth), static_cast<float>(kBoardHeight)));
    DrawAiPath(g, settings, game, state);
    DrawBullets(g, game);
    DrawTanks(g, game, state.animationSeconds);
    DrawParticles(g, game);
    g.Restore(clipState);

    DrawHud(g, state, game);
    DrawFooter(g, settings, game);
}

void Renderer::DrawBoardFrame(Graphics& g, const RenderState& state)
{
    const float x = static_cast<float>(kBoardX);
    const float y = static_cast<float>(kBoardY);

    StrokeRoundedRect(g, RectF(x - 5.0f, y - 5.0f, static_cast<float>(kBoardWidth) + 10.0f,
                               static_cast<float>(kBoardHeight) + 10.0f), 6.0f, Rgb(71, 103, 142, 220), 1.4f);

    // 暂停时切换边角标记颜色，保留棋盘位置参照。
    const float arm = 30.0f;
    const Color bracket = state.screen == Screen::Paused ? Rgb(255, 184, 77) : Rgb(66, 221, 255);
    Pen pen(bracket, 2.4f);
    const float left = x - 5.0f;
    const float top = y - 5.0f;
    const float right = x + kBoardWidth + 5.0f;
    const float bottom = y + kBoardHeight + 5.0f;
    g.DrawLine(&pen, left, top, left + arm, top);
    g.DrawLine(&pen, left, top, left, top + arm);
    g.DrawLine(&pen, right, top, right - arm, top);
    g.DrawLine(&pen, right, top, right, top + arm);
    g.DrawLine(&pen, left, bottom, left + arm, bottom);
    g.DrawLine(&pen, left, bottom, left, bottom - arm);
    g.DrawLine(&pen, right, bottom, right - arm, bottom);
    g.DrawLine(&pen, right, bottom, right, bottom - arm);

    // 分隔顶部状态栏与战场。
    Pen line(Rgb(42, 64, 94, 180), 1.0f);
    g.DrawLine(&line, 0.0f, 77.0f, static_cast<float>(kWindowWidth), 77.0f);
}

void Renderer::DrawAiPath(Graphics& g, const Settings& settings, const Game& game, const RenderState& state)
{
    if (!settings.showAiPath || game.Mode() != GameMode::Ai || game.AiPath().size() < 2)
        return;

    const std::vector<Cell>& path = game.AiPath();
    Pen pathPen(Rgb(71, 218, 255, 160), 2.4f);
    pathPen.SetDashStyle(DashStyleDash);

    for (std::size_t i = 1; i < path.size(); ++i)
    {
        const Vec2f a = CellCenter(path[i - 1]);
        const Vec2f b = CellCenter(path[i]);
        g.DrawLine(&pathPen, kBoardX + a.x, kBoardY + a.y, kBoardX + b.x, kBoardY + b.y);
    }
    SolidBrush dot(Rgb(105, 229, 255, 180));
    for (const Cell& cell : path)
    {
        const Vec2f center = CellCenter(cell);
        g.FillEllipse(&dot, kBoardX + center.x - 2.8f, kBoardY + center.y - 2.8f, 5.6f, 5.6f);
    }
    (void)state;
}

void Renderer::DrawBullets(Graphics& g, const Game& game)
{
    for (const Bullet& bullet : game.GetBullets())
    {
        const Tank& owner = game.GetTank(bullet.owner);
        const TankPalette palette = PaletteFor(bullet.owner, game);
        const Color color = palette.trim;
        const float x = kBoardX + bullet.pos.x;
        const float y = kBoardY + bullet.pos.y;

        const Vec2f normalized = bullet.velocity.Normalized();
        const float trail = 15.0f;
        Pen trailPen(WithAlpha(color, 100), 3.0f);
        g.DrawLine(&trailPen, x - normalized.x * trail, y - normalized.y * trail, x, y);
        Pen trailCore(WithAlpha(color, 170), 1.0f);
        g.DrawLine(&trailCore, x - normalized.x * 8.0f, y - normalized.y * 8.0f, x, y);
        DrawBulletGlow(g, x, y, color);
        (void)owner;
    }
}

void Renderer::DrawParticles(Graphics& g, const Game& game)
{
    for (const Particle& particle : game.GetParticles())
    {
        const float ratio = ClampValue(particle.lifeSeconds / std::max(0.001f, particle.maxLifeSeconds), 0.0f, 1.0f);
        const float x = kBoardX + particle.pos.x;
        const float y = kBoardY + particle.pos.y;
        const float size = particle.size * (particle.color == 4 ? (1.7f - ratio * 0.7f) : (0.55f + ratio * 0.65f));
        Color color;
        switch (particle.color)
        {
        case 0: color = PlayerOnePalette().trim; break;
        case 1: color = PlayerTwoPalette().trim; break;
        case 2: color = BotPalette().trim; break;
        case 4: color = Rgb(120, 132, 150); break;
        default: color = Rgb(255, 250, 235); break;
        }
        const int alpha = particle.color == 4 ? static_cast<int>(95.0f * ratio)
                                              : static_cast<int>(235.0f * ratio);
        SolidBrush brush(WithAlpha(color, alpha));
        g.FillEllipse(&brush, x - size, y - size, size * 2.0f, size * 2.0f);
    }
}

void Renderer::DrawTankShape(Graphics& g, float centerX, float centerY, float angle,
                             const TankPalette& palette, bool destroyed, float hitFlashSeconds, float muzzleFlashSeconds,
                             float scale, bool detailed)
{
    const GraphicsState state = g.Save();
    g.TranslateTransform(centerX, centerY);
    g.RotateTransform(angle);
    g.ScaleTransform(scale, scale);

    const Color trackColor = destroyed ? Rgb(30, 34, 42) : palette.track;
    FillRoundedRect(g, RectF(-14.0f, -15.0f, 7.0f, 30.0f), 3.0f, trackColor);
    FillRoundedRect(g, RectF(7.0f, -15.0f, 7.0f, 30.0f), 3.0f, trackColor);

    Pen tread(destroyed ? Rgb(62, 68, 78) : WithAlpha(palette.trim, 75), 1.1f);
    for (float y = -12.0f; y <= 12.0f; y += 5.2f)
    {
        g.DrawLine(&tread, -13.2f, y, -7.8f, y);
        g.DrawLine(&tread, 7.8f, y, 13.2f, y);
    }

    const PointF hullPoints[8] = {
        PointF(-9.0f, -14.0f), PointF(9.0f, -14.0f), PointF(11.0f, -8.0f), PointF(11.0f, 10.0f),
        PointF(7.0f, 14.0f), PointF(-7.0f, 14.0f), PointF(-11.0f, 10.0f), PointF(-11.0f, -8.0f)
    };
    GraphicsPath hull;
    hull.AddPolygon(hullPoints, 8);
    const Color body = destroyed ? Rgb(45, 48, 56) : palette.body;
    const Color darkBody = destroyed ? Rgb(19, 21, 27) : palette.bodyDark;
    LinearGradientBrush hullFill(PointF(-10.0f, -14.0f), PointF(11.0f, 14.0f), body, darkBody);
    g.FillPath(&hullFill, &hull);
    Pen hullEdge(destroyed ? Rgb(95, 91, 86, 160) : WithAlpha(palette.trim, 210), destroyed ? 1.0f : 1.4f);
    g.DrawPath(&hullEdge, &hull);

    if (!destroyed)
    {
        Pen detail(WithAlpha(palette.trim, 80), 1.0f);
        g.DrawLine(&detail, -7.0f, 7.0f, 7.0f, 7.0f);
        g.DrawLine(&detail, -8.0f, -10.0f, 8.0f, -10.0f);
        SolidBrush panel(Rgb(255, 255, 255, 14));
        g.FillEllipse(&panel, -6.0f, -6.0f, 12.0f, 12.0f);
    }

    if (!destroyed)
    {
        // 炮管和炮塔使用车体局部坐标，随朝向一起旋转。
        FillRoundedRect(g, RectF(-2.2f, -24.0f, 4.4f, 17.0f), 1.8f, palette.bodyDark);
        StrokeRoundedRect(g, RectF(-2.2f, -24.0f, 4.4f, 17.0f), 1.8f, WithAlpha(palette.trim, 110), 0.8f);
        FillRoundedRect(g, RectF(-3.6f, -25.3f, 7.2f, 3.0f), 1.2f, palette.body);
        StrokeRoundedRect(g, RectF(-3.6f, -25.3f, 7.2f, 3.0f), 1.2f, WithAlpha(palette.trim, 150), 0.7f);

        LinearGradientBrush turretFill(PointF(-8.0f, -8.0f), PointF(8.0f, 8.0f), body, darkBody);
        g.FillEllipse(&turretFill, -8.0f, -8.0f, 16.0f, 16.0f);
        Pen turretEdge(WithAlpha(palette.trim, 225), 1.3f);
        g.DrawEllipse(&turretEdge, -8.0f, -8.0f, 16.0f, 16.0f);
        SolidBrush hatch(Rgb(255, 255, 255, 40));
        g.FillEllipse(&hatch, -3.4f, -3.4f, 6.8f, 6.8f);
        Pen hatchLine(WithAlpha(palette.trim, 120), 1.0f);
        g.DrawEllipse(&hatchLine, -3.4f, -3.4f, 6.8f, 6.8f);

        // 同时使用队徽和配色区分阵营，便于颜色相近时辨认。
        if (detailed)
        {
            Pen emblem(WithAlpha(palette.trim, 210), 1.3f);
            const bool bot = palette.trim.GetR() > 240 && palette.trim.GetG() < 150 && palette.trim.GetB() < 140;
            if (bot)
            {
                g.DrawLine(&emblem, -4.0f, 1.5f, 0.0f, -2.2f);
                g.DrawLine(&emblem, 0.0f, -2.2f, 4.0f, 1.5f);
            }
            else if (palette.trim.GetG() > 200)
            {
                g.DrawLine(&emblem, -4.0f, 1.0f, 4.0f, 1.0f);
                g.DrawLine(&emblem, 0.0f, -3.0f, 0.0f, 5.0f);
            }
            else
            {
                g.DrawLine(&emblem, -4.0f, -1.0f, 4.0f, 3.0f);
                g.DrawLine(&emblem, -4.0f, 3.0f, 4.0f, -1.0f);
            }
        }
    }
    else
    {
        // 击毁后用破损的炮塔座和裂纹标记残骸。
        Pen burnEdge(Rgb(112, 100, 94, 160), 1.4f);
        g.DrawEllipse(&burnEdge, -6.0f, -6.0f, 12.0f, 12.0f);
        Pen crack(Rgb(12, 13, 17, 200), 1.4f);
        g.DrawLine(&crack, -8.0f, -9.0f, -2.0f, -2.0f);
        g.DrawLine(&crack, -2.0f, -2.0f, 3.0f, -6.0f);
        g.DrawLine(&crack, 2.0f, 3.0f, 8.0f, 8.0f);
        SolidBrush soot(Rgb(10, 11, 15, 130));
        g.FillEllipse(&soot, -4.0f, -4.0f, 9.0f, 9.0f);
    }

    if (hitFlashSeconds > 0.0f && !destroyed)
    {
        const int alpha = static_cast<int>(ClampValue(hitFlashSeconds / 0.18f, 0.0f, 1.0f) * 170.0f);
        SolidBrush flash(Rgb(255, 255, 255, alpha));
        g.FillEllipse(&flash, -12.0f, -12.0f, 24.0f, 24.0f);
    }

    if (muzzleFlashSeconds > 0.0f && !destroyed)
    {
        const float alphaFactor = ClampValue(muzzleFlashSeconds / 0.09f, 0.0f, 1.0f);
        SolidBrush flash(Rgb(255, 238, 164, static_cast<int>(220.0f * alphaFactor)));
        g.FillEllipse(&flash, -6.0f, -31.0f, 12.0f, 14.0f);
        Pen spike(Rgb(255, 249, 208, static_cast<int>(230.0f * alphaFactor)), 1.8f);
        g.DrawLine(&spike, 0.0f, -26.0f, 0.0f, -36.0f);
        g.DrawLine(&spike, 0.0f, -27.0f, -8.0f, -33.0f);
        g.DrawLine(&spike, 0.0f, -27.0f, 8.0f, -33.0f);
    }

    g.Restore(state);
}

// 盾弧半径与防御带外缘共用参数。呼吸和扩散动画只改变显示，不扩大实际判定范围。
void Renderer::DrawGuardShield(Graphics& g, const Tank& tank, const TankPalette& palette, double animationSeconds)
{
    if (tank.destroyed || (!tank.guarding && tank.guardFlashSeconds <= 0.0f && tank.parryFlashSeconds <= 0.0f))
        return;

    const float x = kBoardX + tank.pos.x;
    const float y = kBoardY + tank.pos.y;
    const GraphicsState saved = g.Save();
    g.TranslateTransform(x, y);
    g.RotateTransform(DirectionAngleDeg(tank.dir));

    const float pulse = 0.5f + 0.5f * std::sin(static_cast<float>(animationSeconds) * 8.0f);
    const float shieldRadius = kTankRadiusPx + kGuardDepthPx;
    if (tank.guarding)
    {
        int alpha = 135 + static_cast<int>(pulse * 55.0f);
        float width = 3.6f;
        if (tank.guardFlashSeconds > 0.0f)
        {
            alpha = 235;
            width = 5.6f;
        }
        Pen halo(WithAlpha(palette.trim, alpha / 4), width + 6.0f);
        g.DrawArc(&halo, -shieldRadius, -shieldRadius, shieldRadius * 2.0f, shieldRadius * 2.0f, 210.0f, 120.0f);
        Pen outer(WithAlpha(palette.trim, alpha), width);
        g.DrawArc(&outer, -shieldRadius, -shieldRadius, shieldRadius * 2.0f, shieldRadius * 2.0f, 210.0f, 120.0f);
        Pen inner(WithAlpha(palette.trim, alpha / 2), 1.3f);
        g.DrawArc(&inner, -shieldRadius + 4.0f, -shieldRadius + 4.0f,
                  (shieldRadius - 4.0f) * 2.0f, (shieldRadius - 4.0f) * 2.0f, 218.0f, 104.0f);
    }

    if (tank.parryFlashSeconds > 0.0f)
    {
        const float fade = ClampValue(tank.parryFlashSeconds / kParryFlashSeconds, 0.0f, 1.0f);
        const float large = shieldRadius + (1.0f - fade) * 20.0f;
        Pen ring(WithAlpha(Rgb(238, 252, 255), static_cast<int>(210.0f * fade)), 2.4f);
        g.DrawEllipse(&ring, -large, -large, large * 2.0f, large * 2.0f);
        Pen innerRing(WithAlpha(palette.trim, static_cast<int>(180.0f * fade)), 1.4f);
        g.DrawEllipse(&innerRing, -large + 5.0f, -large + 5.0f,
                      (large - 5.0f) * 2.0f, (large - 5.0f) * 2.0f);

        const int rays = 16;
        for (int i = 0; i < rays; ++i)
        {
            const float angle = static_cast<float>(i) * 6.2831853f / static_cast<float>(rays);
            const float inner = shieldRadius + 2.0f;
            const float outer = inner + 6.0f + 11.0f * (1.0f - fade);
            const float c = std::cos(angle);
            const float s = std::sin(angle);
            Pen ray(WithAlpha(Rgb(255, 250, 224), static_cast<int>(190.0f * fade)), 1.6f);
            g.DrawLine(&ray, c * inner, s * inner, c * outer, s * outer);
        }
    }

    g.Restore(saved);
}

void Renderer::DrawTanks(Graphics& g, const Game& game, double animationSeconds)
{
    for (int i = 0; i < 2; ++i)
    {
        const Tank& tank = game.GetTank(i);
        const TankPalette palette = PaletteFor(i, game);
        const float x = kBoardX + tank.pos.x;
        const float y = kBoardY + tank.pos.y;

        SolidBrush shadow(Rgb(0, 0, 0, tank.destroyed ? 120 : 85));
        g.FillEllipse(&shadow, x - 16.0f * kTankGraphicScale, y + 2.0f,
                      32.0f * kTankGraphicScale, 16.0f * kTankGraphicScale);

        if (tank.destroyed)
        {
            // 残骸持续显示，烟雾只在击毁时生成一次。
            SolidBrush scorch(Rgb(0, 0, 0, 70));
            g.FillEllipse(&scorch, x - 20.0f * kTankGraphicScale, y - 14.0f * kTankGraphicScale,
                          40.0f * kTankGraphicScale, 32.0f * kTankGraphicScale);
        }

        DrawTankShape(g, x, y, DirectionAngleDeg(tank.dir), palette, tank.destroyed, tank.hitFlashSeconds,
                      tank.muzzleFlashSeconds, kTankGraphicScale, true);
        DrawGuardShield(g, tank, palette, animationSeconds);

        if (!tank.destroyed)
        {
            const wchar_t* tag = i == 0 ? L"P1" : (tank.isBot ? L"AI" : L"P2");
            // 近距离交火时优先显示车体和来弹，避免标签遮挡碰撞位置。
            const RectF badge(x - 13, y - 40, 26, 17);
            const auto overlaps = [&](const Vec2f& pos, float radius) {
                const RectF area(kBoardX + pos.x - radius, kBoardY + pos.y - radius, 2 * radius, 2 * radius);
                return badge.IntersectsWith(area);
            };
            const auto& bullets = game.GetBullets();
            if (overlaps(game.GetTank(1 - i).pos, 18) ||
                std::any_of(bullets.begin(), bullets.end(), [&](const Bullet& b) { return overlaps(b.pos, 7); }))
                continue;
            FillRoundedRect(g, badge, 4, Rgb(4, 11, 22, 229));
            DrawTextInRect(g, tag, badge, 12, true, palette.trim);
        }
    }
}

// 双方从两端向中央排列，计时独占中间区域，玩家颜色与棋盘中的坦克一致。
void Renderer::DrawHud(Graphics& g, const RenderState& state, const Game& game)
{
    constexpr float center = kWindowWidth / 2.0f;
    constexpr float length = 406;
    FillVerticalGradient(g, RectF(0, 0, kWindowWidth, kHudHeight), Rgb(16, 27, 43), Rgb(7, 14, 26, 220));
    for (int i = 0; i < 2; ++i)
    {
        const auto& tank = game.GetTank(i);
        const auto palette = PaletteFor(i, game);
        const float edge = static_cast<float>(i ? kBoardX + kBoardWidth : kBoardX);
        const float x = i ? edge - length - 57 : edge + 57;
        const auto side = i ? TextAnchor::Right : TextAnchor::Left;
        const auto inside = i ? TextAnchor::Left : TextAnchor::Right;
        DrawTankShape(g, edge + (i ? -22 : 22), 38, i ? 270.0f : 90.0f, palette, tank.destroyed, 0, 0, 0.91f, false);
        const wchar_t* name = i == 0 ? L"P1   玩家一" : (tank.isBot ? L"AI   电脑坦克" : L"P2   玩家二");
        DrawTextAt(g, name, i ? x + length : x, 13, 17, true, palette.trim, side);
        const auto hp = std::to_wstring(tank.hp) + L" / " + std::to_wstring(tank.maxHp);
        DrawTextAt(g, hp, i ? x : x + length, 12, 18, true, TextColor(), inside, L"Segoe UI");
        DrawHealthBar(g, x, 44, length, 12, tank.hp, tank.maxHp, palette.trim, i == 1);
    }
    DrawTextAt(g, ModeName(game.Mode()), center, 9, 14, true, MutedColor(), TextAnchor::Center);
    DrawTextAt(g, TimeText(game.Elapsed()), center, 26, 28, true, AmberColor(), TextAnchor::Center, L"Segoe UI");
    DrawTextAt(g, L"FPS " + std::to_wstring(state.fps), kBoardX / 2.0f, 29, 13, true,
               state.fps < 30 ? RedColor() : MutedColor(), TextAnchor::Center, L"Segoe UI");
    if (state.fps < 30)
        DrawTextAt(g, L"性能告警", kWindowWidth - kBoardX / 2.0f, 29, 13, true, RedColor(), TextAnchor::Center);
}

// 根据实际改键后的文字宽度缩小长键名，给中间的暂停提示留出固定空间。
void Renderer::DrawFooter(Graphics& g, const Settings& settings, const Game& game)
{
    constexpr float center = kWindowWidth / 2.0f;
    constexpr float y = kFooterY - 2;
    const bool ai = game.Mode() == GameMode::Ai;
    for (int i = 0; i < (ai ? 1 : 2); ++i)
    {
        const float x = i ? center + 86 : kBoardX;
        const auto color = PaletteFor(i, game).trim;
        const RectF badge(x, y, 36, 26);
        FillRoundedRect(g, badge, 5, WithAlpha(color, 35));
        DrawTextInRect(g, i ? L"P2" : L"P1", badge, 14, true, color);
        const auto key = [&](int field) { return KeyCaption(settings, i, field); };
        const auto controls = key(KeyUp) + L"  " + key(KeyLeft) + L"  " + key(KeyDown) + L"  " + key(KeyRight)
                            + L"  移动      " + key(KeyFire) + L"  开火      " + key(KeyGuard) + L"  防御";
        float size = 15;
        while (size > 10 && MeasureUiText(g, controls, size, false).width > 403)
            --size;
        DrawTextInRect(g, controls, RectF(x + 48, y, 403, 26), size, false, TextColor(), StringAlignmentNear);
    }
    const RectF pause(center - 45, y, 44, 26);
    FillRoundedRect(g, pause, 4, Rgb(27, 41, 62));
    StrokeRoundedRect(g, pause, 4, BorderColor(), 1);
    DrawTextInRect(g, L"Esc", pause, 14, true, TextColor());
    DrawTextAt(g, L"暂停", center + 9, y + 3, 15, false, MutedColor());
    if (ai)
        DrawTextAt(g, L"点按转向，长按或同向按键移动", kBoardX + kBoardWidth, y + 3, 15, false, MutedColor(), TextAnchor::Right);
}

} // 命名空间 tw
