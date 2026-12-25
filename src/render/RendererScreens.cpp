#include "Renderer.h"

#include <algorithm>
#include <cmath>
#include <cwchar>

#include "RenderDrawing.h"

namespace tw {

using namespace Gdiplus;
using namespace drawing;

void Renderer::DrawMenu(Graphics& g, const RenderState& state)
{
    const MenuLayout layout = GetMenuLayout();

    DrawTextAt(g, L"C++ PROGRAMMING PRACTICE  /  TOPIC 05", 500.0f, 27.0f, 13.0f, true,
               Rgb(132, 164, 201), TextAnchor::Center, L"Segoe UI");

    const std::wstring leftTitle = L"TANK";
    const std::wstring rightTitle = L"WAR";
    const TextSize leftSize = MeasureUiText(g, leftTitle, 88.0f, true, L"Segoe UI");
    const TextSize rightSize = MeasureUiText(g, rightTitle, 88.0f, true, L"Segoe UI");
    const float gap = 18.0f;
    const float totalWidth = leftSize.width + gap + rightSize.width;
    const float titleX = (kUiWidth - totalWidth) * 0.5f;
    DrawShadowText(g, leftTitle, titleX, 51.0f, 88.0f, true, Rgb(244, 248, 255), TextAnchor::Left, L"Segoe UI");
    DrawShadowText(g, rightTitle, titleX + leftSize.width + gap, 51.0f, 88.0f, true, AmberColor(), TextAnchor::Left, L"Segoe UI");

    FillRoundedRect(g, RectF(426.0f, 168.0f, 148.0f, 3.0f), 1.5f, Rgb(255, 184, 77, 230));
    DrawTextAt(g, L"单机版坦克大战 · 课程设计", 500.0f, 183.0f, 22.0f, false, Rgb(192, 209, 233), TextAnchor::Center);

    const wchar_t* cardTitles[2] = { L"人机对战", L"双人对战" };
    const wchar_t* cardTags[2] = { L"PVE  /  01", L"PVP  /  02" };
    const wchar_t* cardLines1[2] = { L"单人对战会寻路的电脑坦克", L"同屏双人 · 两个键盘同场竞技" };
    const wchar_t* cardLines2[2] = { L"用走位、反弹子弹和火力赢下战斗", L"各自控制一辆坦克，先击毁对手者胜" };

    for (int i = 0; i < 2; ++i)
    {
        const UiRect& card = layout.cards[i];
        const RectF rect(card.x, card.y, card.w, card.h);
        const GameMode mode = i == 0 ? GameMode::Ai : GameMode::TwoPlayers;
        const bool selected = state.selectedMode == mode;
        const bool hover = card.Contains(state.mouseX, state.mouseY);

        if (selected)
        {
            const float pulse = 0.5f + 0.5f * std::sin(static_cast<float>(state.animationSeconds) * 3.0f);
            FillRoundedRect(g, RectF(rect.X - 5.0f, rect.Y - 5.0f, rect.Width + 10.0f, rect.Height + 10.0f),
                            16.0f, Rgb(255, 184, 77, 26 + static_cast<int>(pulse * 20.0f)));
        }
        FillRoundedRect(g, RectF(rect.X, rect.Y + 7.0f, rect.Width, rect.Height), 14.0f, Rgb(0, 0, 0, 95));

        LinearGradientBrush cardFill(PointF(rect.X, rect.Y), PointF(rect.X + rect.Width, rect.Y + rect.Height),
                                     selected ? Rgb(25, 45, 70) : (hover ? Rgb(21, 38, 61) : Rgb(17, 31, 52)),
                                     Rgb(9, 18, 32));
        GraphicsPath cardPath;
        AddRoundedRect(cardPath, rect, 14.0f);
        g.FillPath(&cardFill, &cardPath);
        if (selected)
            StrokeRoundedRect(g, rect, 14.0f, Rgb(255, 184, 77), 2.0f);
        else
            StrokeRoundedRect(g, rect, 14.0f, hover ? Rgb(88, 121, 160) : Rgb(49, 70, 99), 1.2f);

        if (selected)
        {
            FillRoundedRect(g, RectF(rect.X + 24.0f, rect.Y + 20.0f, 34.0f, 4.0f), 2.0f, AmberColor());
        }

        DrawTextAt(g, cardTags[i], rect.X + 24.0f, rect.Y + 28.0f, 11.0f, true,
                   selected ? Rgb(255, 202, 122) : MutedColor(), TextAnchor::Left, L"Segoe UI");
        DrawTextAt(g, cardTitles[i], rect.X + 24.0f, rect.Y + 52.0f, 30.0f, true, TextColor());
        DrawTextAt(g, cardLines1[i], rect.X + 24.0f, rect.Y + 99.0f, 14.5f, false, Rgb(166, 187, 216));
        DrawTextAt(g, cardLines2[i], rect.X + 24.0f, rect.Y + 124.0f, 14.0f, false, Rgb(123, 146, 178));

        const std::wstring chipText = selected ? L"已选中 · 按 M 开始" : L"单击选择";
        const RectF chip(rect.X + 24.0f, rect.Y + 158.0f, 176.0f, 27.0f);
        FillRoundedRect(g, chip, 8.0f, selected ? Rgb(255, 184, 77, 36) : Rgb(255, 255, 255, 10));
        StrokeRoundedRect(g, chip, 8.0f, selected ? Rgb(255, 184, 77, 120) : Rgb(72, 97, 130, 120), 1.0f);
        DrawTextInRect(g, chipText, chip, 12.5f, selected, selected ? Rgb(255, 212, 146) : Rgb(160, 181, 209));

        // 模式插图复用战斗中的坦克绘制逻辑。
        const float iconX = rect.X + 314.0f;
        const float iconY = rect.Y + 118.0f;
        SolidBrush ringFill(Rgb(255, 255, 255, 6));
        g.FillEllipse(&ringFill, iconX - 42.0f, iconY - 42.0f, 84.0f, 84.0f);
        Pen ring(Rgb(255, 255, 255, 24), 1.0f);
        g.DrawEllipse(&ring, iconX - 42.0f, iconY - 42.0f, 84.0f, 84.0f);
        g.DrawLine(&ring, iconX - 49.0f, iconY, iconX - 36.0f, iconY);
        g.DrawLine(&ring, iconX + 36.0f, iconY, iconX + 49.0f, iconY);
        g.DrawLine(&ring, iconX, iconY - 49.0f, iconX, iconY - 36.0f);
        g.DrawLine(&ring, iconX, iconY + 36.0f, iconX, iconY + 49.0f);

        const TankPalette palette = i == 0 ? BotPalette() : PlayerTwoPalette();
        DrawTankShape(g, iconX, iconY, 270.0f, palette, false, 0.0f, 0.0f, 1.12f, false);
        DrawTextAt(g, i == 0 ? L"AI" : L"P2", iconX, iconY + 49.0f, 12.0f, true,
                   WithAlpha(palette.trim, 220), TextAnchor::Center, L"Segoe UI");
    }

    const std::wstring selectedName = state.selectedMode == GameMode::Ai ? L"人机对战" : L"双人对战";
    DrawTextAt(g, L"当前选择  " + selectedName + L"   ·   按 M 开始", 500.0f, 458.0f, 15.0f, true,
               Rgb(255, 203, 125), TextAnchor::Center);

    DrawButton(g, layout.settingsButton, L"游戏设置", layout.settingsButton.Contains(state.mouseX, state.mouseY), false);
    DrawButton(g, layout.exitButton, L"退出游戏", layout.exitButton.Contains(state.mouseX, state.mouseY), false);

    DrawTextAt(g, L"↑ ↓ 选择模式   ·   M 开始   ·   Q 快速双人   ·   鼠标单击选择，再次单击开始", 500.0f, 616.0f,
               14.0f, false, Rgb(150, 173, 204), TextAnchor::Center);
    DrawTextAt(g, L"v1.0", 50.0f, 650.0f, 12.0f, true, FaintColor(), TextAnchor::Left, L"Segoe UI");
    DrawTextAt(g, L"FPS  " + std::to_wstring(state.fps), 950.0f, 649.0f, 12.0f, true,
               FaintColor(), TextAnchor::Right, L"Segoe UI");
}

// 显示值、按键高亮和鼠标热区共用布局。精准窗口以毫秒存储，在界面上换算成秒。
void Renderer::DrawSettings(Graphics& g, const RenderState& state, const Settings& settings)
{
    const SettingsLayout layout = GetSettingsLayout();
    const wchar_t* playerNames[2] = { L"玩家一", L"玩家二" };

    DrawTextAt(g, L"游戏设置", 500.0f, 16.0f, 31.0f, true, TextColor(), TextAnchor::Center);
    DrawTextAt(g, L"点击按键框后按下新按键  ·  鼠标点击 − / + 调整数值  ·  修改会自动保存", 500.0f, 58.0f, 13.0f,
               false, Rgb(147, 170, 200), TextAnchor::Center);

    for (int player = 0; player < 2; ++player)
    {
        const float panelX = player == 0 ? 60.0f : 500.0f;
        const RectF panel(panelX, 82.0f, 440.0f, 274.0f);
        FillRoundedRect(g, RectF(panel.X, panel.Y + 5.0f, panel.Width, panel.Height), 13.0f, Rgb(0, 0, 0, 65));
        FillRoundedRect(g, panel, 13.0f, Rgb(12, 22, 39, 205));
        StrokeRoundedRect(g, panel, 13.0f, BorderColor(), 1.2f);

        const Color playerColor = player == 0 ? Rgb(80, 241, 213) : Rgb(255, 199, 102);
        DrawTextAt(g, playerNames[player], panelX + 24.0f, 96.0f, 20.0f, true, playerColor);
        DrawTextAt(g, L"键位绑定", panelX + 414.0f, 101.0f, 12.0f, false, MutedColor(), TextAnchor::Right);

        for (int field = 0; field < KeyFieldCount; ++field)
        {
            const UiRect& chip = layout.keyChip[player][field];
            const float rowY = chip.y;
            const bool waiting = state.waitingForKey && state.waitingPlayer == player && state.waitingField == field;
            const bool hover = chip.Contains(state.mouseX, state.mouseY);

            DrawTextAt(g, kFieldLabels[field], panelX + 24.0f, rowY + 4.0f, 15.5f, false, Rgb(195, 211, 233));

            const RectF chipRect(chip.x, chip.y, chip.w, chip.h);
            if (waiting)
            {
                const float pulse = 0.5f + 0.5f * std::sin(static_cast<float>(state.animationSeconds) * 6.0f);
                FillRoundedRect(g, chipRect, 8.0f, Rgb(255, 184, 77, 36 + static_cast<int>(pulse * 22.0f)));
                StrokeRoundedRect(g, chipRect, 8.0f, AmberColor(), 1.7f);
                DrawTextInRect(g, L"请按下新按键...", chipRect, 13.0f, true, Rgb(255, 214, 147));
            }
            else
            {
                FillRoundedRect(g, chipRect, 8.0f, hover ? Rgb(29, 48, 74) : Rgb(16, 29, 48));
                StrokeRoundedRect(g, chipRect, 8.0f, hover ? Rgb(94, 131, 174) : Rgb(53, 77, 109), 1.1f);
                DrawTextInRect(g, KeyDisplayName(settings.GetKey(player, field)), chipRect, 15.0f, true,
                               Rgb(232, 241, 254));
            }
        }
    }

    for (int i = 0; i < kSettingCount; ++i)
    {
        const auto& option = kNumericSettings[i];
        const auto& control = layout.parameters[i];
        const UiRect& rect = control.box;
        const RectF box(rect.x, rect.y, rect.w, rect.h);
        const int raw = settings.*option.value;
        std::wstring value = std::to_wstring(raw) + option.unit;
        if (option.value == &Settings::parryWindowMs)
        {
            wchar_t seconds[32] = {};
            std::swprintf(seconds, 32, L"%.2f s", SecondsFromMs(raw));
            value = seconds;
        }
        else if (option.value == &Settings::maxHealth)
            value = std::to_wstring(raw);

        FillRoundedRect(g, box, 11.0f, Rgb(12, 22, 39, 205));
        StrokeRoundedRect(g, box, 11.0f, BorderColor(), 1.0f);
        DrawTextAt(g, option.label, rect.x + 14.0f, rect.y + 14.0f, 13.5f, false, Rgb(195, 211, 233));
        DrawPlusMinusButton(g, control.minus, L"−", control.minus.Contains(state.mouseX, state.mouseY));
        DrawPlusMinusButton(g, control.plus, L"+", control.plus.Contains(state.mouseX, state.mouseY));
        const float centerX = (control.minus.x + control.minus.w + control.plus.x) * 0.5f;
        DrawTextAt(g, value, centerX, rect.y + 13.0f, 14.0f, true, AmberColor(), TextAnchor::Center, L"Segoe UI");
    }

    const UiRect& toggle = layout.pathToggle;
    const RectF pathBox(toggle.x, toggle.y, toggle.w, toggle.h);
    const bool pathHover = layout.pathToggle.Contains(state.mouseX, state.mouseY);
    FillRoundedRect(g, pathBox, 11.0f, pathHover ? Rgb(20, 36, 58) : Rgb(12, 22, 39, 205));
    StrokeRoundedRect(g, pathBox, 11.0f, pathHover ? Rgb(92, 128, 170) : BorderColor(), 1.0f);
    const RectF checkBox(78.0f, 479.0f, 20.0f, 20.0f);
    FillRoundedRect(g, checkBox, 5.0f, settings.showAiPath ? AmberColor() : Rgb(8, 16, 28));
    StrokeRoundedRect(g, checkBox, 5.0f, settings.showAiPath ? Rgb(255, 220, 163) : Rgb(70, 93, 124), 1.2f);
    if (settings.showAiPath)
        DrawCheckmark(g, checkBox, Rgb(28, 22, 10));
    DrawTextAt(g, L"显示电脑 A* 路径（仅人机）", 106.0f, 477.0f, 15.0f, false, Rgb(211, 225, 244));
    DrawTextAt(g, L"防御只挡正面 1/5 格 · AI 概率先判精准再判普通", 520.0f, 481.0f, 12.5f, false, MutedColor());

    DrawButton(g, layout.backButton, L"保存并返回", layout.backButton.Contains(state.mouseX, state.mouseY), true);
    DrawButton(g, layout.resetButton, L"恢复默认", layout.resetButton.Contains(state.mouseX, state.mouseY), false);

    std::wstring status;
    Color statusColor = MutedColor();
    if (state.waitingForKey)
    {
        const int p = ClampValue(state.waitingPlayer, 0, 1);
        const int f = ClampValue(state.waitingField, 0, KeyFieldCount - 1);
        status = L"正在等待 " + std::wstring(playerNames[p]) + L" " + kFieldLabels[f] + L" 的新按键，按 Esc 取消。";
        statusColor = Rgb(255, 205, 127);
    }
    else if (!state.settingsStatus.empty())
    {
        status = state.settingsStatus;
        statusColor = Rgb(255, 205, 127);
    }
    else
    {
        status = L"Esc 保存并返回  ·  键位冲突时会提示并保留原键位";
    }
    DrawTextAt(g, status, 500.0f, 570.0f, 13.5f, false, statusColor, TextAnchor::Center);

    DrawTextAt(g, L"键位在同一玩家内不可重复 · 所有设置立即保存到 tankwar.cfg。", 500.0f, 630.0f, 12.5f,
               false, Rgb(117, 139, 170), TextAnchor::Center);
    DrawTextAt(g, L"FPS  " + std::to_wstring(state.fps), 950.0f, 652.0f, 12.0f, true,
               FaintColor(), TextAnchor::Right, L"Segoe UI");
}

void Renderer::DrawOverlay(Graphics& g, const RenderState& state, const Settings& settings, const Game& game)
{
    const bool paused = state.screen == Screen::Paused;
    const RectF panel = paused ? RectF(245.0f, 180.0f, 510.0f, 335.0f)
                               : RectF(210.0f, 155.0f, 580.0f, 400.0f);

    SolidBrush dim(Rgb(1, 4, 10, 168));
    g.FillRectangle(&dim, 0.0f, 0.0f, static_cast<float>(kWindowWidth), static_cast<float>(kWindowHeight));

    const GraphicsState overlayState = g.Save();
    g.ScaleTransform(kUiScale, kUiScale);
    SetTextScale(kUiScale);

    FillRoundedRect(g, RectF(panel.X, panel.Y + 8.0f, panel.Width, panel.Height), 18.0f, Rgb(0, 0, 0, 110));
    FillRoundedRect(g, panel, 18.0f, Rgb(9, 17, 30, 245));
    StrokeRoundedRect(g, panel, 18.0f, Rgb(82, 115, 157), 1.5f);

    const OverlayLayout layout = GetOverlayLayout();
    const bool primaryHover = layout.primary.Contains(state.mouseX, state.mouseY);
    const bool secondaryHover = layout.secondary.Contains(state.mouseX, state.mouseY);

    if (paused)
    {
        DrawTextAt(g, L"已暂停", 500.0f, 207.0f, 40.0f, true, TextColor(), TextAnchor::Center);
        DrawTextAt(g, L"游戏逻辑已冻结，准备好后继续战斗。", 500.0f, 270.0f, 16.0f, false,
                   Rgb(162, 183, 211), TextAnchor::Center);
        DrawButton(g, layout.primary, L"继续游戏", primaryHover, true);
        DrawButton(g, layout.secondary, L"返回菜单", secondaryHover, false);
        DrawTextAt(g, L"Esc 继续   ·   R 重新开始   ·   M 返回菜单", 500.0f, 470.0f, 13.0f, false,
                   MutedColor(), TextAnchor::Center);
        DrawTextAt(g, L"提示：窗口失去焦点时游戏会自动暂停。", 500.0f, 500.0f, 12.0f, false,
                   FaintColor(), TextAnchor::Center);
    }
    else
    {
        const GameResult& result = game.Result();
        const bool aiMode = game.Mode() == GameMode::Ai;
        std::wstring title;
        std::wstring subtitle;
        Color titleColor = TextColor();

        if (result.winner == -1)
        {
            title = L"同归于尽";
            subtitle = L"双方坦克在同一场交火中被击毁";
            titleColor = Rgb(225, 233, 245);
        }
        else if (aiMode)
        {
            const bool playerWon = result.winner == 0;
            title = playerWon ? L"任务完成 · 胜利" : L"作战失败";
            subtitle = playerWon ? L"电脑坦克已被击毁，迷宫归你所有" : L"你的坦克被击毁，电脑守住了阵地";
            titleColor = playerWon ? PlayerOnePalette().trim : BotPalette().trim;
        }
        else
        {
            const bool firstWon = result.winner == 0;
            title = firstWon ? L"玩家一获胜" : L"玩家二获胜";
            subtitle = firstWon ? L"玩家二坦克被击毁" : L"玩家一坦克被击毁";
            titleColor = firstWon ? PlayerOnePalette().trim : PlayerTwoPalette().trim;
        }

        DrawTextAt(g, title, 500.0f, 190.0f, 38.0f, true, titleColor, TextAnchor::Center);
        DrawTextAt(g, subtitle, 500.0f, 250.0f, 16.0f, false, Rgb(164, 185, 213), TextAnchor::Center);

        const wchar_t* thirdLabel = aiMode ? L"电脑坦克" : L"玩家二";
        const wchar_t* statTitles[3] = { L"对局用时", L"玩家一命中 / 开火", thirdLabel };
        const std::wstring statValues[3] = {
            TimeText(result.seconds),
            std::to_wstring(result.hits[0]) + L" / " + std::to_wstring(result.shots[0]),
            std::to_wstring(result.hits[1]) + L" / " + std::to_wstring(result.shots[1])
        };

        for (int i = 0; i < 3; ++i)
        {
            const RectF card(238.0f + i * 178.0f, 292.0f, 160.0f, 70.0f);
            FillRoundedRect(g, card, 10.0f, Rgb(16, 29, 48, 235));
            StrokeRoundedRect(g, card, 10.0f, Rgb(52, 77, 109), 1.0f);
            DrawTextAt(g, statTitles[i], card.X + card.Width * 0.5f, card.Y + 11.0f, 12.0f, false,
                       MutedColor(), TextAnchor::Center);
            DrawTextAt(g, statValues[i], card.X + card.Width * 0.5f, card.Y + 37.0f, 20.0f, true,
                       Rgb(242, 247, 255), TextAnchor::Center, L"Segoe UI");
        }

        DrawButton(g, layout.primary, L"再来一局", primaryHover, true);
        DrawButton(g, layout.secondary, L"返回菜单", secondaryHover, false);
        DrawTextAt(g, L"R / Enter 再来一局   ·   M / Esc 返回菜单", 500.0f, 470.0f, 13.0f, false,
                   MutedColor(), TextAnchor::Center);
    }

    SetTextScale(1.0f);
    g.Restore(overlayState);
    (void)settings;
}

} // 命名空间 tw
