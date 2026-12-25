#include <windows.h>
#include <shellapi.h>
#include <objidl.h>
#include <gdiplus.h>

#include <string>

#include "app/App.h"
#include "common/GameTypes.h"
#include "testing/SelfTest.h"

// 程序有三条启动路径。自测在初始化图形库前返回，截图和交互模式共用 GDI+。
// App 在局部作用域内析构，确保位图等图形资源先于 GDI+ 释放。
int APIENTRY wWinMain(HINSTANCE instance, HINSTANCE, PWSTR, int showCommand)
{
    int argumentCount = 0;
    LPWSTR* arguments = ::CommandLineToArgvW(::GetCommandLineW(), &argumentCount);
    std::wstring command;
    std::wstring captureDirectory;
    if (arguments)
    {
        if (argumentCount > 1)
            command = arguments[1];
        if (argumentCount > 2)
            captureDirectory = arguments[2];
        ::LocalFree(arguments);
    }

    if (command == L"--selftest")
    {
        const std::wstring report = tw::ExeDirectory() + L"\\selftest_report.txt";
        return RunSelfTests(report) ? 0 : 1;
    }

    ::SetProcessDPIAware();

    Gdiplus::GdiplusStartupInput startupInput;
    ULONG_PTR gdiplusToken = 0;
    if (Gdiplus::GdiplusStartup(&gdiplusToken, &startupInput, nullptr) != Gdiplus::Ok)
        return 1;

    int result = 1;
    {
        tw::App app;
        if (command == L"--capture")
        {
            if (!captureDirectory.empty())
                result = app.CaptureScreens(captureDirectory) ? 0 : 1;
        }
        else
        {
            result = app.Run(instance, showCommand);
        }
    }

    Gdiplus::GdiplusShutdown(gdiplusToken);
    return result;
}
