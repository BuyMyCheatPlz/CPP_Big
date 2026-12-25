#include "UiLayout.h"

#include "common/GameTypes.h"

namespace tw {

MenuLayout GetMenuLayout()
{
    MenuLayout layout;
    layout.cards[0] = {56, 213, 366, 85};
    layout.cards[1] = {56, 310, 366, 85};
    layout.startButton = {56, 424, 366, 56};
    layout.settingsButton = {56, 494, 176, 46};
    layout.exitButton = {246, 494, 176, 46};
    return layout;
}

// 两组键位按动作对齐，右侧按参数表顺序排列。加减按钮的点击范围与绘制区域一致。
SettingsLayout GetSettingsLayout()
{
    SettingsLayout layout;
    layout.keyPanel = {48, 112, 442, 442};
    layout.rulesPanel = {510, 112, 442, 442};
    constexpr float rowStep = 51;
    for (int player = 0; player < 2; ++player)
    {
        const float x = layout.keyPanel.x + 118 + player * 155;
        for (int field = 0; field < KeyFieldCount; ++field)
            layout.keyChip[player][field] = {x, layout.keyPanel.y + 111 + field * rowStep, 143, 37};
    }

    for (int i = 0; i < kSettingCount; ++i)
    {
        const float x = layout.rulesPanel.x + 26;
        const float y = layout.rulesPanel.y + 64 + i * rowStep;
        auto& control = layout.parameters[i];
        control.box = {x, y, 390, 41};
        control.minus = {x + 214, y + 3, 35, 35};
        control.plus = {x + 355, y + 3, 35, 35};
    }

    layout.pathToggle = {536, 488, 390, 44};
    layout.resetButton = {620, 588, 148, 46};
    layout.backButton = {782, 588, 170, 46};
    return layout;
}

OverlayLayout GetOverlayLayout()
{
    OverlayLayout layout;
    layout.panel = {254, 177, 492, 326};
    layout.primary = {288, 392, 205, 46};
    layout.secondary = {507, 392, 205, 46};
    return layout;
}

} // 命名空间 tw
