#include "Renderer.h"

#include <algorithm>
#include <cmath>
#include <cwchar>

#include "RenderDrawing.h"

namespace tw {

using namespace Gdiplus;
using namespace drawing;

Renderer::Renderer() = default;
Renderer::~Renderer() = default;

bool Renderer::Init()
{
    const std::wstring backgroundPath = FindGameFile(L"assets\\menu_background.png");
    if (!menuBackground_ && ::GetFileAttributesW(backgroundPath.c_str()) != INVALID_FILE_ATTRIBUTES)
    {
        std::unique_ptr<Bitmap> bitmap(new Bitmap(backgroundPath.c_str()));
        if (bitmap->GetLastStatus() == Ok)
            menuBackground_ = std::move(bitmap);
    }
    if (menuBackground_ && !menuBackgroundScaled_)
    {
        menuBackgroundScaled_.reset(new Bitmap(kWindowWidth, kWindowHeight, PixelFormat32bppPARGB));
        if (menuBackgroundScaled_ && menuBackgroundScaled_->GetLastStatus() == Ok)
        {
            Graphics g(menuBackgroundScaled_.get());
            g.SetInterpolationMode(InterpolationModeHighQualityBicubic);
            g.SetPixelOffsetMode(PixelOffsetModeHighQuality);
            g.DrawImage(menuBackground_.get(), 0, 0, kWindowWidth, kWindowHeight);
        }
        else
        {
            menuBackgroundScaled_.reset();
        }
    }
    if (!menuScene_)
        BuildMenuScene();
    if (!gameBackdrop_)
        BuildGameBackdrop();
    return true;
}

void Renderer::BuildGameBackdrop()
{
    gameBackdrop_.reset(new Bitmap(kWindowWidth, kWindowHeight, PixelFormat32bppPARGB));
    Graphics g(gameBackdrop_.get());
    g.SetSmoothingMode(SmoothingModeAntiAlias);
    g.SetPixelOffsetMode(PixelOffsetModeHighQuality);
    DrawBackdropBase(g);
}

void Renderer::DrawBackdropBase(Graphics& g) const
{
    const RectF full(0.0f, 0.0f, static_cast<float>(kWindowWidth), static_cast<float>(kWindowHeight));
    FillVerticalGradient(g, full, Rgb(11, 20, 36), Rgb(3, 7, 15));

    // 用低亮度光晕区分背景和前景。
    SolidBrush glowA(Rgb(25, 76, 90, 22));
    g.FillEllipse(&glowA, -120.0f, 300.0f, 760.0f, 760.0f);
    SolidBrush glowB(Rgb(92, 38, 49, 20));
    g.FillEllipse(&glowB, 560.0f, -380.0f, 800.0f, 800.0f);

    Pen grid(Rgb(48, 75, 108, 20), 1.0f);
    for (int x = 0; x < kWindowWidth; x += 36)
        g.DrawLine(&grid, static_cast<float>(x), 0.0f, static_cast<float>(x), static_cast<float>(kWindowHeight));
    for (int y = 0; y < kWindowHeight; y += 36)
        g.DrawLine(&grid, 0.0f, static_cast<float>(y), static_cast<float>(kWindowWidth), static_cast<float>(y));

    Pen diagonal(Rgb(66, 104, 140, 15), 1.0f);
    for (int offset = -kWindowHeight; offset < kWindowWidth; offset += 76)
        g.DrawLine(&diagonal, static_cast<float>(offset), static_cast<float>(kWindowHeight),
                   static_cast<float>(offset + kWindowHeight), 0.0f);
}

void Renderer::InvalidateMaze()
{
    mazeDirty_ = true;
}

Renderer::TankPalette Renderer::PlayerOnePalette()
{
    return TankPalette{ Rgb(18, 103, 95), Rgb(7, 39, 41), Rgb(65, 238, 205), Rgb(11, 28, 35) };
}

Renderer::TankPalette Renderer::PlayerTwoPalette()
{
    return TankPalette{ Rgb(110, 73, 28), Rgb(40, 25, 8), Rgb(255, 197, 88), Rgb(27, 22, 14) };
}

Renderer::TankPalette Renderer::BotPalette()
{
    return TankPalette{ Rgb(105, 36, 48), Rgb(38, 11, 16), Rgb(255, 105, 108), Rgb(24, 14, 18) };
}

Renderer::TankPalette Renderer::PaletteFor(int index, const Game& game) const
{
    if (index == 0)
        return PlayerOnePalette();
    return game.GetTank(1).isBot ? BotPalette() : PlayerTwoPalette();
}

// 先绘制当前场景，再按需叠加暂停或结算界面。切换画布后还原缩放，避免污染下一层。
void Renderer::Render(Graphics& g, const RenderState& state, const Settings& settings, const Game* game)
{
    g.SetSmoothingMode(SmoothingModeAntiAlias);
    g.SetPixelOffsetMode(PixelOffsetModeHighQuality);
    g.SetInterpolationMode(InterpolationModeNearestNeighbor);
    g.SetTextRenderingHint(TextRenderingHintAntiAliasGridFit);

    SetTextScale(1.0f);

    if (state.screen == Screen::Menu || state.screen == Screen::Settings)
    {
        if (state.screen == Screen::Menu && menuScene_)
            g.DrawImage(menuScene_.get(), 0, 0);
        else
            DrawBackdrop(g, state.animationSeconds, true);
        const GraphicsState uiState = g.Save();
        g.ScaleTransform(kUiScale, kUiScale);
        SetTextScale(kUiScale);
        if (state.screen == Screen::Menu)
            DrawMenu(g, state);
        else
            DrawSettings(g, state, settings);
        SetTextScale(1.0f);
        g.Restore(uiState);
        FlushTextQueue(g);
    }
    else if (game)
    {
        SetTextScale(1.0f);
        DrawGame(g, state, settings, *game);
        FlushTextQueue(g);
        if (state.screen == Screen::Paused || state.screen == Screen::Result)
        {
            DrawOverlay(g, state, settings, *game);
            FlushTextQueue(g);
        }
    }
}

void Renderer::DrawBackdrop(Graphics& g, double animationSeconds, bool menu)
{
    if (menu && menuBackgroundScaled_)
    {
        g.SetInterpolationMode(InterpolationModeNearestNeighbor);
        g.DrawImage(menuBackgroundScaled_.get(), 0, 0);
    }
    else if (gameBackdrop_)
    {
        g.DrawImage(gameBackdrop_.get(), 0, 0);
    }
    else
    {
        DrawBackdropBase(g);
    }

    // 扫描线只用于菜单背景，保持低对比度以免干扰按钮文字。
    const float scanY = std::fmod(static_cast<float>(animationSeconds) * 26.0f, static_cast<float>(kWindowHeight + 160)) - 80.0f;
    Pen scan(Rgb(86, 222, 255, 15), 1.0f);
    g.DrawLine(&scan, 0.0f, scanY, static_cast<float>(kWindowWidth), scanY);

    if (menu)
    {
        // 压暗画面边缘，突出中央菜单。
        SolidBrush edge(Rgb(1, 4, 11, 90));
        g.FillRectangle(&edge, 0.0f, 0.0f, static_cast<float>(kWindowWidth), 42.0f);
        g.FillRectangle(&edge, 0.0f, static_cast<float>(kWindowHeight - 46), static_cast<float>(kWindowWidth), 46.0f);
    }
}

} // 命名空间 tw
