#include "App.h"

#ifndef NOMINMAX
#define NOMINMAX
#endif
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#include <dwmapi.h>
#include <mmsystem.h>

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cwchar>
#include <string>
#include <vector>

#include "common/GameTypes.h"
#include "render/UiLayout.h"

using namespace Gdiplus;

namespace tw {

namespace {

const wchar_t* kWindowClassName = L"TankWarWindowClass";
const wchar_t* kWindowTitle = L"Tank War - 单机版坦克大战";

} // 匿名命名空间

App::App() = default;

App::~App()
{
    DestroyGraphicsBuffers();
    if (hwnd_ && ::IsWindow(hwnd_))
    {
        ::DestroyWindow(hwnd_);
        hwnd_ = nullptr;
    }
}

bool App::CreateWindowAndBuffers(HINSTANCE instance, int showCommand)
{
    instance_ = instance;

    WNDCLASSEXW windowClass = {};
    windowClass.cbSize = sizeof(windowClass);
    windowClass.style = CS_HREDRAW | CS_VREDRAW;
    windowClass.lpfnWndProc = &App::WindowProc;
    windowClass.hInstance = instance;
    windowClass.hIcon = ::LoadIconW(instance, MAKEINTRESOURCEW(101));
    if (!windowClass.hIcon)
        windowClass.hIcon = ::LoadIconW(nullptr, IDI_APPLICATION);
    windowClass.hIconSm = windowClass.hIcon;
    windowClass.hCursor = ::LoadCursorW(nullptr, IDC_ARROW);
    windowClass.lpszClassName = kWindowClassName;

    if (!::RegisterClassExW(&windowClass) && ::GetLastError() != ERROR_CLASS_ALREADY_EXISTS)
        return false;

    const DWORD style = WS_OVERLAPPED | WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX;
    RECT windowRect = { 0, 0, kWindowWidth, kWindowHeight };
    ::AdjustWindowRectEx(&windowRect, style, FALSE, 0);
    const int windowWidth = windowRect.right - windowRect.left;
    const int windowHeight = windowRect.bottom - windowRect.top;

    RECT workArea = {};
    ::SystemParametersInfoW(SPI_GETWORKAREA, 0, &workArea, 0);
    const int workWidth = workArea.right - workArea.left;
    const int workHeight = workArea.bottom - workArea.top;
    const int x = workArea.left + std::max(0, (workWidth - windowWidth) / 2);
    const int y = workArea.top + std::max(0, (workHeight - windowHeight) / 2);

    hwnd_ = ::CreateWindowExW(WS_EX_APPWINDOW, kWindowClassName, kWindowTitle, style, x, y,
                              windowWidth, windowHeight, nullptr, nullptr, instance, this);
    if (!hwnd_)
        return false;

    // 标题栏沿用游戏的深色配色。旧版 Windows 不支持的边框属性可忽略。
    const BOOL darkMode = TRUE;
    ::DwmSetWindowAttribute(hwnd_, 20, &darkMode, sizeof(darkMode));
    ::DwmSetWindowAttribute(hwnd_, 19, &darkMode, sizeof(darkMode));
    const COLORREF captionColor = RGB(8, 16, 29);
    ::DwmSetWindowAttribute(hwnd_, 35, &captionColor, sizeof(captionColor));
    ::DwmSetWindowAttribute(hwnd_, 34, &captionColor, sizeof(captionColor));

    frameBuffer_.reset(new Gdiplus::Bitmap(kWindowWidth, kWindowHeight, PixelFormat32bppPARGB));
    if (!frameBuffer_ || frameBuffer_->GetLastStatus() != Ok)
        return false;

    ::ShowWindow(hwnd_, showCommand);
    ::UpdateWindow(hwnd_);
    ::SetForegroundWindow(hwnd_);
    ::SetFocus(hwnd_);
    return true;
}

void App::DestroyGraphicsBuffers()
{
    frameBuffer_.reset();
}

// 主循环每轮依次处理窗口消息、计时、更新对局并重绘画面。
// 帧率按真实流逝时间计算；传给对局的时间限制上限，防止拖动窗口或卡顿后画面突然跳太远。
int App::Run(HINSTANCE instance, int showCommand)
{
    LoadSettings();
    if (!renderer_.Init())
        return 1;
    if (!CreateWindowAndBuffers(instance, showCommand))
        return 1;

    running_ = true;
    ::timeBeginPeriod(1);

    // 只有设置 TANKWAR_PERF_LOG 时才写性能日志，采样周期与画面帧率统计一致。
    FILE* perfLog = nullptr;
    if (const wchar_t* perfPath = ::_wgetenv(L"TANKWAR_PERF_LOG"))
        perfLog = ::_wfopen(perfPath, L"wt");

    LARGE_INTEGER frequency = {};
    LARGE_INTEGER previous = {};
    ::QueryPerformanceFrequency(&frequency);
    ::QueryPerformanceCounter(&previous);

    double fpsAccumulator = 0.0;
    int fpsFrames = 0;

    while (running_)
    {
        MSG message = {};
        while (::PeekMessageW(&message, nullptr, 0, 0, PM_REMOVE))
        {
            if (message.message == WM_QUIT)
            {
                running_ = false;
                break;
            }
            ::TranslateMessage(&message);
            ::DispatchMessageW(&message);
        }
        if (!running_)
            break;

        LARGE_INTEGER now = {};
        ::QueryPerformanceCounter(&now);
        const double elapsed = static_cast<double>(now.QuadPart - previous.QuadPart) /
                               static_cast<double>(frequency.QuadPart);
        if (elapsed < kTickSeconds)
        {
            ::Sleep(1);
            continue;
        }

        previous = now;
        const double frameSeconds = std::min(elapsed, static_cast<double>(kMaxFrameSeconds));
        fpsAccumulator += elapsed;
        ++fpsFrames;
        if (fpsAccumulator >= 0.4)
        {
            fps_ = static_cast<float>(fpsFrames / fpsAccumulator);
            if (perfLog)
            {
                std::fprintf(perfLog, "screen=%d fps=%.1f\n", static_cast<int>(screen_), fps_);
                std::fflush(perfLog);
            }
            fpsAccumulator = 0.0;
            fpsFrames = 0;
        }

        animationSeconds_ += frameSeconds;
        Tick(static_cast<float>(frameSeconds));

        if (!::IsIconic(hwnd_))
        {
            HDC hdc = ::GetDC(hwnd_);
            RenderToWindow(hdc);
            ::ReleaseDC(hwnd_, hdc);
        }
    }

    ::timeEndPeriod(1);
    if (perfLog)
        std::fclose(perfLog);
    SaveSettings();
    DestroyGraphicsBuffers();
    return 0;
}

// 鼠标坐标以窗口实际像素为准。菜单和弹窗画在 1000x680 的基准画布上再放大显示，
// 因此判断鼠标指到哪里时，要按同样比例缩回基准坐标。
void App::RenderStateNow(RenderState& state) const
{
    state.screen = screen_;
    state.selectedMode = selectedMode_;
    state.fps = ClampValue(static_cast<int>(std::lround(fps_)), 1, 999);
    const bool uiScreen = screen_ != Screen::Playing;
    state.mouseX = uiScreen ? mouseX_ / kUiScale : mouseX_;
    state.mouseY = uiScreen ? mouseY_ / kUiScale : mouseY_;
    state.waitingForKey = waitingForKey_;
    state.waitingPlayer = waitingPlayer_;
    state.waitingField = waitingField_;
    state.settingsStatus = status_;
    state.animationSeconds = animationSeconds_;
}

void App::DrawFrame(Graphics& graphics)
{
    RenderState state;
    RenderStateNow(state);
    const Game* game = (screen_ == Screen::Playing || screen_ == Screen::Paused || screen_ == Screen::Result)
                           ? &game_
                           : nullptr;
    renderer_.Render(graphics, state, settings_, game);
}

void App::RenderToWindow(HDC hdc)
{
    if (!frameBuffer_ || !hwnd_)
        return;

    // 先在内存画布上把整张画面画完，再一次性复制到窗口里，避免看到画了一半的闪烁画面。
    {
        Graphics graphics(frameBuffer_.get());
        DrawFrame(graphics);
        graphics.Flush(FlushIntentionSync);
    }

    BitmapData data = {};
    Rect lockRect(0, 0, kWindowWidth, kWindowHeight);
    if (frameBuffer_->LockBits(&lockRect, ImageLockModeRead, PixelFormat32bppPARGB, &data) != Ok)
        return;

    BITMAPINFO info = {};
    info.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
    info.bmiHeader.biWidth = kWindowWidth;
    info.bmiHeader.biHeight = -kWindowHeight;
    info.bmiHeader.biPlanes = 1;
    info.bmiHeader.biBitCount = 32;
    info.bmiHeader.biCompression = BI_RGB;
    ::SetDIBitsToDevice(hdc, 0, 0, kWindowWidth, kWindowHeight, 0, 0, 0, kWindowHeight,
                        data.Scan0, &info, DIB_RGB_COLORS);
    frameBuffer_->UnlockBits(&data);
}

// 按键高位表示此刻是否按住，适合持续移动、防御和连发。窗口失焦时提交全松开的状态。
InputState App::ReadInput() const
{
    InputState input;
    if (!IsForeground())
        return input;

    for (int player = 0; player < 2; ++player)
    {
        if (game_.Mode() == GameMode::Ai && player == 1)
            continue;
        input.up[player] = (::GetAsyncKeyState(static_cast<int>(settings_.up[player])) & 0x8000) != 0;
        input.down[player] = (::GetAsyncKeyState(static_cast<int>(settings_.down[player])) & 0x8000) != 0;
        input.left[player] = (::GetAsyncKeyState(static_cast<int>(settings_.left[player])) & 0x8000) != 0;
        input.right[player] = (::GetAsyncKeyState(static_cast<int>(settings_.right[player])) & 0x8000) != 0;
        input.fire[player] = (::GetAsyncKeyState(static_cast<int>(settings_.fire[player])) & 0x8000) != 0;
        input.guard[player] = (::GetAsyncKeyState(static_cast<int>(settings_.guard[player])) & 0x8000) != 0;
    }
    return input;
}

bool App::IsForeground() const
{
    return hwnd_ && ::GetForegroundWindow() == hwnd_;
}

// 只有对战界面会推进游戏。暂停和结算仍可重绘，子弹、冷却和对局计时保持不变。
void App::Tick(float dtSeconds)
{
    if (screen_ == Screen::Playing)
    {
        const InputState input = ReadInput();
        game_.Update(input, dtSeconds);
        if (game_.Finished())
            screen_ = Screen::Result;
    }
}

void App::StartGame(GameMode mode)
{
    selectedMode_ = mode;
    lastMode_ = mode;
    game_.Start(mode, settings_);
    renderer_.InvalidateMaze();
    waitingForKey_ = false;
    waitingPlayer_ = -1;
    waitingField_ = -1;
    status_.clear();
    screen_ = Screen::Playing;
}

void App::GoToMenu()
{
    screen_ = Screen::Menu;
    waitingForKey_ = false;
    waitingPlayer_ = -1;
    waitingField_ = -1;
    status_.clear();
}

// 菜单、暂停与改键只响应首次按下。捕获新键时优先处理取消，避免 Esc 同时退出设置页。
void App::OnKeyDown(UINT key, bool repeat)
{
    if (repeat)
        return;

    if (waitingForKey_)
    {
        if (key == VK_ESCAPE)
        {
            waitingForKey_ = false;
            SetStatus(L"已取消按键设置。");
            waitingPlayer_ = -1;
            waitingField_ = -1;
            return;
        }
        BindKey(key);
        return;
    }

    switch (screen_)
    {
    case Screen::Menu:
        if (key == 'M')
        {
            StartGame(selectedMode_);
        }
        else if (key == 'Q')
        {
            StartGame(GameMode::TwoPlayers);
        }
        else if (key == '1' || key == VK_LEFT || key == VK_UP)
        {
            selectedMode_ = GameMode::Ai;
        }
        else if (key == '2' || key == VK_RIGHT || key == VK_DOWN)
        {
            selectedMode_ = GameMode::TwoPlayers;
        }
        else if (key == VK_RETURN)
        {
            StartGame(selectedMode_);
        }
        break;

    case Screen::Settings:
        if (key == VK_ESCAPE)
        {
            SaveSettings();
            GoToMenu();
        }
        break;

    case Screen::Playing:
        if (key == VK_ESCAPE)
            screen_ = Screen::Paused;
        break;

    case Screen::Paused:
        if (key == VK_ESCAPE)
            screen_ = Screen::Playing;
        else if (key == 'R')
            StartGame(lastMode_);
        else if (key == 'M')
            GoToMenu();
        break;

    case Screen::Result:
        if (key == 'R' || key == VK_RETURN)
            StartGame(game_.Mode());
        else if (key == 'M' || key == VK_ESCAPE)
            GoToMenu();
        break;

    default:
        break;
    }
}

void App::OnFocusLost()
{
    if (screen_ == Screen::Playing)
        screen_ = Screen::Paused;
    if (waitingForKey_)
    {
        waitingForKey_ = false;
        waitingPlayer_ = -1;
        waitingField_ = -1;
        SetStatus(L"窗口失去焦点，已取消按键设置。");
    }
}

void App::OnMouseMove(float x, float y)
{
    mouseX_ = x;
    mouseY_ = y;
}

void App::OnMouseDown(float x, float y)
{
    mouseX_ = x;
    mouseY_ = y;
    if (screen_ == Screen::Settings && waitingForKey_)
    {
        status_.clear();
        waitingForKey_ = false;
        waitingPlayer_ = -1;
        waitingField_ = -1;
    }

    if (screen_ != Screen::Playing)
    {
        x /= kUiScale;
        y /= kUiScale;
    }

    switch (screen_)
    {
    case Screen::Menu:
    {
        const MenuLayout layout = GetMenuLayout();
        for (int i = 0; i < 2; ++i)
        {
            if (layout.cards[i].Contains(x, y))
            {
                const GameMode mode = i == 0 ? GameMode::Ai : GameMode::TwoPlayers;
                if (selectedMode_ == mode)
                    StartGame(mode);
                else
                {
                    selectedMode_ = mode;
                    status_.clear();
                }
                return;
            }
        }
        if (layout.startButton.Contains(x, y))
            StartGame(selectedMode_);
        else if (layout.settingsButton.Contains(x, y))
        {
            screen_ = Screen::Settings;
            waitingForKey_ = false;
            waitingPlayer_ = -1;
            waitingField_ = -1;
            status_.clear();
        }
        else if (layout.exitButton.Contains(x, y))
        {
            ::PostMessageW(hwnd_, WM_CLOSE, 0, 0);
        }
        break;
    }

    case Screen::Settings:
        OnSettingsClick(x, y);
        break;

    case Screen::Paused:
    {
        const OverlayLayout layout = GetOverlayLayout();
        if (layout.primary.Contains(x, y))
            screen_ = Screen::Playing;
        else if (layout.secondary.Contains(x, y))
            GoToMenu();
        break;
    }

    case Screen::Result:
    {
        const OverlayLayout layout = GetOverlayLayout();
        if (layout.primary.Contains(x, y))
            StartGame(game_.Mode());
        else if (layout.secondary.Contains(x, y))
            GoToMenu();
        break;
    }

    default:
        break;
    }
}

bool App::IsInteractiveAt(float x, float y) const
{
    if (screen_ != Screen::Playing)
    {
        x /= kUiScale;
        y /= kUiScale;
    }

    switch (screen_)
    {
    case Screen::Menu:
    {
        const MenuLayout layout = GetMenuLayout();
        return layout.cards[0].Contains(x, y) || layout.cards[1].Contains(x, y) ||
               layout.startButton.Contains(x, y) || layout.settingsButton.Contains(x, y) ||
               layout.exitButton.Contains(x, y);
    }
    case Screen::Settings:
    {
        const SettingsLayout layout = GetSettingsLayout();
        for (int player = 0; player < 2; ++player)
            for (int field = 0; field < KeyFieldCount; ++field)
                if (layout.keyChip[player][field].Contains(x, y))
                    return true;
        for (const auto& control : layout.parameters)
            if (control.Adjustment(x, y) != 0)
                return true;
        return layout.pathToggle.Contains(x, y) || layout.backButton.Contains(x, y) ||
               layout.resetButton.Contains(x, y);
    }
    case Screen::Paused:
    case Screen::Result:
    {
        const OverlayLayout layout = GetOverlayLayout();
        return layout.primary.Contains(x, y) || layout.secondary.Contains(x, y);
    }
    default:
        return false;
    }
}

// 创建窗口时把 App 实例存入窗口的用户数据区，让静态回调能把后续消息交给对应实例。
LRESULT CALLBACK App::WindowProc(HWND hwnd, UINT message, WPARAM wParam, LPARAM lParam)
{
    App* app = nullptr;
    if (message == WM_NCCREATE)
    {
        const CREATESTRUCTW* create = reinterpret_cast<const CREATESTRUCTW*>(lParam);
        app = create ? reinterpret_cast<App*>(create->lpCreateParams) : nullptr;
        if (app)
            app->hwnd_ = hwnd;
        ::SetWindowLongPtrW(hwnd, GWLP_USERDATA, reinterpret_cast<LONG_PTR>(app));
        return TRUE;
    }

    app = reinterpret_cast<App*>(::GetWindowLongPtrW(hwnd, GWLP_USERDATA));
    if (!app)
        return ::DefWindowProcW(hwnd, message, wParam, lParam);
    return app->HandleMessage(hwnd, message, wParam, lParam);
}

// 重绘只读取当前状态。失焦或最小化时暂停对局，避免玩家无法操作时继续受击。
LRESULT App::HandleMessage(HWND hwnd, UINT message, WPARAM wParam, LPARAM lParam)
{
    switch (message)
    {
    case WM_PAINT:
    {
        PAINTSTRUCT paint = {};
        HDC hdc = ::BeginPaint(hwnd, &paint);
        RenderToWindow(hdc);
        ::EndPaint(hwnd, &paint);
        return 0;
    }
    case WM_ERASEBKGND:
        return 1;
    case WM_KEYDOWN:
        OnKeyDown(static_cast<UINT>(wParam), (lParam & 0x40000000) != 0);
        return 0;
    case WM_MOUSEMOVE:
        OnMouseMove(static_cast<float>(static_cast<short>(LOWORD(lParam))),
                    static_cast<float>(static_cast<short>(HIWORD(lParam))));
        return 0;
    case WM_LBUTTONDOWN:
        ::SetFocus(hwnd);
        OnMouseDown(static_cast<float>(static_cast<short>(LOWORD(lParam))),
                    static_cast<float>(static_cast<short>(HIWORD(lParam))));
        return 0;
    case WM_SETCURSOR:
        if (LOWORD(lParam) == HTCLIENT)
        {
            const bool interactive = IsInteractiveAt(mouseX_, mouseY_);
            ::SetCursor(::LoadCursorW(nullptr, interactive ? IDC_HAND : IDC_ARROW));
            return TRUE;
        }
        break;
    case WM_KILLFOCUS:
        OnFocusLost();
        return 0;
    case WM_SIZE:
        if (wParam == SIZE_MINIMIZED && screen_ == Screen::Playing)
            screen_ = Screen::Paused;
        return 0;
    case WM_CLOSE:
        ::DestroyWindow(hwnd);
        return 0;
    case WM_DESTROY:
        running_ = false;
        ::PostQuitMessage(0);
        return 0;
    default:
        break;
    }
    return ::DefWindowProcW(hwnd, message, wParam, lParam);
}

} // 命名空间 tw
