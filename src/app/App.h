#pragma once

#include <memory>
#include <string>

#include <windows.h>
#include <objidl.h>
#include <gdiplus.h>

#include "game/Game.h"
#include "common/GameTypes.h"
#include "render/Renderer.h"

namespace tw {

class App
{
public:
    App();
    ~App();

    int Run(HINSTANCE instance, int showCommand);
    bool CaptureScreens(const std::wstring& directory);

private:
    static LRESULT CALLBACK WindowProc(HWND hwnd, UINT message, WPARAM wParam, LPARAM lParam);
    LRESULT HandleMessage(HWND hwnd, UINT message, WPARAM wParam, LPARAM lParam);

    bool CreateWindowAndBuffers(HINSTANCE instance, int showCommand);
    void DestroyGraphicsBuffers();
    void LoadSettings();
    bool SaveSettings();
    void SaveAndNotify(const std::wstring& message);
    void OnSettingsClick(float x, float y);
    void StartGame(GameMode mode);
    void GoToMenu();
    void Tick(float dtSeconds);
    void RenderToWindow(HDC hdc);
    void DrawFrame(Gdiplus::Graphics& graphics);
    void RenderStateNow(RenderState& state) const;
    InputState ReadInput() const;
    bool IsForeground() const;

    void OnKeyDown(UINT key, bool repeat);
    void OnMouseMove(float x, float y);
    void OnMouseDown(float x, float y);
    void OnFocusLost();
    bool BindKey(UINT key);
    bool IsInteractiveAt(float x, float y) const;
    void SetStatus(const std::wstring& status);

    HINSTANCE instance_ = nullptr;
    HWND hwnd_ = nullptr;
    std::unique_ptr<Gdiplus::Bitmap> frameBuffer_;
    bool running_ = false;

    Settings settings_;
    Renderer renderer_;
    Game game_;
    Screen screen_ = Screen::Menu;
    GameMode selectedMode_ = GameMode::Ai;
    GameMode lastMode_ = GameMode::Ai;
    std::wstring configPath_;
    std::wstring status_;

    bool waitingForKey_ = false;
    int waitingPlayer_ = -1;
    int waitingField_ = -1;
    float mouseX_ = -1.0f;
    float mouseY_ = -1.0f;
    float fps_ = 60.0f;
    double animationSeconds_ = 0.0;
};

} // 命名空间 tw
