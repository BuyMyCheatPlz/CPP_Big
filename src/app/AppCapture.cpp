#include "App.h"

#include <cwchar>
#include <vector>

#include "testing/AutoPilot.h"

namespace tw {

using namespace Gdiplus;

namespace {

int GetEncoderClsid(const wchar_t* mimeType, CLSID* clsid)
{
    UINT count = 0;
    UINT size = 0;
    GetImageEncodersSize(&count, &size);
    if (size == 0)
        return -1;

    std::vector<BYTE> buffer(size);
    ImageCodecInfo* codecs = reinterpret_cast<ImageCodecInfo*>(buffer.data());
    GetImageEncoders(count, size, codecs);
    for (UINT i = 0; i < count; ++i)
    {
        if (std::wcscmp(codecs[i].MimeType, mimeType) == 0)
        {
            *clsid = codecs[i].Clsid;
            return static_cast<int>(i);
        }
    }
    return -1;
}

bool SavePng(Bitmap& bitmap, const std::wstring& path)
{
    CLSID pngEncoder = {};
    if (GetEncoderClsid(L"image/png", &pngEncoder) < 0)
        return false;
    return bitmap.Save(path.c_str(), &pngEncoder, nullptr) == Ok;
}

} // 匿名命名空间

// 按预设种子运行真实对局，在出现路径、子弹或防御事件时取帧。
// 若在限定时间内没有找到要求的场景，则返回失败，避免用无关画面充当结果。
bool App::CaptureScreens(const std::wstring& directory)
{
    ::CreateDirectoryW(directory.c_str(), nullptr);
    settings_ = Settings::Defaults();
    settings_.Validate();
    if (!renderer_.Init())
        return false;
    animationSeconds_ = 4.0;
    fps_ = kSimulationHz;

    auto saveFrame = [&](const RenderState& state, const Game* game, const wchar_t* name) -> bool {
        Bitmap bitmap(kWindowWidth, kWindowHeight, PixelFormat32bppPARGB);
        Graphics graphics(&bitmap);
        renderer_.Render(graphics, state, settings_, game);
        graphics.Flush(FlushIntentionSync);
        return SavePng(bitmap, directory + L"\\" + name);
    };

    RenderState state;
    state.fps = static_cast<int>(kSimulationHz);
    state.animationSeconds = animationSeconds_;
    state.mouseX = -1.0f;
    state.mouseY = -1.0f;

    state.screen = Screen::Menu;
    state.selectedMode = GameMode::Ai;
    if (!saveFrame(state, nullptr, L"01_menu.png"))
        return false;

    state.screen = Screen::Settings;
    if (!saveFrame(state, nullptr, L"02_settings.png"))
        return false;

    bool gameplaySaved = false;
    settings_.maxHealth = 100;
    settings_.fireIntervalMs = 350;
    settings_.showAiPath = true;

    const unsigned gameplaySeeds[] = {
        20261220u, 20261221u, 1201u, 1202u, 1203u, 77u, 88u, 99u, 123u, 456u, 789u, 1024u, 2048u
    };
    for (unsigned seed : gameplaySeeds)
    {
        if (gameplaySaved)
            break;
        Game game;
        game.Start(GameMode::Ai, settings_, seed);
        AutoPilot pilot;
        for (int frame = 0; frame < kSimulationHz * 45; ++frame)
        {
            if (game.Finished())
                break;
            const InputState input = pilot.Think(game, 0);
            game.Update(input, static_cast<float>(kTickSeconds));
            if (game.Elapsed() >= 2.0f && !game.Finished() && !game.GetBullets().empty() &&
                game.AiPath().size() >= 2)
            {
                renderer_.InvalidateMaze();
                state.screen = Screen::Playing;
                state.selectedMode = GameMode::Ai;
                if (!saveFrame(state, &game, L"03_gameplay_ai.png"))
                    return false;

                // 暂停图复用刚才的对局状态，便于直接比较覆盖层前后的画面。
                RenderState paused = state;
                paused.screen = Screen::Paused;
                if (!saveFrame(paused, &game, L"06_pause.png"))
                    return false;

                gameplaySaved = true;
                break;
            }
        }
    }
    if (!gameplaySaved)
        return false;

    settings_.showAiPath = false;
    settings_.fireIntervalMs = 300;
    settings_.maxHealth = 100;
    bool pvpSaved = false;
    for (unsigned seed : gameplaySeeds)
    {
        if (pvpSaved)
            break;
        Game game;
        game.Start(GameMode::TwoPlayers, settings_, seed);
        AutoPilot firstPilot;
        AutoPilot secondPilot;
        for (int frame = 0; frame < kSimulationHz * 30; ++frame)
        {
            if (game.Finished())
                break;
            InputState input = firstPilot.Think(game, 0);
            const InputState second = secondPilot.Think(game, 1);
            for (int i = 0; i < 2; ++i)
            {
                const InputState& source = i == 0 ? input : second;
                input.up[i] = source.up[i];
                input.down[i] = source.down[i];
                input.left[i] = source.left[i];
                input.right[i] = source.right[i];
                input.fire[i] = source.fire[i];
            }
            game.Update(input, static_cast<float>(kTickSeconds));
            if (game.Elapsed() >= 1.5f && !game.Finished() && !game.GetBullets().empty())
            {
                renderer_.InvalidateMaze();
                state.screen = Screen::Playing;
                state.selectedMode = GameMode::TwoPlayers;
                if (!saveFrame(state, &game, L"04_gameplay_pvp.png"))
                    return false;
                pvpSaved = true;
                break;
            }
        }
    }
    if (!pvpSaved)
        return false;

    settings_.showAiPath = false;
    settings_.maxHealth = 20;
    settings_.fireIntervalMs = 200;
    settings_.aiGuardPercent = 0;
    settings_.aiParryPercent = 0;
    Game chosenResult;
    bool haveResult = false;
    for (unsigned seed = 1; seed <= 500; ++seed)
    {
        Game game;
        game.Start(GameMode::Ai, settings_, seed);
        AutoPilot pilot;
        for (int frame = 0; frame < kSimulationHz * 60 && !game.Finished(); ++frame)
            game.Update(pilot.Think(game, 0), static_cast<float>(kTickSeconds));

        if (!game.Finished())
            continue;
        if (!haveResult || (game.Result().winner == 0 && game.Result().shots[0] > 0))
        {
            chosenResult = game;
            haveResult = true;
        }
        if (game.Result().winner == 0 && game.Result().shots[0] > 0)
            break;
    }
    if (!haveResult)
        return false;

    renderer_.InvalidateMaze();
    state.screen = Screen::Result;
    state.selectedMode = GameMode::Ai;
    if (!saveFrame(state, &chosenResult, L"05_result.png"))
        return false;

    auto saveGuard = [&](const wchar_t* filename, int aiGuard, int aiParry) -> bool {
        Settings guardSettings = Settings::Defaults();
        guardSettings.maxHealth = 100;
        guardSettings.maxBounces = 8;
        guardSettings.aiGuardPercent = aiGuard;
        guardSettings.aiParryPercent = aiParry;
        guardSettings.fireIntervalMs = 250;
        guardSettings.showAiPath = false;

        const unsigned guardSeeds[] = { 1u, 2u, 101u, 202u, 303u, 404u, 505u, 606u, 707u, 808u, 909u, 123u, 456u, 789u };
        for (unsigned seed : guardSeeds)
        {
            Game game;
            game.Start(GameMode::Ai, guardSettings, seed);
            AutoPilot pilot;
            for (int frame = 0; frame < kSimulationHz * 45; ++frame)
            {
                game.Update(pilot.Think(game, 0), static_cast<float>(kTickSeconds));
                const Tank& ai = game.GetTank(1);
                const bool triggered = aiGuard > 0 ? ai.guardFlashSeconds > 0.0f : ai.parryFlashSeconds > 0.0f;
                if (triggered)
                {
                    renderer_.InvalidateMaze();
                    state.screen = Screen::Playing;
                    state.selectedMode = GameMode::Ai;
                    settings_ = guardSettings;
                    return saveFrame(state, &game, filename);
                }
                if (game.Finished())
                    break;
            }
        }
        return false;
    };
    if (!saveGuard(L"03b_guard_normal.png", 100, 0))
        return false;
    if (!saveGuard(L"03c_guard_perfect.png", 0, 100))
        return false;

    return true;
}

} // 命名空间 tw
