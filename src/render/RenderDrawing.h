#pragma once

#include <windows.h>
#include <objidl.h>
#include <gdiplus.h>
#include <string>

#include "UiLayout.h"

namespace tw::drawing {

inline constexpr const wchar_t* kUiFont = L"Microsoft YaHei UI";

struct TextSize
{
    float width = 0.0f;
    float height = 0.0f;
};

enum class TextAnchor
{
    Left,
    Center,
    Right
};

void SetTextScale(float scale);
Gdiplus::Color Rgb(int r, int g, int b, int a = 255);
Gdiplus::Color WithAlpha(const Gdiplus::Color& color, int alpha);
Gdiplus::Color TextColor();
Gdiplus::Color MutedColor();
Gdiplus::Color FaintColor();
Gdiplus::Color BorderColor();
Gdiplus::Color AmberColor();
Gdiplus::Color RedColor();
void AddRoundedRect(Gdiplus::GraphicsPath& path, const Gdiplus::RectF& rect, float radius);
void FillRoundedRect(Gdiplus::Graphics& g, const Gdiplus::RectF& rect, float radius, const Gdiplus::Color& color);
void StrokeRoundedRect(Gdiplus::Graphics& g, const Gdiplus::RectF& rect, float radius, const Gdiplus::Color& color, float width);
TextSize MeasureUiText(Gdiplus::Graphics&, const std::wstring& text, float size, bool bold,
                       const wchar_t* familyName = kUiFont);
void DrawTextAt(Gdiplus::Graphics&, const std::wstring& text, float x, float y, float size, bool bold,
                const Gdiplus::Color& color, TextAnchor anchor = TextAnchor::Left, const wchar_t* familyName = kUiFont);
void DrawShadowText(Gdiplus::Graphics& g, const std::wstring& text, float x, float y, float size, bool bold,
                    const Gdiplus::Color& color, TextAnchor anchor = TextAnchor::Left, const wchar_t* familyName = kUiFont);
void DrawTextInRect(Gdiplus::Graphics&, const std::wstring& text, const Gdiplus::RectF& rect, float size, bool bold,
                    const Gdiplus::Color& color, Gdiplus::StringAlignment horizontal = Gdiplus::StringAlignmentCenter,
                    Gdiplus::StringAlignment vertical = Gdiplus::StringAlignmentCenter);
void FlushTextQueue(Gdiplus::Graphics& g);
std::wstring TimeText(float seconds);
std::wstring ModeName(GameMode mode);
std::wstring KeyCaption(const Settings& settings, int player, int field);
void FillVerticalGradient(Gdiplus::Graphics& g, const Gdiplus::RectF& rect, const Gdiplus::Color& top, const Gdiplus::Color& bottom);
void DrawCheckmark(Gdiplus::Graphics& g, const Gdiplus::RectF& rect, const Gdiplus::Color& color);
void DrawButton(Gdiplus::Graphics& g, const UiRect& rect, const std::wstring& caption, bool hover, bool primary);
void DrawPlusMinusButton(Gdiplus::Graphics& g, const UiRect& rect, const wchar_t* caption, bool hover);
void DrawHealthBar(Gdiplus::Graphics& g, float x, float y, float width, float height, int hp, int maxHp, const Gdiplus::Color& color);
void DrawBulletGlow(Gdiplus::Graphics& g, float x, float y, const Gdiplus::Color& color);

} // 命名空间 tw::drawing
