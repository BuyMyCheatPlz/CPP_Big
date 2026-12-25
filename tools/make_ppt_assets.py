# 生成深色幻灯片背景和圆角截图卡片。

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_assets import radial_glow, vertical_gradient, tank_silhouette  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "images"
SHOTS = ROOT / "screenshots"
OUT.mkdir(parents=True, exist_ok=True)


def make_background() -> None:
    width, height = 1600, 900
    scale = 2
    image = vertical_gradient(width * scale, height * scale, (12, 27, 48), (3, 7, 15)).convert("RGBA")

    # 网格与斜线装饰
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    for x in range(0, width * scale, 80):
        draw.line((x, 0, x, height * scale), fill=(77, 113, 156, 18), width=1)
    for y in range(0, height * scale, 80):
        draw.line((0, y, width * scale, y), fill=(77, 113, 156, 18), width=1)
    for offset in range(-height * scale, width * scale, 200):
        draw.line((offset, height * scale, offset + height * scale, 0), fill=(70, 143, 179, 13), width=2)
    image = Image.alpha_composite(image, overlay)

    for cx, cy, size, color, alpha in [
        (220, 780, 1200, (27, 128, 150), 100),
        (1400, 140, 1100, (148, 70, 58), 85),
        (1040, 760, 900, (70, 70, 150), 50),
    ]:
        glow = radial_glow(size * scale, color, alpha)
        image.alpha_composite(glow, (int(cx * scale - glow.width / 2), int(cy * scale - glow.height / 2)))

    # 边缘暗角
    vignette = Image.new("L", image.size, 0)
    vd = ImageDraw.Draw(vignette)
    for i in range(80):
        t = i / 80
        margin = int(min(image.size) * 0.4 * t)
        vd.rectangle((margin, margin, image.size[0] - margin, image.size[1] - margin), outline=int(255 * (1 - t)), width=max(1, int(min(image.size) * 0.012)))
    vignette = vignette.filter(ImageFilter.GaussianBlur(100))
    black = Image.new("RGBA", image.size, (0, 0, 0, 255))
    black.putalpha(Image.eval(vignette, lambda v: max(0, 185 - v)))
    image = Image.alpha_composite(image, black)

    image.resize((width, height), Image.LANCZOS).convert("RGB").save(OUT / "ppt_bg.png", optimize=True)


def rounded_card(source: Path, target: Path, glow: tuple[int, int, int], border: tuple[int, int, int]) -> None:
    scale = 2
    source_image = Image.open(source).convert("RGBA")
    padding = 34
    radius = 22
    width = source_image.width + padding * 2
    height = source_image.height + padding * 2
    large = Image.new("RGBA", (width * scale, height * scale), (0, 0, 0, 0))

    # 柔和投影和彩色光晕
    halo = Image.new("RGBA", large.size, (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    hd.rounded_rectangle(
        (padding * scale - 4, padding * scale - 2, (width - padding) * scale + 4, (height - padding) * scale + 10),
        radius=radius * scale, fill=glow + (110,)
    )
    halo = halo.filter(ImageFilter.GaussianBlur(20))
    large = Image.alpha_composite(large, halo)

    shadow = Image.new("RGBA", large.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle(
        (padding * scale, padding * scale + 8, (width - padding) * scale, (height - padding) * scale + 16),
        radius=radius * scale, fill=(0, 0, 0, 160)
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(12))
    large = Image.alpha_composite(large, shadow)

    # 圆角截图
    shot = source_image.resize((source_image.width * scale, source_image.height * scale), Image.LANCZOS)
    mask = Image.new("L", shot.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, shot.width, shot.height), radius=radius * scale, fill=255)
    large.paste(shot, (padding * scale, padding * scale), mask)

    # 边框
    frame = ImageDraw.Draw(large)
    frame.rounded_rectangle(
        (padding * scale, padding * scale, (width - padding) * scale - 1, (height - padding) * scale - 1),
        radius=radius * scale, outline=border + (230,), width=3 * scale,
    )
    image = large.resize((width, height), Image.LANCZOS)
    image.save(target, optimize=True)


def make_cards() -> None:
    specs = [
        ("01_menu.png", "menu_card.png", (255, 174, 60), (255, 196, 110)),
        ("03_gameplay_ai.png", "game_ai_card.png", (62, 210, 232), (115, 224, 238)),
        ("04_gameplay_pvp.png", "game_pvp_card.png", (255, 174, 60), (255, 201, 122)),
        ("02_settings.png", "settings_card.png", (126, 112, 236), (166, 155, 246)),
        ("05_result.png", "result_card.png", (55, 213, 164), (118, 232, 190)),
    ]
    for src, dst, glow, border in specs:
        rounded_card(SHOTS / src, OUT / dst, glow, border)


def make_guard_cards() -> None:
    # 放大两辆正在防御的坦克，
    # 让并排展示时仍能看清护盾和反射光效。
    specs = [
        ("03b_guard_normal.png", "guard_normal_crop.png", "guard_normal_card.png", (255, 174, 60), (255, 201, 122)),
        ("03c_guard_perfect.png", "guard_perfect_crop.png", "guard_perfect_card.png", (62, 210, 232), (115, 224, 238)),
    ]
    for src, crop_name, card_name, glow, border in specs:
        source = Image.open(SHOTS / src).convert("RGB")
        crop = source.crop((760, 330, 1100, 540))
        crop.save(OUT / crop_name, optimize=True)
        rounded_card(OUT / crop_name, OUT / card_name, glow, border)


def make_maze_crop() -> None:
    source = Image.open(SHOTS / "03_gameplay_ai.png").convert("RGB")
    crop = source.crop((107, 82, 1192, 826))
    crop.save(OUT / "maze_crop.png", optimize=True)
    rounded_card(OUT / "maze_crop.png", OUT / "maze_card.png", (62, 210, 232), (115, 224, 238))


if __name__ == "__main__":
    make_background()
    make_cards()
    make_guard_cards()
    make_maze_crop()
    print("Generated presentation assets in", OUT)
