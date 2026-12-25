#pragma once

#include <memory>
#include <string>

#include <windows.h>
#include <objidl.h>
#include <gdiplus.h>

#include "game/Game.h"
#include "common/GameTypes.h"
#include "UiLayout.h"

namespace tw {

struct RenderState
{
    Screen screen = Screen::Menu;
    GameMode selectedMode = GameMode::Ai;
    int fps = 60;
    float mouseX = -1.0f;
    float mouseY = -1.0f;
    bool waitingForKey = false;
    int waitingPlayer = -1;
    int waitingField = -1;
    std::wstring settingsStatus;
    double animationSeconds = 0.0;
};

class Renderer
{
public:
    Renderer();
    ~Renderer();

    bool Init();
    void InvalidateMaze();

    void Render(Gdiplus::Graphics& graphics, const RenderState& state, const Settings& settings, const Game* game);

private:
    struct TankPalette
    {
        Gdiplus::Color body;
        Gdiplus::Color bodyDark;
        Gdiplus::Color trim;
        Gdiplus::Color track;
    };

    void BuildMenuScene();
    void BuildGameBackdrop();
    void DrawBackdropBase(Gdiplus::Graphics& graphics) const;
    void DrawBackdrop(Gdiplus::Graphics& graphics, double animationSeconds, bool menu);
    void DrawMenu(Gdiplus::Graphics& graphics, const RenderState& state);
    void DrawSettings(Gdiplus::Graphics& graphics, const RenderState& state, const Settings& settings);
    void DrawGame(Gdiplus::Graphics& graphics, const RenderState& state, const Settings& settings, const Game& game);
    void DrawOverlay(Gdiplus::Graphics& graphics, const RenderState& state, const Settings& settings, const Game& game);

    void EnsureMazeCache(const Game& game);
    void RenderMazeBase(Gdiplus::Graphics& graphics, const Maze& maze) const;

    void DrawBoardFrame(Gdiplus::Graphics& graphics, const RenderState& state);
    void DrawAiPath(Gdiplus::Graphics& graphics, const Settings& settings, const Game& game, const RenderState& state);
    void DrawBullets(Gdiplus::Graphics& graphics, const Game& game);
    void DrawParticles(Gdiplus::Graphics& graphics, const Game& game);
    void DrawGuardShield(Gdiplus::Graphics& graphics, const Tank& tank, const TankPalette& palette,
                         double animationSeconds);
    void DrawTanks(Gdiplus::Graphics& graphics, const Game& game, double animationSeconds);
    void DrawHud(Gdiplus::Graphics& graphics, const RenderState& state, const Settings& settings, const Game& game);
    void DrawFooter(Gdiplus::Graphics& graphics, const RenderState& state, const Settings& settings, const Game& game);

    void DrawTankShape(Gdiplus::Graphics& graphics, float centerX, float centerY, float angle,
                       const TankPalette& palette, bool destroyed, float hitFlashSeconds, float muzzleFlashSeconds,
                       float scale, bool detailed);
    TankPalette PaletteFor(int index, const Game& game) const;
    static TankPalette PlayerOnePalette();
    static TankPalette PlayerTwoPalette();
    static TankPalette BotPalette();

    std::unique_ptr<Gdiplus::Bitmap> menuScene_;
    std::unique_ptr<Gdiplus::Bitmap> menuBackground_;
    std::unique_ptr<Gdiplus::Bitmap> menuBackgroundScaled_;
    std::unique_ptr<Gdiplus::Bitmap> gameBackdrop_;
    std::unique_ptr<Gdiplus::Bitmap> mazeCache_;
    unsigned cachedSeed_ = 0;
    bool mazeDirty_ = true;
};

} // 命名空间 tw
