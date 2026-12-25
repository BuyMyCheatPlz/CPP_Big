#include "Renderer.h"

#include <cmath>
#include <cwchar>

#include "RenderDrawing.h"

namespace tw {

using namespace Gdiplus;
using namespace drawing;

namespace {

RectF Bounds(const UiRect& rect)
{
    return RectF(rect.x, rect.y, rect.w, rect.h);
}

bool Hovered(const UiRect& rect, const RenderState& state)
{
    return rect.Contains(state.mouseX, state.mouseY);
}

void DrawStripes(Graphics& g, float x, float y, const Color& color)
{
    SolidBrush brush(color);
    for (int i = 0; i < 3; ++i, x += 10)
    {
        const PointF stripe[] = {{x,y+17},{x+7,y},{x+13,y},{x+6,y+17}};
        g.FillPolygon(&brush, stripe, 4);
    }
}

void DrawPanel(Graphics& g, const UiRect& rect)
{
    FillRoundedRect(g, Bounds(rect), 13, Rgb(15, 26, 43, 250));
    StrokeRoundedRect(g, Bounds(rect), 13, BorderColor(), 1);
}

void DrawKeyHint(Graphics& g, const RectF& cap, const wchar_t* key, const wchar_t* action)
{
    FillRoundedRect(g, cap, 4, Rgb(24, 37, 55));
    StrokeRoundedRect(g, cap, 4, BorderColor(), 1);
    DrawTextInRect(g, key, cap, 12, true, TextColor());
    DrawTextInRect(g, action, RectF(cap.GetRight() + 9, cap.Y, 124, cap.Height), 13, false, MutedColor(), StringAlignmentNear);
}

} // 匿名命名空间

// 已选模式同时以描边和勾号标记。卡片上的坦克沿用实战中对手的颜色。
void Renderer::DrawMenu(Graphics& g, const RenderState& state)
{
    const auto layout = GetMenuLayout();
    DrawStripes(g, 56, 58, AmberColor());
    DrawTextAt(g, L"坦 克 大 战", 101, 54, 18, true, TextColor());
    DrawTextAt(g, L"TANK", 53, 78, 67, true, TextColor(), TextAnchor::Left, L"Segoe UI Black");
    DrawTextAt(g, L"WAR", 259, 78, 67, true, AmberColor(), TextAnchor::Left, L"Segoe UI Black");

    for (int i = 0; i < 2; ++i)
    {
        const UiRect& card = layout.cards[i];
        const auto mode = i == 0 ? GameMode::Ai : GameMode::TwoPlayers;
        const bool selected = state.selectedMode == mode;
        const bool hover = Hovered(card, state);
        const Color accent = selected ? AmberColor() : Rgb(96, 118, 150);
        const Color fill = selected ? Rgb(43, 39, 38, 242) : Rgb(18, 30, 49, 242);
        FillRoundedRect(g, Bounds(card), 9, fill);
        if (hover)
            FillRoundedRect(g, Bounds(card), 9, WithAlpha(accent, 25));
        StrokeRoundedRect(g, Bounds(card), 9, selected || hover ? accent : BorderColor(), selected ? 1.7f : 1.0f);

        const float cy = card.y + card.h / 2;
        const float cx = card.x + card.w - 32;
        const auto palette = i == 0 ? BotPalette() : PlayerTwoPalette();
        DrawTankShape(g, card.x + 45, cy, 45, palette, false, 0, 0, 1.13f, false);
        DrawTextAt(g, ModeName(mode), card.x + 88, card.y + 15, 20, true, TextColor());
        DrawTextAt(g, i == 0 ? L"单人挑战电脑坦克" : L"两名玩家同屏对决",
                   card.x + 88, card.y + 47, 13, false, selected ? Rgb(221, 202, 178) : MutedColor());
        if (selected)
        {
            SolidBrush dot(accent);
            g.FillEllipse(&dot, cx - 10, cy - 10, 20.0f, 20.0f);
            DrawCheckmark(g, RectF(cx - 9, cy - 9, 18, 18), Rgb(27, 27, 29));
        }
        else
        {
            Pen ring(accent, 1.5f);
            g.DrawEllipse(&ring, cx - 9, cy - 9, 18.0f, 18.0f);
        }
    }

    const auto& start = layout.startButton;
    DrawButton(g, start, L"开始对战", Hovered(start, state), true);
    const RectF shortcut(start.x + start.w - 46, start.y + 16, 27, 24);
    StrokeRoundedRect(g, shortcut, 4, Rgb(117, 74, 24, 170), 1);
    DrawButtonLabel(g, L"M", shortcut, 13, Rgb(78, 46, 13));
    DrawButton(g, layout.settingsButton, L"游戏设置", Hovered(layout.settingsButton, state), false);
    DrawButton(g, layout.exitButton, L"退出游戏", Hovered(layout.exitButton, state), false);

    Pen line(Rgb(131, 157, 189, 68));
    g.DrawLine(&line, 56, 604, 944, 604);
    DrawKeyHint(g, RectF(56, 630, 43, 24), L"↑ ↓", L"选择模式");
    DrawKeyHint(g, RectF(202, 630, 50, 24), L"Enter", L"开始对战");
    DrawKeyHint(g, RectF(354, 630, 26, 24), L"Q", L"快速双人");
    DrawTextAt(g, L"FPS  " + std::to_wstring(state.fps), 944, 633, 13, true, MutedColor(), TextAnchor::Right, L"Segoe UI");
}

// 设置表的左右两列共享动作行。等待改键时，冲突提示优先于普通操作说明。
void Renderer::DrawSettings(Graphics& g, const RenderState& state, const Settings& settings)
{
    const auto layout = GetSettingsLayout();
    const Color players[] = {PlayerOnePalette().trim, PlayerTwoPalette().trim};
    SolidBrush cover(Rgb(7, 14, 26, 210));
    g.FillRectangle(&cover, 0, 0, kUiWidth, kUiHeight);
    DrawStripes(g, 48, 50, AmberColor());
    DrawTextAt(g, L"游戏设置", 94, 36, 31, true, TextColor());
    DrawTextAt(g, L"修改后自动保存", 952, 49, 14, false, MutedColor(), TextAnchor::Right);

    const auto& keys = layout.keyPanel;
    const auto& rules = layout.rulesPanel;
    Pen divider(Rgb(44, 62, 84));
    for (const UiRect& panel : {keys, rules})
    {
        DrawPanel(g, panel);
        g.DrawLine(&divider, panel.x + 26, panel.y + 56, panel.x + panel.w - 26, panel.y + 56);
    }
    DrawTextAt(g, L"键位绑定", keys.x + 26, keys.y + 15, 19, true, TextColor());
    DrawTextAt(g, L"点击按键框后按下新键", keys.x + keys.w - 26, keys.y + 21, 12, false, MutedColor(), TextAnchor::Right);
    DrawTextAt(g, L"操作", keys.x + 26, keys.y + 73, 14, true, MutedColor());
    for (int player = 0; player < 2; ++player)
    {
        const auto& first = layout.keyChip[player][0];
        DrawTextAt(g, player ? L"P2  玩家二" : L"P1  玩家一", first.x + first.w / 2, keys.y + 73, 14, true,
                   players[player], TextAnchor::Center);
        for (int field = 0; field < KeyFieldCount; ++field)
        {
            const auto& chip = layout.keyChip[player][field];
            if (player == 0)
                DrawTextInRect(g, kFieldLabels[field], RectF(keys.x + 26, chip.y, 80, chip.h), 15, false, TextColor(), StringAlignmentNear);
            const bool waiting = state.waitingForKey && state.waitingPlayer == player && state.waitingField == field;
            const bool hover = Hovered(chip, state);
            const int alpha = 42 + static_cast<int>(12 * std::sin(state.animationSeconds * 5));
            const auto tint = players[player];
            FillRoundedRect(g, Bounds(chip), 6, waiting || hover ? WithAlpha(tint, waiting ? alpha : 24) : Rgb(24, 39, 60));
            StrokeRoundedRect(g, Bounds(chip), 6, waiting || hover ? tint : BorderColor(), 1);
            DrawTextInRect(g, waiting ? L"请按新键…" : KeyCaption(settings, player, field), Bounds(chip),
                           waiting ? 13.0f : 15.0f, true, waiting ? tint : TextColor());
        }
    }

    DrawTextAt(g, L"对战规则", rules.x + 26, rules.y + 15, 19, true, TextColor());
    DrawTextAt(g, L"点击 − / + 调整数值", rules.x + rules.w - 26, rules.y + 21, 12, false, MutedColor(), TextAnchor::Right);
    for (int i = 0; i < kSettingCount; ++i)
    {
        const auto& option = kNumericSettings[i];
        const auto& control = layout.parameters[i];
        const auto& row = control.box;
        const int value = settings.*option.value;
        DrawTextInRect(g, option.label, Bounds(row), 15, false, TextColor(), StringAlignmentNear);
        DrawPlusMinusButton(g, control.minus, L"−", Hovered(control.minus, state));
        DrawPlusMinusButton(g, control.plus, L"+", Hovered(control.plus, state));
        const float start = control.minus.x + control.minus.w;
        DrawTextInRect(g, std::to_wstring(value) + option.unit, RectF(start, row.y, control.plus.x - start, row.h),
                       15, true, AmberColor());
    }

    const UiRect& toggle = layout.pathToggle;
    const bool enabled = settings.showAiPath;
    const bool hover = Hovered(toggle, state);
    g.DrawLine(&divider, toggle.x, toggle.y - 9, toggle.x + toggle.w, toggle.y - 9);
    DrawTextInRect(g, L"显示电脑 A* 路径", Bounds(toggle), 15, false, hover ? AmberColor() : TextColor(), StringAlignmentNear);
    DrawTextAt(g, L"仅人机对战", toggle.x + 142, toggle.y + 14, 12, false, MutedColor());
    const RectF track(toggle.x + toggle.w - 44, toggle.y + 10, 44, 24);
    FillRoundedRect(g, track, 12, enabled ? players[0] : Rgb(58, 76, 101));
    if (hover)
        StrokeRoundedRect(g, track, 12, TextColor(), 1);
    SolidBrush knob(enabled ? Rgb(10, 36, 43) : TextColor());
    g.FillEllipse(&knob, track.X + (enabled ? 24 : 4), track.Y + 4, 16.0f, 16.0f);

    DrawButton(g, layout.resetButton, L"恢复默认", Hovered(layout.resetButton, state), false);
    DrawButton(g, layout.backButton, L"保存并返回", Hovered(layout.backButton, state), true);
    DrawKeyHint(g, RectF(48, 599, 40, 24), L"Esc", state.waitingForKey ? L"取消改键" : L"保存并返回");
    const std::wstring hint = state.waitingForKey ? L"请按下新键，同一玩家的键位不能重复。" : L"同一玩家的键位不能重复。";
    DrawTextAt(g, state.settingsStatus.empty() ? hint : state.settingsStatus, 207, 601, 13, false,
               state.settingsStatus.empty() && !state.waitingForKey ? MutedColor() : AmberColor());
}

// 暂停时显示当前生命，结束后切换成命中数和开火数。双方在弹窗中的位置与战斗状态栏一致。
void Renderer::DrawOverlay(Graphics& g, const RenderState& state, const Settings&, const Game& game)
{
    const bool paused = state.screen == Screen::Paused;
    const bool ai = game.Mode() == GameMode::Ai;
    const auto& result = game.Result();
    const auto layout = GetOverlayLayout();
    const auto& panel = layout.panel;
    const float center = panel.x + panel.w / 2;
    const float top = panel.y;
    const auto saved = g.Save();
    g.ScaleTransform(kUiScale, kUiScale);
    SetTextScale(kUiScale);
    SolidBrush dim(Rgb(3, 8, 18, 183));
    g.FillRectangle(&dim, 0, 0, kUiWidth, kUiHeight);
    DrawPanel(g, panel);

    std::wstring title = L"对战暂停";
    Color accent = AmberColor();
    if (!paused)
    {
        if (result.winner < 0)
        {
            title = L"双方平局";
            accent = TextColor();
        }
        else
        {
            title = ai ? (result.winner == 0 ? L"对战胜利" : L"对战失败")
                       : (result.winner == 0 ? L"玩家一获胜" : L"玩家二获胜");
            accent = PaletteFor(result.winner, game).trim;
        }
    }
    FillRoundedRect(g, RectF(center - 32, top, 64, 4), 2, accent);
    DrawTextAt(g, ModeName(game.Mode()), center, top + 23, 14, true, MutedColor(), TextAnchor::Center);
    DrawTextAt(g, title, center, top + 48, 33, true, paused ? TextColor() : accent, TextAnchor::Center);
    const RectF stats(panel.x + 34, top + 114, panel.w - 68, 79);
    FillRoundedRect(g, stats, 8, Rgb(8, 17, 31));
    Pen rule(BorderColor());
    for (int i = 0; i < 3; ++i)
    {
        const float x = stats.X + (i + 0.5f) * stats.Width / 3;
        std::wstring label = L"对局用时";
        std::wstring value = TimeText(paused ? game.Elapsed() : result.seconds);
        Color color = TextColor();
        if (i != 1)
        {
            const int player = i == 0 ? 0 : 1;
            const Tank& tank = game.GetTank(player);
            color = PaletteFor(player, game).trim;
            label = player == 0 ? L"P1" : (ai ? L"AI" : L"P2");
            label += paused ? L"  剩余生命" : L"  命中 / 开火";
            value = paused ? std::to_wstring(tank.hp) + L" / " + std::to_wstring(tank.maxHp)
                           : std::to_wstring(result.hits[player]) + L" / " + std::to_wstring(result.shots[player]);
            const float edge = x + (player == 0 ? 1 : -1) * stats.Width / 6;
            g.DrawLine(&rule, edge, stats.Y + 19, edge, stats.GetBottom() - 19);
        }
        DrawTextAt(g, label, x, stats.Y + 13, 13, false, MutedColor(), TextAnchor::Center);
        DrawTextAt(g, value, x, stats.Y + 35, 21, true, color, TextAnchor::Center, L"Segoe UI");
    }
    DrawButton(g, layout.primary, paused ? L"继续游戏" : L"再来一局", Hovered(layout.primary, state), true);
    DrawButton(g, layout.secondary, L"返回菜单", Hovered(layout.secondary, state), false);
    DrawTextAt(g, paused ? L"Esc  继续     ·     R  重新开始     ·     M  返回菜单"
                         : L"R / Enter  再来一局     ·     M / Esc  返回菜单",
               center, top + 284, 13, false, MutedColor(), TextAnchor::Center);
    SetTextScale(1);
    g.Restore(saved);
}

} // 命名空间 tw
