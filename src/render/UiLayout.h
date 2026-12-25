#pragma once

// 绘制、点击和悬停检测共用逻辑画布上的矩形，调整布局时只需改一处。

#include "common/GameTypes.h"

namespace tw {

struct UiRect
{
    float x = 0.0f;
    float y = 0.0f;
    float w = 0.0f;
    float h = 0.0f;

    bool Contains(float px, float py) const
    {
        return px >= x && py >= y && px <= x + w && py <= y + h;
    }
};

struct MenuLayout
{
    UiRect cards[2];
    UiRect startButton;
    UiRect settingsButton;
    UiRect exitButton;
};

inline constexpr const wchar_t* kFieldLabels[] = { L"前进", L"后退", L"左移", L"右移", L"开火", L"防御" };
static_assert(sizeof(kFieldLabels) / sizeof(kFieldLabels[0]) == KeyFieldCount);

struct ParameterLayout
{
    UiRect box;
    UiRect minus;
    UiRect plus;

    int Adjustment(float x, float y) const
    {
        if (minus.Contains(x, y)) return -1;
        if (plus.Contains(x, y)) return 1;
        return 0;
    }
};

struct SettingsLayout
{
    UiRect keyPanel;
    UiRect rulesPanel;
    UiRect keyChip[2][KeyFieldCount];
    ParameterLayout parameters[kSettingCount];
    UiRect pathToggle;
    UiRect backButton;
    UiRect resetButton;
};

struct OverlayLayout
{
    UiRect panel;
    UiRect primary;
    UiRect secondary;
};

MenuLayout GetMenuLayout();
SettingsLayout GetSettingsLayout();
OverlayLayout GetOverlayLayout();

} // 命名空间 tw
