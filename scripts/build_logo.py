"""Buat logo PNG dan ikon Windows tanpa layanan eksternal.

Jalankan dari akar repositori:
    python scripts/build_logo.py
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "logo"
UI_STATIC = ROOT / "app" / "ui" / "static"
FONT_CANDIDATES = (
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    Path("C:/Windows/Fonts/arialbd.ttf"),
)


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for font_path in FONT_CANDIDATES:
        if font_path.is_file():
            return ImageFont.truetype(str(font_path), size=size)
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf", size=size)
    except OSError:
        return ImageFont.load_default()


def _gradient(size: int, top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    image = Image.new("RGBA", (size, size))
    pixels = image.load()
    assert pixels is not None
    for y in range(size):
        ratio = y / max(1, size - 1)
        color = tuple(
            round(top[index] * (1 - ratio) + bottom[index] * ratio) for index in range(3)
        )
        for x in range(size):
            pixels[x, y] = (*color, 255)
    return image


def _cubic(
    p0: tuple[float, float],
    p1: tuple[float, float],
    p2: tuple[float, float],
    p3: tuple[float, float],
    steps: int = 24,
) -> list[tuple[float, float]]:
    points: list[tuple[float, float]] = []
    for step in range(steps + 1):
        t = step / steps
        inv = 1 - t
        points.append(
            (
                inv**3 * p0[0] + 3 * inv**2 * t * p1[0] + 3 * inv * t**2 * p2[0] + t**3 * p3[0],
                inv**3 * p0[1] + 3 * inv**2 * t * p1[1] + 3 * inv * t**2 * p2[1] + t**3 * p3[1],
            )
        )
    return points


def draw_logo(size: int = 1024) -> Image.Image:
    """Logo BB: tetes air = Banyu Bening; daun = usaha desa yang tumbuh."""

    scale = size / 1024
    base = _gradient(size, (3, 105, 161), (14, 165, 233))
    mask = Image.new("L", (size, size), 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.rounded_rectangle(
        (0, 0, size - 1, size - 1), radius=round(220 * scale), fill=255
    )
    base.putalpha(mask)

    art = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(art)

    # Tetes air putih, dibuat dari kurva Bezier halus.
    drop_points = (
        _cubic((512, 112), (425, 286), (286, 472), (286, 620))
        + _cubic((286, 620), (286, 778), (384, 900), (512, 900))
        + _cubic((512, 900), (640, 900), (738, 778), (738, 620))
        + _cubic((738, 620), (738, 472), (599, 286), (512, 112))
    )
    draw.polygon(
        [(x * scale, y * scale) for x, y in drop_points],
        fill=(255, 255, 255, 255),
    )

    # Daun kecil sebagai tanda tumbuh; tidak mengganggu bentuk utama.
    leaf_points = (
        _cubic((646, 196), (704, 144), (837, 159), (858, 244))
        + _cubic((858, 244), (879, 329), (807, 382), (732, 366))
        + _cubic((732, 366), (688, 356), (646, 286), (646, 196))
    )
    draw.polygon(
        [(x * scale, y * scale) for x, y in leaf_points],
        fill=(34, 197, 94, 255),
    )
    draw.line(
        (674 * scale, 350 * scale, 827 * scale, 202 * scale),
        fill=(255, 255, 255, 255),
        width=max(2, round(18 * scale)),
    )

    base.alpha_composite(art)

    # Monogram BB di tengah tetes.
    draw = ImageDraw.Draw(base)
    font = _font(round(280 * scale))
    text = "BB"
    box = draw.textbbox((0, 0), text, font=font, stroke_width=0)
    text_width = box[2] - box[0]
    text_height = box[3] - box[1]
    draw.text(
        ((size - text_width) / 2, (size - text_height) / 2 - box[1] + 58 * scale),
        text,
        font=font,
        fill=(3, 105, 161, 255),
    )
    return base


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    UI_STATIC.mkdir(parents=True, exist_ok=True)

    logo = draw_logo(1024)
    logo.save(OUT / "bumdes-logo-1024.png", optimize=True)
    logo.resize((512, 512), Image.Resampling.LANCZOS).save(
        OUT / "bumdes-logo-512.png", optimize=True
    )
    logo.resize((256, 256), Image.Resampling.LANCZOS).save(
        OUT / "bumdes-logo-256.png", optimize=True
    )
    logo.resize((128, 128), Image.Resampling.LANCZOS).save(
        UI_STATIC / "logo.png", optimize=True
    )

    icon_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    logo.save(OUT / "bumdes.ico", format="ICO", sizes=icon_sizes)
    print(f"Logo dibuat di {OUT} dan {UI_STATIC / 'logo.png'}")


if __name__ == "__main__":
    main()