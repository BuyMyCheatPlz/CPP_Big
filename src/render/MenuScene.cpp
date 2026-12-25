#include "Renderer.h"

#include <cmath>
#include <initializer_list>
#include <random>

#include "RenderDrawing.h"

namespace tw {

using namespace Gdiplus;
using namespace drawing;

namespace {

// 插画在初始化时分层绘制。整数坐标均为逻辑像素，颜色按十六进制 RGB 书写。
void Silhouette(Graphics& g, unsigned rgb, std::initializer_list<Point> points)
{
    SolidBrush brush(Color(0xff000000u | rgb));
    g.FillPolygon(&brush, points.begin(), static_cast<int>(points.size()));
}

void Block(Graphics& g, unsigned rgb, int x, int y, int w, int h)
{
    SolidBrush brush(Color(0xff000000u | rgb));
    g.FillRectangle(&brush, x, y, w, h);
}

void Disc(Graphics& g, Color color, int x, int y, int radius)
{
    SolidBrush brush(color);
    g.FillEllipse(&brush, x - radius, y - radius, radius * 2, radius * 2);
}

void DrawSky(Graphics& g, std::mt19937& random)
{
    const RectF sky(0, 0, kUiWidth, kUiHeight);
    LinearGradientBrush dusk(sky, Rgb(13, 28, 52), Rgb(255, 161, 88), LinearGradientModeVertical);
    const Color colors[] = {Rgb(11, 26, 49), Rgb(53, 72, 110), Rgb(188, 99, 98),
                            Rgb(255, 156, 82), Rgb(255, 203, 118)};
    const float stops[] = {0, 0.23f, 0.44f, 0.57f, 1};
    dusk.SetInterpolationColors(colors, stops, 5);
    g.FillRectangle(&dusk, sky);
    for (int i = 0; i < 105; ++i)
    {
        const int x = random() % kUiWidth;
        const int y = random() % 180;
        Block(g, i % 4 ? 0x7b849d : 0xffd6ac, x, y, 1, 1);
    }

    // 在远山后叠出落日的光晕，再用剪裁绘制日面渐变。
    for (int r = 260; r > 130; r -= 5)
        Disc(g, Rgb(255, 138, 64, 6), 769, 271, r);
    GraphicsPath sun;
    sun.AddEllipse(639, 141, 260, 260);
    LinearGradientBrush light(RectF(639, 140, 260, 262), Rgb(255, 243, 172), Rgb(255, 123, 53), LinearGradientModeVertical);
    g.FillPath(&light, &sun);

    // 云层在日面前断开，给炮管轮廓留出亮色区域。
    Silhouette(g, 0x384561, {{377,135},{497,119},{522,122},{557,117},{628,139},{684,146},{431,146}});
    Silhouette(g, 0x555471, {{415,166},{552,158},{641,174},{712,180},{540,181}});
    Silhouette(g, 0x935e70, {{327,192},{504,179},{620,201},{746,208},{497,208}});
    Silhouette(g, 0xed8662, {{491,208},{713,208},{623,212}});
    Silhouette(g, 0x384561, {{828,133},{899,120},{944,94},{1000,82},{1000,133}});
    Silhouette(g, 0x75586c, {{792,166},{875,156},{945,131},{1000,128},{1000,160}});
    Silhouette(g, 0xcf7363, {{850,189},{961,174},{1000,160},{1000,189}});
    Silhouette(g, 0xf18a5b, {{712,245},{889,231},{1000,201},{1000,242}});
    for (int i = 0; i < 48; ++i)
    {
        const int x = 470 + random() % 550;
        const int y = 180 + random() % 140;
        if (x < 645 || x > 854)
            Block(g, y < 230 ? 0xee9771 : 0xffb464, x, y, 10 + random() % 90, 1);
    }
    for (const auto& p : {Point(619,103), Point(648,95), Point(660,110), Point(608,119)})
        Silhouette(g, 0x101c32, {{p.X-8,p.Y-3},{p.X,p.Y},{p.X+7,p.Y-5},{p.X,p.Y+3}});
}

void DrawRidges(Graphics& g, std::mt19937& random)
{
    Silhouette(g, 0xbc6262, {{310,525},{310,313},{443,275},{519,309},{559,280},{594,298},{680,334},
                              {732,321},{819,362},{918,291},{937,299},{1000,245},{1000,525}});
    Silhouette(g, 0x814e62, {{332,524},{332,290},{507,254},{526,246},{555,276},{572,280},{651,343},
                              {774,402},{867,363},{924,327},{955,316},{1000,283},{1000,524}});
    Silhouette(g, 0xf38a60, {{526,246},{555,276},{572,280},{651,343},{554,286},{566,300},{524,269}});
    Silhouette(g, 0x533f5c, {{347,554},{347,259},{471,284},{551,364},{651,403},{847,448},{1000,338},{1000,554}});
    // 两层针叶林的树高和明度随景深变化。独立随机源使截图稳定，也不改变迷宫种子。
    for (int layer = 0; layer < 2; ++layer)
    {
        const unsigned ink = layer == 0 ? 0x39334e : 0x19223a;
        for (int x = 355; x <= kUiWidth + 16; x += 4 + random() % 9)
        {
            const int y = 562 - std::abs(x - 743) / 2 + layer * 38;
            const int height = 30 + random() % (42 + layer * 53);
            Block(g, ink, x - 1, y - height, 2, height);
            for (int i = 0; i < 6; ++i)
            {
                const int top = y - height + height * i / 9;
                const int base = top + height / 3;
                const int w = height * (5 + 2 * i) / 100;
                Silhouette(g, ink, {{x,top},{x-w,base},{x,base-4},{x+w,base}});
            }
            Block(g, ink, x - 6, y - 16, 16, 210);
        }
    }
}

// 履带和负重轮共用车体局部坐标，地平线位于 y = 0。
void DrawTracks(Graphics& g)
{
    Silhouette(g, 0x090e1b, {{5,-94},{441,-94},{432,-54},{377,0},{55,0},{11,-43}});
    Pen track(Rgb(50, 61, 78), 7);
    track.SetDashStyle(DashStyleDash);
    const Point tread[] = {{13,-64},{17,-46},{59,-5},{375,-5},{427,-57},{429,-70}};
    g.DrawLines(&track, tread, 6);
    for (int i = 0; i < 7; ++i)
    {
        const int x = 71 + i * 49;
        Disc(g, Rgb(46, 61, 80), x, -32, 23);
        Disc(g, Rgb(17, 25, 42), x, -31, 20);
        Disc(g, Rgb(51, 68, 86), x, -31, 14);
        Disc(g, Rgb(25, 36, 54), x, -30, 12);
        Disc(g, Rgb(72, 85, 98), x, -30, 6);
        Disc(g, Rgb(16, 25, 41), x, -29, 4);
    }
    for (int x : {34, 403})
    {
        Disc(g, Rgb(54, 65, 82), x, -57, 18);
        Disc(g, Rgb(14, 22, 39), x, -56, 13);
        Disc(g, Rgb(48, 59, 79), x, -56, 6);
    }
}

void DrawHull(Graphics& g)
{
    Silhouette(g, 0x101829, {{0,-108},{50,-114},{76,-127},{324,-127},{427,-101},{454,-82},{434,-71},{0,-71}});
    Silhouette(g, 0x657284, {{3,-106},{73,-119},{323,-124},{423,-99},{43,-97}});
    Silhouette(g, 0xd19168, {{322,-125},{425,-100},{443,-86},{383,-104}});
    Block(g, 0x1b263c, 15, -107, 119, 8);
    for (int i = 0; i < 8; ++i)
    {
        const int x = 14 + i * 51;
        Silhouette(g, 0x364860, {{x,-95},{x+49,-95},{x+41,-55},{x-7,-55}});
        Silhouette(g, 0x202d44, {{x,-91},{x+48,-91},{x+41,-55},{x-7,-55},{x-4,-71},{x+14,-74}});
        Block(g, 0x101a2b, x + 4, -89, 21, 5);
        Block(g, 0x718297, x + 5, -94, 18, 2);
        Block(g, 0x41546b, x + 32, -62, 4, 4);
    }
    for (int x : {289, 306})
        Silhouette(g, 0xea8549, {{x,-95},{x+9,-95},{x-5,-55},{x-14,-55}});
    Block(g, 0x090f1f, 3, -109, 27, 37);
    Block(g, 0xff5741, 5, -99, 15, 5);
    Block(g, 0xffbe6c, 413, -94, 22, 8);
    Block(g, 0xfff7ca, 419, -94, 16, 5);
    for (int r = 38; r >= 6; r -= 4)
        Disc(g, Rgb(255, 139, 38, 13), 427, -91, r);
    Block(g, 0xffc461, 443, -92, 40, 1);
}

void DrawTurret(Graphics& g)
{
    // 炮管独立抬高，恢复变换后再绘制炮塔以遮住连接处。
    const auto mount = g.Save();
    g.TranslateTransform(283, -162);
    g.RotateTransform(-10);
    Block(g, 0x11182a, 0, -9, 222, 18);
    Block(g, 0x41506a, 0, -9, 218, 6);
    Block(g, 0xef9c60, 0, -10, 219, 2);
    for (int x : {17, 42, 123, 163, 205})
        Block(g, 0x0b1120, x, -11, 7, 22);
    Block(g, 0x202d43, 128, -12, 34, 24);
    Block(g, 0x607285, 128, -12, 34, 4);
    Silhouette(g, 0x101929, {{213,-10},{221,-15},{259,-15},{252,15},{221,15},{213,10}});
    Silhouette(g, 0x415269, {{221,-14},{258,-14},{256,-6},{221,-6}});
    Block(g, 0xe79457, 223, -14, 6, 28);
    g.Restore(mount);

    Pen antenna(Rgb(16, 23, 40), 2);
    g.DrawLine(&antenna, 90, -180, 73, -288);
    g.DrawLine(&antenna, 107, -180, 102, -256);
    Block(g, 0x111a2a, 85, -203, 10, 23);
    Block(g, 0x111a2a, 103, -196, 9, 24);
    Block(g, 0x111a2a, 136, -207, 70, 27);
    Block(g, 0x26374b, 144, -216, 54, 10);
    Block(g, 0x101626, 150, -227, 21, 11);
    Block(g, 0x0a1221, 135, -220, 67, 5);
    Block(g, 0x39e7d6, 181, -212, 13, 4);
    Block(g, 0x0a1221, 230, -209, 29, 22);
    Block(g, 0x468199, 234, -206, 22, 8);
    Block(g, 0x91ffeb, 245, -206, 11, 5);

    Silhouette(g, 0x101929, {{33,-181},{114,-181},{128,-197},{272,-197},{292,-185},{317,-182},
                              {339,-153},{291,-129},{278,-118},{105,-118},{98,-137},{39,-137}});
    Silhouette(g, 0x394e65, {{108,-173},{135,-195},{271,-195},{295,-182},{230,-151},{113,-150}});
    Silhouette(g, 0x253750, {{115,-170},{217,-187},{286,-181},{231,-141},{119,-145}});
    Silhouette(g, 0x657583, {{130,-191},{155,-197},{271,-197},{295,-182},{269,-188},{179,-187}});
    Silhouette(g, 0xf7a45d, {{148,-197},{272,-197},{306,-181},{269,-193}});
    Silhouette(g, 0x314258, {{249,-146},{302,-181},{317,-180},{338,-153},{279,-134}});
    Silhouette(g, 0x142236, {{261,-146},{318,-173},{332,-154},{279,-137}});
    Silhouette(g, 0x0b1222, {{158,-173},{221,-181},{211,-161},{151,-154}});
    for (int x : {162, 177, 192})
        Silhouette(g, 0xff9848, {{x,-172},{x+9,-173},{x+3,-158},{x-6,-157}});
    for (int x = 44; x < 114; x += 23)
    {
        Block(g, 0x27364a, x, -178, 20, 32);
        Block(g, 0x526071, x, -178, 20, 4);
        Block(g, 0x111829, x + 4, -168, 11, 4);
    }
    Block(g, 0x0a1221, 239, -182, 29, 12);
    Block(g, 0x50fbe4, 242, -180, 23, 5);
    for (int r = 30; r >= 4; r -= 4)
        Disc(g, Rgb(61, 252, 230, 12), 254, -178, r);
    Block(g, 0x8bffe4, 249, -179, 31, 1);
}

} // 匿名命名空间

// 菜单背景插画在启动时预先画成一张图片存起来，以后每帧直接贴图，不再重复重画。
// 左侧压暗用来放按钮，缩放比例和鼠标点击检测共用同一套基准坐标。
void Renderer::BuildMenuScene()
{
    auto scene = std::make_unique<Bitmap>(kWindowWidth, kWindowHeight, PixelFormat32bppPARGB);
    if (scene->GetLastStatus() != Ok)
        return;
    Graphics g(scene.get());
    g.SetSmoothingMode(SmoothingModeAntiAlias);
    g.ScaleTransform(kUiScale, kUiScale);
    std::mt19937 random(501);
    DrawSky(g, random);
    DrawRidges(g, random);
    const auto slope = g.Save();
    g.TranslateTransform(460, 541);
    g.RotateTransform(-8);
    DrawTracks(g);
    Block(g, 0x121b2e, 51, -140, 73, 34);
    DrawHull(g);
    DrawTurret(g);
    g.Restore(slope);

    Silhouette(g, 0x0a1120, {{0,680},{0,565},{441,513},{511,520},{558,521},{801,489},
                              {883,470},{923,472},{969,445},{1000,442},{1000,680}});
    for (int i = 0; i < 390; ++i)
    {
        const int x = 408 + random() % 603;
        const int y = 534 - (x - 408) / 7 + random() % 74;
        const int w = 4 + random() % 31;
        Silhouette(g, i % 3 ? 0x111d30 : 0x1b2538, {{x,y},{x+w/2,y-w/3},{x+w,y-4},{x+w/2,y+2}});
    }
    for (int i = 0; i < 92; ++i)
    {
        const int x = 445 + random() % 556;
        const int y = 547 - (x - 410) / 7 + random() % 118 - 45;
        const int w = 1 + random() % 6;
        Silhouette(g, i % 4 ? 0xc96039 : 0xffc46b, {{x,y},{x+w,y-w/2},{x+1,y+2}});
    }
    FillVerticalGradient(g, RectF(0, 498, kUiWidth, 184), Rgb(8, 15, 28, 0), Rgb(8, 15, 28));
    LinearGradientBrush shade(Point(0,0), Point(612,0), Rgb(8, 15, 28), Rgb(8, 15, 28, 0));
    const Color veil[] = {Rgb(8, 15, 28), Rgb(8, 15, 28, 248), Rgb(8, 15, 28, 215), Rgb(8, 15, 28, 0), Rgb(8, 15, 28, 0)};
    const float stops[] = {0, 0.48f, 0.66f, 0.995f, 1};
    shade.SetInterpolationColors(veil, stops, 5);
    g.FillRectangle(&shade, 0, 0, 610, kUiHeight);
    menuScene_ = std::move(scene);
}

} // 命名空间 tw
