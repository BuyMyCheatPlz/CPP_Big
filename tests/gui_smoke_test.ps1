# 验证真实窗口的菜单、对局、暂停和设置操作。
# 完整模式额外按住移动键并测试开火和防御。
# 截图保存在 build/tmp 下，供人工核对。

param([switch]$WindowOnly)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class NativeGuiTest {
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr hwnd, IntPtr hdc, uint flags);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hwnd, out RECT rect);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hwnd);
    [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hwnd, int command);
    [DllImport("user32.dll")] public static extern IntPtr SendMessage(IntPtr hwnd, uint msg, IntPtr wParam, IntPtr lParam);
    [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr hwnd, uint msg, IntPtr wParam, IntPtr lParam);
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern void mouse_event(uint flags, uint dx, uint dy, uint data, UIntPtr extra);
}
"@

[NativeGuiTest]::SetProcessDPIAware() | Out-Null
$root = Split-Path -Parent $PSScriptRoot
$outDir = Join-Path $root 'build\tmp'
$runDir = Join-Path $outDir ('gui-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force -Path $runDir | Out-Null
# 每次运行使用独立副本，即使测试意外中断也不会覆盖玩家配置。
$exe = Join-Path $runDir 'TankWar.exe'
$cfg = Join-Path $runDir 'tankwar.cfg'
Copy-Item -LiteralPath (Join-Path $root 'bin\TankWar.exe') -Destination $exe
Copy-Item -LiteralPath (Join-Path $root 'bin\assets') -Destination $runDir -Recurse

function Send-GameKeyDown($process, [byte]$key) {
    if ($process.HasExited -or $process.MainWindowHandle -eq [IntPtr]::Zero -or
        [NativeGuiTest]::GetForegroundWindow() -ne $process.MainWindowHandle) {
        throw 'Game does not have keyboard focus'
    }
    [NativeGuiTest]::keybd_event($key, 0, 0, [UIntPtr]::Zero)
}

function Start-Game {
    $p = Start-Process -FilePath $exe -WorkingDirectory $runDir -PassThru
    for ($i = 0; $i -lt 50; $i++) {
        Start-Sleep -Milliseconds 100
        $p.Refresh()
        if ($p.MainWindowHandle -ne [IntPtr]::Zero) { break }
    }
    if ($p.HasExited -or $p.MainWindowHandle -eq [IntPtr]::Zero) {
        if (-not $p.HasExited) { $p.Kill() }
        throw 'TankWar window was not created'
    }
    Start-Sleep -Milliseconds 900
    return $p
}

function Capture-Window($process, $name) {
    $hwnd = $process.MainWindowHandle
    $rect = New-Object NativeGuiTest+RECT
    [NativeGuiTest]::GetWindowRect($hwnd, [ref]$rect) | Out-Null
    $w = $rect.Right - $rect.Left
    $h = $rect.Bottom - $rect.Top
    $bmp = New-Object System.Drawing.Bitmap($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $hdc = $g.GetHdc()
    $ok = [NativeGuiTest]::PrintWindow($hwnd, $hdc, 2)
    $g.ReleaseHdc($hdc)
    $g.Dispose()
    $path = Join-Path $outDir $name
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
    if (-not $ok) { throw "Failed to capture $name" }
    Write-Output "capture $name -> $ok ${w}x${h}"
}

function Click-Client($process, [int]$x, [int]$y) {
    $hwnd = $process.MainWindowHandle
    $lParam = [IntPtr](($y -shl 16) -bor ($x -band 0xFFFF))
    [NativeGuiTest]::SendMessage($hwnd, 0x0200, [IntPtr]0, $lParam) | Out-Null
    [NativeGuiTest]::SendMessage($hwnd, 0x0201, [IntPtr]1, $lParam) | Out-Null
    Start-Sleep -Milliseconds 60
    [NativeGuiTest]::SendMessage($hwnd, 0x0202, [IntPtr]0, $lParam) | Out-Null
}

function Send-Key($process, [int]$vk, [int]$holdMs = 60) {
    $hwnd = $process.MainWindowHandle
    [NativeGuiTest]::PostMessage($hwnd, 0x0100, [IntPtr]$vk, [IntPtr]1) | Out-Null
    Start-Sleep -Milliseconds $holdMs
    [NativeGuiTest]::PostMessage($hwnd, 0x0101, [IntPtr]$vk, [IntPtr]0xC0000001) | Out-Null
}

$p = Start-Game
try {
    [NativeGuiTest]::ShowWindow($p.MainWindowHandle, 9) | Out-Null
    if (-not $WindowOnly) { [NativeGuiTest]::SetForegroundWindow($p.MainWindowHandle) | Out-Null }
    Start-Sleep -Milliseconds 300
    Capture-Window $p 'gui_menu.png'

    # 按 M 启动默认的人机对战。
    Send-Key $p 0x4D
    Start-Sleep -Milliseconds 600
    Capture-Window $p 'gui_game_started.png'

    if (-not $WindowOnly) {
        # 通过系统键盘状态模拟按住 W 时点按 Q。
        Send-GameKeyDown $p 0x57
        try {
            Start-Sleep -Milliseconds 650
            Send-GameKeyDown $p 0x51
            try { Start-Sleep -Milliseconds 120 }
            finally { [NativeGuiTest]::keybd_event(0x51, 0, 2, [UIntPtr]::Zero) }
            Start-Sleep -Milliseconds 100
        }
        finally { [NativeGuiTest]::keybd_event(0x57, 0, 2, [UIntPtr]::Zero) }
        Start-Sleep -Milliseconds 200
        Capture-Window $p 'gui_game_after_input.png'
    }
    # 用 Esc 暂停，再点击缩放后的继续按钮。
    Send-Key $p 0x1B
    Start-Sleep -Milliseconds 300
    Capture-Window $p 'gui_pause.png'
    Click-Client $p 508 540
    Start-Sleep -Milliseconds 250
    Capture-Window $p 'gui_resumed.png'
}
finally {
    if ($p -and -not $p.HasExited) { $p.CloseMainWindow() | Out-Null; Start-Sleep -Milliseconds 300 }
    if ($p -and -not $p.HasExited) { $p.Kill() }
}
Start-Sleep -Milliseconds 300
if (Test-Path -LiteralPath $cfg) { Remove-Item -LiteralPath $cfg -Force }

# 第二轮从菜单进入设置，检查改键和数值调整能否持久保存。
$p2 = Start-Game
try {
    if (-not $WindowOnly) { [NativeGuiTest]::SetForegroundWindow($p2.MainWindowHandle) | Out-Null }
    Click-Client $p2 187 672
    Start-Sleep -Milliseconds 350
    Capture-Window $p2 'gui_settings.png'

    # 反弹次数加一，默认值应从 28 变为 29。
    Click-Client $p2 1181 388
    Start-Sleep -Milliseconds 250
    Capture-Window $p2 'gui_settings_after_bounce.png'

    # 把玩家一的防御键改为 G，开火键改为 F。
    Click-Client $p2 309 645
    Start-Sleep -Milliseconds 150
    # 先试用已绑定的 W，确认冲突后仍能继续改键。
    Send-Key $p2 0x57
    Start-Sleep -Milliseconds 180
    Capture-Window $p2 'gui_key_conflict.png'
    Send-Key $p2 0x47
    Start-Sleep -Milliseconds 200

    Click-Client $p2 309 579
    Start-Sleep -Milliseconds 150
    Send-Key $p2 0x46
    Start-Sleep -Milliseconds 250
    Capture-Window $p2 'gui_settings_after_bind.png'

    Click-Client $p2 1127 794
    Start-Sleep -Milliseconds 350
    Capture-Window $p2 'gui_menu_after_settings.png'

    # 点击独立的开始按钮，检查改键后的底栏和进入双人模式的过程。
    Click-Client $p2 311 588
    Start-Sleep -Milliseconds 500
    Capture-Window $p2 'gui_rebound_hud.png'
    if (-not $WindowOnly) {
        # 进入对战，验证新的开火键 F。
        Send-GameKeyDown $p2 0x46
        try { Start-Sleep -Milliseconds 150 }
        finally { [NativeGuiTest]::keybd_event(0x46, 0, 2, [UIntPtr]::Zero) }
        Start-Sleep -Milliseconds 250
        Capture-Window $p2 'gui_game_rebound_fire.png'

        # 按住新的防御键并截取护盾画面。
        Send-GameKeyDown $p2 0x47
        try {
            Start-Sleep -Milliseconds 300
            Capture-Window $p2 'gui_game_guard.png'
        }
        finally { [NativeGuiTest]::keybd_event(0x47, 0, 2, [UIntPtr]::Zero) }
    }
    else {
        Send-Key $p2 0x1B
        Click-Client $p2 792 540
        Click-Client $p2 311 458
        Capture-Window $p2 'gui_pvp_selected.png'
        Click-Client $p2 311 588
        Start-Sleep -Milliseconds 250
        Capture-Window $p2 'gui_pvp_started.png'
    }
}
finally {
    if ($p2 -and -not $p2.HasExited) { $p2.CloseMainWindow() | Out-Null; Start-Sleep -Milliseconds 300 }
    if ($p2 -and -not $p2.HasExited) { $p2.Kill() }
}
Start-Sleep -Milliseconds 300
$actual = Get-Content -LiteralPath $cfg
foreach ($entry in 'P1Fire=70','P1Guard=71','MaxBounces=29','MaxHealth=100','ParryWindowMs=200',
                   'AIGuardPercent=70','AIParryPercent=20','FireIntervalMs=250') {
    if ($actual -notcontains $entry) { throw "Missing setting $entry" }
}
if ($WindowOnly) { Write-Output 'Skipped foreground movement, firing and guard input.' }
Write-Output 'GUI smoke test complete.'
