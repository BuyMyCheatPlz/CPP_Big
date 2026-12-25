#include "GameTypes.h"

#include <charconv>
#include <cstdio>
#include <cstring>
#include <cwchar>
#include <string_view>

namespace tw {

UINT Settings::GetKey(int player, int field) const
{
    if (player < 0 || player >= 2)
        return 0;
    switch (field)
    {
    case KeyUp: return up[player];
    case KeyDown: return down[player];
    case KeyLeft: return left[player];
    case KeyRight: return right[player];
    case KeyFire: return fire[player];
    case KeyGuard: return guard[player];
    default: return 0;
    }
}

void Settings::SetKey(int player, int field, UINT key)
{
    if (player < 0 || player >= 2)
        return;
    switch (field)
    {
    case KeyUp: up[player] = key; break;
    case KeyDown: down[player] = key; break;
    case KeyLeft: left[player] = key; break;
    case KeyRight: right[player] = key; break;
    case KeyFire: fire[player] = key; break;
    case KeyGuard: guard[player] = key; break;
    default: break;
    }
}

// 界面改键和配置加载共用这条规则。Esc 保留给菜单，重复键只在同一玩家内检查。
bool Settings::CanBind(int player, int field, UINT key) const
{
    if (player < 0 || player >= 2 || field < 0 || field >= KeyFieldCount ||
        key == VK_ESCAPE || key < 1 || key > 0xFE)
        return false;
    for (int other = 0; other < KeyFieldCount; ++other)
        if (field != other && GetKey(player, other) == key)
            return false;
    return true;
}

void Settings::Validate()
{
    const Settings defaults;
    for (int player = 0; player < 2; ++player)
    {
        for (int field = 0; field < KeyFieldCount; ++field)
        {
            if (CanBind(player, field, GetKey(player, field)))
                continue;

            // 只恢复一个键可能与其他自定义键冲突，因此只重置这位玩家的整套绑定。
            for (int f = 0; f < KeyFieldCount; ++f)
                SetKey(player, f, defaults.GetKey(player, f));
            break;
        }
    }
    for (const auto& option : kNumericSettings)
        this->*option.value = option.range.Clamp(this->*option.value);
}

namespace {

constexpr const char* kKeyNames[][KeyFieldCount] = {
    {"P1Up", "P1Down", "P1Left", "P1Right", "P1Fire", "P1Guard"},
    {"P2Up", "P2Down", "P2Left", "P2Right", "P2Fire", "P2Guard"}
};

// 要求整段数值都能解析，防止把带单位的残缺内容或溢出整数误当作合法配置。
void ReadSetting(Settings& settings, std::string_view line)
{
    const auto equal = line.find('=');
    if (equal == std::string_view::npos)
        return;

    const auto name = line.substr(0, equal);
    auto raw = line.substr(equal + 1);
    const auto first = raw.find_first_not_of(" \t");
    if (first == std::string_view::npos)
        return;
    raw = raw.substr(first, raw.find_last_not_of(" \t") - first + 1);
    int value = 0;
    const auto end = raw.data() + raw.size();
    const auto parsed = std::from_chars(raw.data(), end, value);
    if (parsed.ec != std::errc{} || parsed.ptr != end || value < 0)
        return;

    for (const auto& option : kNumericSettings)
    {
        if (name == option.name)
        {
            settings.*option.value = value;
            return;
        }
    }
    if (name == "ShowAiPath" && value <= 1)
        settings.showAiPath = value != 0;
    for (int player = 0; player < 2; ++player)
        for (int field = 0; field < KeyFieldCount; ++field)
            if (name == kKeyNames[player][field])
                settings.SetKey(player, field, static_cast<UINT>(value));
}

} // 匿名命名空间

// 从默认值构造候选配置，等所有键读完再校验，允许同一文件内交换两个动作的键位。
// 文件读取或关闭失败时不覆盖当前设置。
bool Settings::Load(const std::wstring& path)
{
    FILE* file = ::_wfopen(path.c_str(), L"rt");
    if (!file)
        return false;

    Settings candidate;
    char line[256] = {};
    while (std::fgets(line, sizeof(line), file))
    {
        if (!std::strchr(line, '\n') && !std::feof(file))
        {
            int ch;
            do { ch = std::fgetc(file); } while (ch != EOF && ch != '\n');
            continue;
        }
        ReadSetting(candidate, std::string_view(line, std::strcspn(line, "\r\n")));
    }
    const bool readOk = !std::ferror(file);
    if (std::fclose(file) != 0 || !readOk)
        return false;

    candidate.Validate();
    *this = candidate;
    return true;
}

bool Settings::Save(const std::wstring& path) const
{
    // 先写同目录临时文件，写入或关闭失败时保留原有配置。
    const std::wstring temporary = path + L".tmp." + std::to_wstring(::GetCurrentProcessId());
    FILE* file = ::_wfopen(temporary.c_str(), L"wt");
    if (!file)
        return false;

    Settings checked = *this;
    checked.Validate();
    std::fputs("# Tank War configuration\n", file);
    for (int player = 0; player < 2; ++player)
        for (int field = 0; field < KeyFieldCount; ++field)
            std::fprintf(file, "%s=%u\n", kKeyNames[player][field], checked.GetKey(player, field));
    for (const auto& option : kNumericSettings)
        std::fprintf(file, "%s=%d\n", option.name, checked.*option.value);
    std::fprintf(file, "ShowAiPath=%d\n", checked.showAiPath ? 1 : 0);
    const bool writeOk = !std::ferror(file);
    if (std::fclose(file) == 0 && writeOk &&
        ::MoveFileExW(temporary.c_str(), path.c_str(), MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH))
        return true;

    ::DeleteFileW(temporary.c_str());
    return false;
}

std::wstring KeyDisplayName(UINT vk)
{
    switch (vk)
    {
    case VK_UP: return L"↑";
    case VK_DOWN: return L"↓";
    case VK_LEFT: return L"←";
    case VK_RIGHT: return L"→";
    case VK_RETURN: return L"Enter";
    case VK_SPACE: return L"空格";
    case VK_ESCAPE: return L"Esc";
    case VK_TAB: return L"Tab";
    case VK_BACK: return L"Backspace";
    case VK_DELETE: return L"Delete";
    case VK_INSERT: return L"Insert";
    case VK_HOME: return L"Home";
    case VK_END: return L"End";
    case VK_PRIOR: return L"PageUp";
    case VK_NEXT: return L"PageDown";
    case VK_SHIFT:
    case VK_LSHIFT:
    case VK_RSHIFT: return L"Shift";
    case VK_CONTROL:
    case VK_LCONTROL:
    case VK_RCONTROL: return L"Ctrl";
    case VK_MENU:
    case VK_LMENU:
    case VK_RMENU: return L"Alt";
    default:
        break;
    }

    if (vk >= 'A' && vk <= 'Z')
        return std::wstring(1, static_cast<wchar_t>(vk));
    if (vk >= '0' && vk <= '9')
        return std::wstring(1, static_cast<wchar_t>(vk));

    wchar_t buffer[16] = {};
    std::swprintf(buffer, 16, L"0x%02X", vk);
    return buffer;
}

std::wstring ExeDirectory()
{
    wchar_t path[MAX_PATH] = {};
    const DWORD length = ::GetModuleFileNameW(nullptr, path, MAX_PATH);
    if (length == 0)
        return L".";

    std::wstring result(path, length);
    const std::size_t slash = result.find_last_of(L"\\/");
    if (slash == std::wstring::npos)
        return L".";
    return result.substr(0, slash);
}

std::wstring FindGameFile(const std::wstring& relativePath)
{
    const std::wstring exeDir = ExeDirectory();
    const std::wstring candidates[] = {
        exeDir + L"\\" + relativePath,
        exeDir + L"\\..\\" + relativePath,
        exeDir + L"\\..\\..\\" + relativePath
    };

    for (const std::wstring& candidate : candidates)
    {
        if (::GetFileAttributesW(candidate.c_str()) != INVALID_FILE_ATTRIBUTES)
            return candidate;
    }

    // 从开发环境直接启动时，可在进程工作目录中继续查找资源。
    wchar_t cwd[MAX_PATH] = {};
    if (::GetCurrentDirectoryW(MAX_PATH, cwd) != 0)
    {
        std::wstring candidate = std::wstring(cwd) + L"\\" + relativePath;
        if (::GetFileAttributesW(candidate.c_str()) != INVALID_FILE_ATTRIBUTES)
            return candidate;
    }
    return exeDir + L"\\" + relativePath;
}

} // 命名空间 tw
