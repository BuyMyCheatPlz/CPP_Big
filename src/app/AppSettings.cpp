#include "App.h"

#include "render/UiLayout.h"

namespace tw {

void App::LoadSettings()
{
    configPath_ = ExeDirectory() + L"\\tankwar.cfg";
    settings_ = Settings::Defaults();
    settings_.Load(configPath_);
}

bool App::SaveSettings()
{
    return !configPath_.empty() && settings_.Save(configPath_);
}

void App::SaveAndNotify(const std::wstring& message)
{
    SetStatus(SaveSettings() ? message : L"本次设置已生效，写入配置文件失败。");
}

void App::SetStatus(const std::wstring& status)
{
    status_ = status;
}

// 同一玩家的六个动作不能共用键位。校验失败时保留原绑定，继续等待下一次按键。
bool App::BindKey(UINT key)
{
    if (!settings_.CanBind(waitingPlayer_, waitingField_, key))
    {
        SetStatus(L"按键冲突或不可用，请按其他键。");
        return false;
    }

    settings_.SetKey(waitingPlayer_, waitingField_, key);
    waitingForKey_ = false;
    SaveAndNotify(std::wstring(waitingPlayer_ == 0 ? L"已设置：玩家一 " : L"已设置：玩家二 ") +
                  kFieldLabels[waitingField_] + L" = " + KeyDisplayName(key) + L"。");
    waitingPlayer_ = -1;
    waitingField_ = -1;
    return true;
}

// 按布局顺序查找命中的控件。数值项用同一索引取得字段、步长和边界，避免显示与实际改动不一致。
void App::OnSettingsClick(float x, float y)
{
    const SettingsLayout layout = GetSettingsLayout();
    for (int player = 0; player < 2; ++player)
    {
        for (int field = 0; field < KeyFieldCount; ++field)
        {
            if (layout.keyChip[player][field].Contains(x, y))
            {
                waitingForKey_ = true;
                waitingPlayer_ = player;
                waitingField_ = field;
                status_.clear();
                return;
            }
        }
    }

    if (layout.backButton.Contains(x, y))
    {
        SaveSettings();
        GoToMenu();
        return;
    }
    if (layout.resetButton.Contains(x, y))
    {
        settings_ = Settings::Defaults();
        SaveAndNotify(L"已恢复默认设置。");
        return;
    }
    if (layout.pathToggle.Contains(x, y))
    {
        settings_.showAiPath = !settings_.showAiPath;
        SaveAndNotify(settings_.showAiPath ? L"已开启 A* 路径显示。" : L"已关闭 A* 路径显示。");
        return;
    }
    for (int i = 0; i < kSettingCount; ++i)
    {
        const int adjustment = layout.parameters[i].Adjustment(x, y);
        if (adjustment == 0)
            continue;
        const auto& option = kNumericSettings[i];
        int& value = settings_.*option.value;
        value = option.range.Clamp(value + adjustment * option.range.step);
        SaveAndNotify(std::wstring(option.label) + L"已调整为 " + std::to_wstring(value) + option.unit + L"。");
        return;
    }
}

} // 命名空间 tw
