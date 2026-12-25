#include "RenderDrawing.h"

#include <algorithm>
#include <cmath>
#include <cwchar>
#include <map>
#include <vector>

namespace tw::drawing {

using namespace Gdiplus;

Color Rgb(int r, int g, int b, int a)
{
    return Color(static_cast<BYTE>(a), static_cast<BYTE>(r), static_cast<BYTE>(g), static_cast<BYTE>(b));
}

Color WithAlpha(const Color& color, int alpha)
{
    return Color(static_cast<BYTE>(alpha), color.GetR(), color.GetG(), color.GetB());
}

Color TextColor() { return Rgb(242, 246, 254); }
Color MutedColor() { return Rgb(158, 175, 199); }
Color FaintColor() { return Rgb(82, 104, 137); }
Color BorderColor() { return Rgb(51, 73, 104, 220); }
Color AmberColor() { return Rgb(255, 184, 81); }
Color RedColor() { return Rgb(255, 95, 100); }

void AddRoundedRect(GraphicsPath& path, const RectF& rect, float radius)
{
    const float r = std::min(radius, std::min(rect.Width, rect.Height) * 0.5f);
    if (r <= 0.01f)
    {
        path.AddRectangle(rect);
        return;
    }
    const float diameter = r * 2.0f;
    path.AddArc(rect.X, rect.Y, diameter, diameter, 180.0f, 90.0f);
    path.AddArc(rect.X + rect.Width - diameter, rect.Y, diameter, diameter, 270.0f, 90.0f);
    path.AddArc(rect.X + rect.Width - diameter, rect.Y + rect.Height - diameter, diameter, diameter, 0.0f, 90.0f);
    path.AddArc(rect.X, rect.Y + rect.Height - diameter, diameter, diameter, 90.0f, 90.0f);
    path.CloseFigure();
}

void FillRoundedRect(Graphics& g, const RectF& rect, float radius, const Color& color)
{
    GraphicsPath path;
    AddRoundedRect(path, rect, radius);
    SolidBrush brush(color);
    g.FillPath(&brush, &path);
}

void StrokeRoundedRect(Graphics& g, const RectF& rect, float radius, const Color& color, float width)
{
    GraphicsPath path;
    AddRoundedRect(path, rect, radius);
    Pen pen(color, width);
    g.DrawPath(&pen, &path);
}

// 界面反复使用少量字体组合，按字号、粗细和字体缓存句柄，避免每帧重新创建。
HFONT CachedGdiFont(float pixelSize, bool bold, const wchar_t* familyName)
{
    struct FontKey
    {
        int sizeTenths = 0;
        bool bold = false;
        std::wstring family;

        bool operator<(const FontKey& other) const
        {
            if (sizeTenths != other.sizeTenths)
                return sizeTenths < other.sizeTenths;
            if (bold != other.bold)
                return bold < other.bold;
            return family < other.family;
        }
    };

    static std::map<FontKey, HFONT> fonts;
    const FontKey key{ static_cast<int>(std::lround(pixelSize * 10.0f)), bold, familyName };
    auto found = fonts.find(key);
    if (found != fonts.end())
        return found->second;

    const int height = -static_cast<int>(std::lround(pixelSize));
    HFONT font = ::CreateFontW(height, 0, 0, 0, bold ? FW_BOLD : FW_NORMAL, FALSE, FALSE, FALSE,
                               DEFAULT_CHARSET, OUT_DEFAULT_PRECIS, CLIP_DEFAULT_PRECIS,
                               ANTIALIASED_QUALITY, DEFAULT_PITCH | FF_DONTCARE,
                               familyName);
    fonts.emplace(key, font);
    return font;
}

HDC MeasurementDc()
{
    static HDC hdc = []() {
        HDC screen = ::GetDC(nullptr);
        HDC memory = ::CreateCompatibleDC(screen);
        if (screen)
            ::ReleaseDC(nullptr, screen);
        return memory;
    }();
    return hdc;
}

TextSize MeasureUiText(Graphics&, const std::wstring& text, float size, bool bold,
                       const wchar_t* familyName)
{
    if (text.empty())
        return TextSize();
    HDC hdc = MeasurementDc();
    if (!hdc)
        return TextSize();
    HFONT font = CachedGdiFont(size, bold, familyName);
    HGDIOBJ previous = ::SelectObject(hdc, font);
    SIZE extent = {};
    ::GetTextExtentPoint32W(hdc, text.c_str(), static_cast<int>(text.size()), &extent);
    ::SelectObject(hdc, previous);
    return TextSize{ static_cast<float>(extent.cx), static_cast<float>(extent.cy) };
}

// 同一层的文字先入队，集中取得一次设备上下文并批量绘制。
// 在绘制暂停或结算层之前先提交棋盘文字，避免下层文字穿过遮罩。
struct TextCommand
{
    std::wstring text;
    float x = 0.0f;
    float y = 0.0f;
    float size = 12.0f;
    bool bold = false;
    Color color;
    TextAnchor anchor = TextAnchor::Left;
    const wchar_t* family = kUiFont;
    bool inRect = false;
    RectF rect;
    StringAlignment horizontal = StringAlignmentCenter;
    StringAlignment vertical = StringAlignmentCenter;
};

std::vector<TextCommand>& TextQueue()
{
    static std::vector<TextCommand> queue;
    return queue;
}

// GDI 文字不会跟随 GDI+ 的画布变换，入队时需同步换算坐标和字号。
static float gTextScale = 1.0f;

void SetTextScale(float scale)
{
    gTextScale = scale;
}

void DrawTextAt(Graphics&, const std::wstring& text, float x, float y, float size, bool bold,
                const Color& color, TextAnchor anchor, const wchar_t* familyName)
{
    if (text.empty())
        return;
    TextCommand command;
    command.text = text;
    command.x = x * gTextScale;
    command.y = y * gTextScale;
    command.size = size * gTextScale;
    command.bold = bold;
    command.color = color;
    command.anchor = anchor;
    command.family = familyName;
    TextQueue().push_back(std::move(command));
}

void DrawShadowText(Graphics& g, const std::wstring& text, float x, float y, float size, bool bold,
                    const Color& color, TextAnchor anchor, const wchar_t* familyName)
{
    DrawTextAt(g, text, x + 3.0f, y + 4.0f, size, bold, Rgb(0, 0, 0, 150), anchor, familyName);
    DrawTextAt(g, text, x, y, size, bold, color, anchor, familyName);
}

void DrawTextInRect(Graphics&, const std::wstring& text, const RectF& rect, float size, bool bold,
                    const Color& color, StringAlignment horizontal,
                    StringAlignment vertical)
{
    if (text.empty())
        return;
    TextCommand command;
    command.text = text;
    command.x = rect.X * gTextScale;
    command.y = rect.Y * gTextScale;
    command.size = size * gTextScale;
    command.bold = bold;
    command.color = color;
    command.inRect = true;
    command.rect = RectF(rect.X * gTextScale, rect.Y * gTextScale,
                         rect.Width * gTextScale, rect.Height * gTextScale);
    command.horizontal = horizontal;
    command.vertical = vertical;
    TextQueue().push_back(std::move(command));
}

void FlushTextQueue(Graphics& g)
{
    std::vector<TextCommand>& queue = TextQueue();
    if (queue.empty())
        return;

    HDC hdc = g.GetHDC();
    if (!hdc)
    {
        queue.clear();
        return;
    }

    ::SetBkMode(hdc, TRANSPARENT);
    HGDIOBJ originalFont = ::GetCurrentObject(hdc, OBJ_FONT);
    for (const TextCommand& command : queue)
    {
        HFONT font = CachedGdiFont(command.size, command.bold, command.family);
        ::SelectObject(hdc, font);
        ::SetTextColor(hdc, command.color.ToCOLORREF());

        SIZE extent = {};
        ::GetTextExtentPoint32W(hdc, command.text.c_str(), static_cast<int>(command.text.size()), &extent);

        float drawX = command.x;
        float drawY = command.y;
        if (command.inRect)
        {
            drawX = command.rect.X;
            drawY = command.rect.Y;
            if (command.horizontal == StringAlignmentCenter)
                drawX = command.rect.X + (command.rect.Width - extent.cx) * 0.5f;
            else if (command.horizontal == StringAlignmentFar)
                drawX = command.rect.X + command.rect.Width - extent.cx;
            if (command.vertical == StringAlignmentCenter)
                drawY = command.rect.Y + (command.rect.Height - extent.cy) * 0.5f;
            else if (command.vertical == StringAlignmentFar)
                drawY = command.rect.Y + command.rect.Height - extent.cy;
        }
        else if (command.anchor == TextAnchor::Center)
        {
            drawX -= extent.cx * 0.5f;
        }
        else if (command.anchor == TextAnchor::Right)
        {
            drawX -= extent.cx;
        }

        ::TextOutW(hdc, static_cast<int>(std::lround(drawX)), static_cast<int>(std::lround(drawY)),
                   command.text.c_str(), static_cast<int>(command.text.size()));
    }
    ::SelectObject(hdc, originalFont);
    g.ReleaseHDC(hdc);
    queue.clear();
}

std::wstring Pad2(int value)
{
    return (value < 10 ? L"0" : L"") + std::to_wstring(value);
}

std::wstring TimeText(float seconds)
{
    const int total = static_cast<int>(std::max(0.0f, seconds));
    return Pad2(total / 60) + L":" + Pad2(total % 60);
}

std::wstring ModeName(GameMode mode)
{
    return mode == GameMode::Ai ? L"人机对战" : L"双人对战";
}

std::wstring KeyCaption(const Settings& settings, int player, int field)
{
    return KeyDisplayName(settings.GetKey(player, field));
}

void FillVerticalGradient(Graphics& g, const RectF& rect, const Color& top, const Color& bottom)
{
    LinearGradientBrush brush(rect, top, bottom, LinearGradientModeVertical);
    g.FillRectangle(&brush, rect);
}

void DrawCheckmark(Graphics& g, const RectF& rect, const Color& color)
{
    Pen pen(color, 2.0f);
    pen.SetLineCap(LineCapRound, LineCapRound, DashCapFlat);
    g.DrawLine(&pen, rect.X + 4.0f, rect.Y + rect.Height * 0.52f, rect.X + rect.Width * 0.42f, rect.Y + rect.Height - 4.0f);
    g.DrawLine(&pen, rect.X + rect.Width * 0.42f, rect.Y + rect.Height - 4.0f, rect.X + rect.Width - 4.0f, rect.Y + 4.5f);
}

void DrawButton(Graphics& g, const UiRect& rect, const std::wstring& caption, bool hover, bool primary)
{
    const RectF r(rect.x, rect.y, rect.w, rect.h);
    const Color fill = primary ? (hover ? Rgb(255, 207, 121) : AmberColor())
                               : (hover ? Rgb(38, 56, 79) : Rgb(23, 36, 55));
    const Color stroke = primary ? Rgb(255, 208, 132) : (hover ? Rgb(115, 148, 183) : BorderColor());
    FillRoundedRect(g, r, 7, fill);
    StrokeRoundedRect(g, r, 7, stroke, 1);
    DrawTextInRect(g, caption, r, rect.h > 50 ? 19.0f : 15.0f, true, primary ? Rgb(23, 25, 34) : TextColor());
}

void DrawPlusMinusButton(Graphics& g, const UiRect& rect, const wchar_t* caption, bool hover)
{
    const RectF r(rect.x, rect.y, rect.w, rect.h);
    FillRoundedRect(g, r, 7.0f, hover ? Rgb(46, 73, 105) : Rgb(20, 34, 55));
    StrokeRoundedRect(g, r, 7.0f, hover ? AmberColor() : BorderColor(), 1.2f);
    DrawTextInRect(g, caption, r, 21.0f, true, hover ? AmberColor() : TextColor());
}

void DrawHealthBar(Graphics& g, float x, float y, float width, float height, int hp, int maxHp, const Color& color)
{
    const RectF bar(x, y, width, height);
    FillRoundedRect(g, bar, height * 0.5f, Rgb(5, 11, 21, 220));
    const float inset = 2.0f;
    const float ratio = maxHp > 0 ? ClampValue(static_cast<float>(hp) / static_cast<float>(maxHp), 0.0f, 1.0f) : 0.0f;
    if (ratio > 0.0f)
    {
        const float fillWidth = std::max(height - inset * 2.0f, (width - inset * 2.0f) * ratio);
        FillRoundedRect(g, RectF(x + inset, y + inset, fillWidth, height - inset * 2.0f),
                        (height - inset * 2.0f) * 0.5f, color);
    }
    StrokeRoundedRect(g, bar, height * 0.5f, WithAlpha(color, 90), 1.0f);
}

void DrawBulletGlow(Graphics& g, float x, float y, const Color& color)
{
    SolidBrush outer(WithAlpha(color, 28));
    g.FillEllipse(&outer, x - 12.0f, y - 12.0f, 24.0f, 24.0f);
    SolidBrush middle(WithAlpha(color, 65));
    g.FillEllipse(&middle, x - 8.0f, y - 8.0f, 16.0f, 16.0f);
    SolidBrush inner(WithAlpha(color, 230));
    g.FillEllipse(&inner, x - 3.6f, y - 3.6f, 7.2f, 7.2f);
    SolidBrush core(Rgb(255, 255, 255, 245));
    g.FillEllipse(&core, x - 1.4f, y - 1.4f, 2.8f, 2.8f);
}

} // 命名空间 tw::drawing
