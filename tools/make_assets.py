# 生成游戏和文档使用的图像资源。
# 运行前需在当前 Python 环境中安装 Pillow。

from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
ASSETS.mkdir(exist_ok=True)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def vertical_gradient(width: int, height: int, top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    image = Image.new("RGB", (1, height))
    pixels = image.load()
    for y in range(height):
        t = y / max(1, height - 1)
        pixels[0, y] = tuple(int(lerp(top[i], bottom[i], t)) for i in range(3))
    return image.resize((width, height))


def radial_glow(size: int, color: tuple[int, int, int], alpha: int) -> Image.Image:
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    cx = size / 2
    for i in range(32, 0, -1):
        radius = size * 0.5 * i / 32
        a = int(alpha * (1 - i / 33) ** 2)
        draw.ellipse((cx - radius, cx - radius, cx + radius, cx + radius), fill=color + (a,))
    return layer.filter(ImageFilter.GaussianBlur(size * 0.025))


def tank_silhouette(width: int, height: int, color: tuple[int, int, int, int],
                    outline: tuple[int, int, int, int], glow_color: tuple[int, int, int]) -> Image.Image:
    scale = 3
    layer = Image.new("RGBA", (width * scale, height * scale), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx = layer.width / 2
    base_y = layer.height * 0.62
    u = layer.width / 100.0

    # 履带
    for sign in (-1, 1):
        box = (
            cx + sign * 24 * u - 12 * u,
            base_y - 32 * u,
            cx + sign * 24 * u + 12 * u,
            base_y + 32 * u,
        )
        d.rounded_rectangle(box, radius=5 * u, fill=color, outline=outline, width=max(2, int(u * 0.8)))
        for k in range(-4, 5):
            y = base_y + k * 7 * u
            d.line((box[0] + 3 * u, y, box[2] - 3 * u, y), fill=(outline[0], outline[1], outline[2], 155), width=max(1, int(u * 0.4)))

    # 车体
    hull = [
        (cx - 22 * u, base_y - 31 * u),
        (cx + 22 * u, base_y - 31 * u),
        (cx + 30 * u, base_y - 15 * u),
        (cx + 30 * u, base_y + 18 * u),
        (cx + 18 * u, base_y + 30 * u),
        (cx - 18 * u, base_y + 30 * u),
        (cx - 30 * u, base_y + 18 * u),
        (cx - 30 * u, base_y - 15 * u),
    ]
    d.polygon(hull, fill=color, outline=outline)
    d.line(hull + [hull[0]], fill=outline, width=max(2, int(u * 0.9)))
    d.line((cx - 20 * u, base_y - 13 * u, cx + 20 * u, base_y - 13 * u),
           fill=(outline[0], outline[1], outline[2], 140), width=max(1, int(u * 0.45)))
    d.line((cx - 19 * u, base_y + 15 * u, cx + 19 * u, base_y + 15 * u),
           fill=(outline[0], outline[1], outline[2], 130), width=max(1, int(u * 0.4)))

    # 炮塔
    d.ellipse((cx - 20 * u, base_y - 38 * u, cx + 20 * u, base_y + 2 * u), fill=(max(0, color[0] - 8), max(0, color[1] - 8), max(0, color[2] - 8), color[3]), outline=outline, width=max(2, int(u * 0.9)))
    d.ellipse((cx - 8 * u, base_y - 26 * u, cx + 8 * u, base_y - 10 * u), fill=(outline[0], outline[1], outline[2], 68))
    # 炮管
    d.rounded_rectangle((cx - 5 * u, base_y - 72 * u, cx + 5 * u, base_y - 28 * u), radius=2 * u, fill=color, outline=outline, width=max(2, int(u * 0.8)))
    d.rounded_rectangle((cx - 8 * u, base_y - 78 * u, cx + 8 * u, base_y - 69 * u), radius=2 * u, fill=color, outline=outline, width=max(2, int(u * 0.7)))

    # 左侧青色轮廓光
    rim = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    rd = ImageDraw.Draw(rim)
    rd.polygon([(cx - 30 * u, base_y - 15 * u), (cx - 30 * u, base_y + 18 * u), (cx - 22 * u, base_y - 31 * u)],
               outline=(glow_color[0], glow_color[1], glow_color[2], 150))
    rd.line((cx - 26 * u, base_y - 27 * u, cx - 26 * u, base_y + 17 * u),
            fill=(glow_color[0], glow_color[1], glow_color[2], 160), width=max(2, int(u * 0.75)))
    layer = Image.alpha_composite(layer, rim)

    # 叠加发光副本
    glow = layer.filter(ImageFilter.GaussianBlur(22))
    glow_tint = Image.new("RGBA", glow.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_tint)
    gd.bitmap((0, 0), glow.split()[3], fill=(glow_color[0], glow_color[1], glow_color[2], 180))
    result = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    result = Image.alpha_composite(result, glow_tint)
    result = Image.alpha_composite(result, layer)
    return result.resize((width, height), Image.LANCZOS)


def make_menu_background() -> None:
    width, height = 1000, 680
    scale = 2
    big = (width * scale, height * scale)
    image = vertical_gradient(big[0], big[1], (15, 29, 51), (3, 6, 13)).convert("RGBA")

    # 斜向网格模拟仪表面板。
    grid = Image.new("RGBA", big, (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for y in range(0, big[1], 72):
        gd.line((0, y, big[0], y), fill=(91, 131, 177, 22), width=1)
    for x in range(0, big[0], 72):
        gd.line((x, 0, x, big[1]), fill=(91, 131, 177, 22), width=1)
    for offset in range(-big[1], big[0], 180):
        gd.line((offset, big[1], offset + big[1], 0), fill=(83, 150, 197, 14), width=2)
    image = Image.alpha_composite(image, grid)

    # 大范围彩色光晕
    for (cx, cy, size, color, alpha) in [
        (170, 560, 1100, (27, 138, 161), 120),
        (860, 85, 900, (122, 54, 62), 105),
        (600, 470, 760, (88, 77, 158), 55),
    ]:
        glow = radial_glow(size * scale, color, alpha)
        image.alpha_composite(glow, (int(cx * scale - glow.width / 2), int(cy * scale - glow.height / 2)))

    # 地平线光带
    band = Image.new("RGBA", big, (0, 0, 0, 0))
    bd = ImageDraw.Draw(band)
    bd.rectangle((0, int(430 * scale), big[0], int(432 * scale)), fill=(93, 198, 223, 35))
    image = Image.alpha_composite(image, band)

    # 主坦克剪影向右侧出框，炮口朝向左上方。
    tank = tank_silhouette(760 * scale, 730 * scale, (8, 23, 36, 215), (58, 131, 152, 125), (54, 208, 233))
    tank = tank.rotate(18, resample=Image.BICUBIC, expand=False)
    image.alpha_composite(tank, (int(535 * scale), int(355 * scale)))

    # 另一侧用较小的剪影平衡构图。
    small = tank_silhouette(460 * scale, 470 * scale, (7, 15, 25, 175), (116, 75, 58, 100), (255, 167, 80))
    small = small.rotate(-14, resample=Image.BICUBIC, expand=False)
    image.alpha_composite(small, (int(45 * scale), int(420 * scale)))

    # 前景细线和角标
    decor = Image.new("RGBA", big, (0, 0, 0, 0))
    dd = ImageDraw.Draw(decor)
    for i in range(8):
        y = (500 + i * 19) * scale
        dd.line((0, y, big[0], y), fill=(138, 189, 217, 12), width=1)
    # 左上与右下的边角线
    bracket_color = (255, 183, 78, 95)
    bw = 5
    arm = 180
    dd.line((0, arm, 0, 0, arm, 0), fill=bracket_color, width=bw)
    dd.line((big[0] - arm, big[1], big[0], big[1], big[0], big[1] - arm), fill=(70, 208, 235, 80), width=bw)
    # 小型十字定位标记
    for x in (160, 840):
        for y in (112, 590):
            dd.line((x * scale - 7, y * scale, x * scale + 7, y * scale), fill=(141, 180, 208, 60), width=2)
            dd.line((x * scale, y * scale - 7, x * scale, y * scale + 7), fill=(141, 180, 208, 60), width=2)
    # 稀疏粒子
    rng = random.Random(20261226)
    for _ in range(170):
        x = rng.randrange(big[0])
        y = rng.randrange(big[1])
        a = rng.randrange(10, 50)
        r = rng.choice((1, 1, 1, 2))
        dd.ellipse((x, y, x + r, y + r), fill=(171, 213, 236, a))
    image = Image.alpha_composite(image, decor)

    # 边缘暗角
    vignette = Image.new("L", big, 0)
    vd = ImageDraw.Draw(vignette)
    for i in range(60):
        t = i / 60
        margin = int(min(big) * 0.38 * t)
        vd.rectangle((margin, margin, big[0] - margin, big[1] - margin), outline=int(255 * (1 - t)), width=max(1, int(min(big) * 0.01)))
    vignette = vignette.filter(ImageFilter.GaussianBlur(80))
    # 从黑色遮罩中减去模糊的中心区域，使遮罩在边缘更不透明。
    black = Image.new("RGBA", big, (0, 0, 0, 255))
    alpha = Image.eval(vignette, lambda v: max(0, 190 - v))
    black.putalpha(alpha)
    image = Image.alpha_composite(image, black)

    image = image.resize((width, height), Image.LANCZOS).convert("RGB")
    image.save(ASSETS / "menu_background.png", optimize=True)


def make_icon() -> None:
    size = 512
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    margin = 28
    d.rounded_rectangle((margin, margin, size - margin, size - margin), radius=92,
                        fill=(10, 21, 37, 255), outline=(255, 184, 77, 255), width=16)
    # 内侧浅色面板
    d.rounded_rectangle((margin + 28, margin + 28, size - margin - 28, size - margin - 28), radius=70,
                        outline=(57, 110, 135, 255), width=5)

    cx, cy = size / 2, size * 0.58
    u = size / 100.0
    # 阴影
    d.ellipse((cx - 32 * u, cy + 24 * u, cx + 32 * u, cy + 46 * u), fill=(0, 0, 0, 120))
    # 履带
    for sign in (-1, 1):
        d.rounded_rectangle((cx + sign * 20 * u - 11 * u, cy - 24 * u,
                             cx + sign * 20 * u + 11 * u, cy + 24 * u),
                            radius=5 * u, fill=(13, 38, 45, 255), outline=(74, 239, 208, 255), width=5)
        for k in range(-3, 4):
            y = cy + k * 6 * u
            d.line((cx + sign * 20 * u - 8 * u, y, cx + sign * 20 * u + 8 * u, y),
                   fill=(64, 185, 166, 180), width=3)
    # 车体
    hull = [
        (cx - 19 * u, cy - 22 * u), (cx + 19 * u, cy - 22 * u), (cx + 27 * u, cy - 10 * u),
        (cx + 27 * u, cy + 13 * u), (cx + 17 * u, cy + 23 * u), (cx - 17 * u, cy + 23 * u),
        (cx - 27 * u, cy + 13 * u), (cx - 27 * u, cy - 10 * u),
    ]
    d.polygon(hull, fill=(20, 105, 97, 255))
    d.line(hull + [hull[0]], fill=(255, 184, 77, 255), width=8)
    # 炮塔
    d.ellipse((cx - 16 * u, cy - 31 * u, cx + 16 * u, cy + 1 * u), fill=(14, 63, 64, 255),
              outline=(74, 239, 208, 255), width=7)
    d.ellipse((cx - 6 * u, cy - 21 * u, cx + 6 * u, cy - 9 * u), fill=(255, 184, 77, 230))
    # 炮管
    d.rounded_rectangle((cx - 5 * u, cy - 65 * u, cx + 5 * u, cy - 20 * u), radius=4 * u,
                        fill=(14, 63, 64, 255), outline=(74, 239, 208, 255), width=6)
    d.rounded_rectangle((cx - 9 * u, cy - 72 * u, cx + 9 * u, cy - 62 * u), radius=4 * u,
                        fill=(255, 184, 77, 255))

    icon = image.resize((256, 256), Image.LANCZOS)
    icon.save(ASSETS / "tankwar.ico", sizes=[(16, 16), (20, 20), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    icon.save(ASSETS / "app_icon.png")


if __name__ == "__main__":
    make_menu_background()
    make_icon()
    print("Generated assets:", ASSETS / "menu_background.png", ASSETS / "tankwar.ico")
