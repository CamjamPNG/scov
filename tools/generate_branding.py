#!/usr/bin/env python3
"""Generate Scov branding assets (SVG, PNG, and Chromium vector .icon files).

Usage:
    python tools/generate_branding.py [output-dir]

Outputs a `branding/` tree matching Helium's resources/branding layout so it can
be dropped into the Helium Chromium overlay.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# Midnight graphite palette + hot red accent from the Scov specification.
CANVAS = "#101012"
SURFACE = "#1B1B1E"
ELEVATED = "#252529"
TEXT = "#F1F1F3"
TEXT_MUTED = "#A1A1AA"
RED = "#FF493D"
PRESSED = "#D92D3A"
WARM = "#FF6035"

# Flame paths in a 256x256 viewBox. Each tuple is ("M", x, y) or ("C", x1, y1,
# x2, y2, x, y) in SVG/Chromium icon coordinates.
OUTER_FLAME = [
    ("M", 128, 226),
    ("C", 86, 214, 52, 186, 54, 142),
    ("C", 55, 108, 75, 84, 97, 55),
    ("C", 100, 84, 114, 101, 131, 110),
    ("C", 129, 79, 143, 50, 163, 31),
    ("C", 160, 72, 183, 98, 193, 136),
    ("C", 204, 176, 180, 214, 128, 226),
]

INNER_FLAME = [
    ("M", 128, 204),
    ("C", 108, 196, 95, 179, 99, 158),
    ("C", 102, 142, 113, 131, 122, 116),
    ("C", 124, 131, 132, 139, 140, 145),
    ("C", 147, 130, 153, 120, 162, 109),
    ("C", 165, 136, 174, 157, 166, 180),
    ("C", 160, 193, 146, 201, 128, 204),
]


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def cubic_points(p0, p1, p2, p3, steps=48):
    points = []
    for i in range(1, steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = (
            mt**3 * p0[0]
            + 3 * mt**2 * t * p1[0]
            + 3 * mt * t**2 * p2[0]
            + t**3 * p3[0]
        )
        y = (
            mt**3 * p0[1]
            + 3 * mt**2 * t * p1[1]
            + 3 * mt * t**2 * p2[1]
            + t**3 * p3[1]
        )
        points.append((x, y))
    return points


def path_to_points(path, scale, offset=(0.0, 0.0)):
    points = []
    current = None
    for cmd in path:
        if cmd[0] == "M":
            current = (cmd[1], cmd[2])
            points.append(current)
        elif cmd[0] == "C":
            p1 = (cmd[1], cmd[2])
            p2 = (cmd[3], cmd[4])
            p3 = (cmd[5], cmd[6])
            points.extend(cubic_points(current, p1, p2, p3))
            current = p3
    return [(x * scale + offset[0], y * scale + offset[1]) for x, y in points]


def path_to_svg(path) -> str:
    parts = []
    for cmd in path:
        if cmd[0] == "M":
            parts.append(f"M{cmd[1]:g} {cmd[2]:g}")
        elif cmd[0] == "C":
            parts.append(
                f"C{cmd[1]:g} {cmd[2]:g} {cmd[3]:g} {cmd[4]:g} {cmd[5]:g} {cmd[6]:g}"
            )
    return " ".join(parts) + " Z"


def render_flame(size: int, rounded_bg: bool = True, bg=CANVAS, flame=RED, inner=WARM) -> Image.Image:
    ss = 4
    big = size * ss
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    if rounded_bg:
        margin = int(big * 0.022)
        radius = int((big - 2 * margin) * 0.262)
        draw.rounded_rectangle(
            (margin, margin, big - margin, big - margin),
            radius=radius,
            fill=hex_to_rgb(bg) + (255,),
        )
        # Subtle elevated rim for depth, still opaque-friendly.
        draw.rounded_rectangle(
            (margin, margin, big - margin, big - margin),
            radius=radius,
            outline=hex_to_rgb(ELEVATED) + (255,),
            width=max(1, int(big * 0.006)),
        )
    scale = big / 256.0
    draw.polygon(path_to_points(OUTER_FLAME, scale), fill=hex_to_rgb(flame) + (255,))
    draw.polygon(path_to_points(INNER_FLAME, scale), fill=hex_to_rgb(inner) + (255,))
    return img.resize((size, size), Image.LANCZOS)


def make_wordmark(text: str, height: int, color: str, mono: bool = False) -> Image.Image:
    """Create the `scov` wordmark as an alpha mask with a geometric sans font."""
    font_candidates = [
        r"C:\Windows\Fonts\bahnschrift.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\seguisb.ttf",
    ]
    font_path = next((p for p in font_candidates if Path(p).exists()), None)
    if font_path is None:
        raise FileNotFoundError("No suitable system font found for wordmark")

    target_font = max(8, int(height * 0.95))
    font = ImageFont.truetype(font_path, target_font)
    bbox = font.getbbox(text)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]

    pad = 4
    mask = Image.new("L", (text_w + pad * 2, text_h + pad * 2), 0)
    d = ImageDraw.Draw(mask)
    d.text((pad - bbox[0], pad - bbox[1]), text, font=font, fill=255)
    mask = mask.resize((max(1, int(mask.width * height / mask.height)), height), Image.LANCZOS)
    if not mono:
        layer = Image.new("RGBA", mask.size, hex_to_rgb(color) + (255,))
        layer.putalpha(mask)
        return layer
    layer = Image.new("RGBA", mask.size, hex_to_rgb(color) + (255,))
    layer.putalpha(mask)
    return layer


def make_lockup(height: int, white: bool) -> Image.Image:
    """140x32-style product lockup: small flame mark followed by `scov`."""
    # Keep the same aspect ratio as the 140x32 Helium lockup.
    width = round(height * 140 / 32)
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    flame_size = int(height * 0.92)
    mark = render_flame(flame_size, rounded_bg=False, flame="#FFFFFF" if white else "#000000", inner="#FFFFFF" if white else "#000000")
    # Use the outer flame only for the monochrome lockup.
    ss = 4
    big = flame_size * ss
    mark = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(mark)
    d.polygon(path_to_points(OUTER_FLAME, big / 256.0), fill=(255, 255, 255, 255) if white else (0, 0, 0, 255))
    mark = mark.resize((flame_size, flame_size), Image.LANCZOS)
    img.alpha_composite(mark, (0, (height - flame_size) // 2))

    word = make_wordmark("scov", int(height * 0.68), "#FFFFFF" if white else "#000000")
    word_x = flame_size + max(2, int(height * 0.12))
    word_y = (height - word.height) // 2 + 1
    img.alpha_composite(word, (word_x, word_y))
    return img


def make_mono_mark(size: int, color="#3A4042") -> Image.Image:
    ss = 4
    big = size * ss
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    margin = int(big * 0.04)
    scale = (big - 2 * margin) / 256.0
    d.polygon(path_to_points(OUTER_FLAME, scale, (margin, margin)), fill=hex_to_rgb(color) + (255,))
    return img.resize((size, size), Image.LANCZOS)


def icon_float(value: float) -> str:
    if abs(value - round(value)) < 1e-4:
        return str(int(round(value)))
    return f"{value:.2f}f"


def rounded_rect_path(x: float, y: float, w: float, h: float, r: float):
    """Rounded rectangle as SVG-style cubic segments (k = 0.5523 circle constant)."""
    k = 0.5522847498 * r
    x1, y1 = x + w, y + h
    return [
        ("M", x + r, y),
        ("C", x1 - r + k, y, x1, y + r - k, x1, y + r),
        ("C", x1, y1 - r + k, x1 - r + k, y1, x1 - r, y1),
        ("C", x + r - k, y1, x, y1 - r + k, x, y1 - r),
        ("C", x, y + r - k, x + r - k, y, x + r, y),
    ]


def path_to_icon(path, scale, offset=(0.0, 0.0), color_argb="0xFF, 0xFF, 0x49, 0x3D") -> str:
    lines = ["NEW_PATH,", f"PATH_COLOR_ARGB, {color_argb},"]
    for cmd in path:
        if cmd[0] == "M":
            x, y = cmd[1] * scale + offset[0], cmd[2] * scale + offset[1]
            lines.append(f"MOVE_TO, {icon_float(x)}, {icon_float(y)},")
        elif cmd[0] == "C":
            coords = []
            for i in (1, 3, 5):
                x, y = cmd[i] * scale + offset[0], cmd[i + 1] * scale + offset[1]
                coords.extend((icon_float(x), icon_float(y)))
            lines.append("CUBIC_TO, " + ", ".join(coords) + ",")
    lines.append("CLOSE,")
    return "\n".join(lines)


def write_icon_files(out: Path) -> None:
    header = (
        "// Copyright 2026 The Scov Authors\n"
        "// Vector icon syntax shared with Chromium (BSD-3-Clause).\n\n"
    )
    mono = header + "CANVAS_DIMENSIONS, 56,\n" + path_to_icon(OUTER_FLAME, 56 / 256.0)
    (out / "product_logo.icon").write_text(mono + "\n", encoding="utf-8")

    tile = rounded_rect_path(6, 6, 244, 244, 64)
    color = (
        header
        + "CANVAS_DIMENSIONS, 256,\n"
        + path_to_icon(tile, 1.0, color_argb="0xFF, 0x10, 0x10, 0x12")
        + "\n"
        + path_to_icon(OUTER_FLAME, 1.0, color_argb="0xFF, 0xFF, 0x49, 0x3D")
        + "\n"
        + path_to_icon(INNER_FLAME, 1.0, color_argb="0xFF, 0xFF, 0x60, 0x35")
        + "\n"
    )
    (out / "product_logo_color.icon").write_text(color, encoding="utf-8")


def write_svg(out: Path) -> None:
    svg = (
        '<svg width="256" height="256" viewBox="0 0 256 256" fill="none" '
        'xmlns="http://www.w3.org/2000/svg">\n'
        f'  <rect x="6" y="6" width="244" height="244" rx="64" fill="{CANVAS}" stroke="{ELEVATED}" stroke-width="2"/>\n'
        f'  <path d="{path_to_svg(OUTER_FLAME)}" fill="{RED}"/>\n'
        f'  <path d="{path_to_svg(INNER_FLAME)}" fill="{WARM}"/>\n'
        "</svg>\n"
    )
    (out / "product_logo.svg").write_text(svg, encoding="utf-8")
    # Standalone transparent flame for the one-time welcome and docs.
    flame_svg = (
        '<svg width="256" height="256" viewBox="0 0 256 256" fill="none" '
        'xmlns="http://www.w3.org/2000/svg">\n'
        f'  <path d="{path_to_svg(OUTER_FLAME)}" fill="{RED}"/>\n'
        f'  <path d="{path_to_svg(INNER_FLAME)}" fill="{WARM}"/>\n'
        "</svg>\n"
    )
    (out / "scov_flame.svg").write_text(flame_svg, encoding="utf-8")


def main() -> None:
    out_root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("assets")
    out = out_root / "branding"
    app = out / "app_icon"
    app.mkdir(parents=True, exist_ok=True)

    # Application icon (1024px source; Chromium resource generator downsizes it).
    raw = render_flame(1024, rounded_bg=True)
    raw.save(app / "raw.png")

    # Document icon: same graphite tile with a small white mark.
    doc = render_flame(512, rounded_bg=True)
    dd = ImageDraw.Draw(doc)
    # Keep document icon visually distinct: add a folded-corner style accent bar.
    dd.rounded_rectangle((146, 238, 366, 274), radius=18, fill=hex_to_rgb(RED) + (255,))
    dd.rounded_rectangle((146, 300, 318, 326), radius=13, fill=hex_to_rgb(TEXT) + (210,))
    doc.save(app / "file.png")

    write_svg(out)
    write_icon_files(out)

    # Product lockups: black for light surfaces, white for dark surfaces.
    make_lockup(32, white=False).save(out / "product_logo.png")
    make_lockup(64, white=False).save(out / "product_logo_200.png")
    make_lockup(32, white=True).save(out / "product_logo_white.png")
    make_lockup(64, white=True).save(out / "product_logo_white_200.png")
    make_mono_mark(22).save(out / "product_logo_22_mono.png")

    # 256px tile for docs / installer brand art.
    render_flame(256, rounded_bg=True).save(out / "scov_icon_256.png")
    render_flame(512, rounded_bg=False).save(out / "scov_flame_512.png")

    print(f"Branding assets written to {out}")


if __name__ == "__main__":
    main()
