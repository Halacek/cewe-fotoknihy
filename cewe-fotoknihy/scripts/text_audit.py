"""Advisory text checks; Pillow metrics approximate, not certify, CEWE typography."""

import re
import numpy as np
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from geometry import intersects, project_box, spine_half

# Two pixels per mm: a bounded preview raster in CEWE tenths-of-mm units.
RASTER = 0.2


@lru_cache(maxsize=1)
def font_catalog():
    result = {}
    roots = [
        Path("/System/Library/Fonts"),
        Path("/Library/Fonts"),
        Path.home() / "Library/Fonts",
        Path("/usr/share/fonts"),
        Path.home() / ".local/share/fonts",
    ]
    for root in roots:
        if not root.exists():
            continue
        for path in sorted(root.rglob("*")):
            if path.suffix.lower() not in {".ttf", ".otf", ".ttc"}:
                continue
            for index in range(64 if path.suffix.lower() == ".ttc" else 1):
                try:
                    family, style = ImageFont.truetype(
                        str(path), 16, index=index
                    ).getname()
                except OSError:
                    break
                key = family.casefold()
                if key not in result or style.casefold() in {
                    "regular",
                    "normal",
                    "book",
                }:
                    result[key] = (str(path), index)
    return result


def glyph_mask(box, style):
    family, pt, _, words = style
    found = font_catalog().get(family.casefold())
    if found is None:
        return None, None
    font = ImageFont.truetype(
        found[0], max(1, round(pt * 25.4 / 72 * 10 * RASTER)), index=found[1]
    )
    bounds = font.getbbox(words)
    width, height = bounds[2] - bounds[0], bounds[3] - bounds[1]
    size = tuple(max(1, round(v * RASTER)) for v in box[2:])
    mask = Image.new("L", size)
    ImageDraw.Draw(mask).text(
        ((size[0] - width) / 2 - bounds[0], (size[1] - height) / 2 - bounds[1]),
        words,
        font=font,
        fill=255,
    )
    ascent, descent = font.getmetrics()
    return mask, (max(width, font.getlength(words)), max(height, ascent + descent))


def background(box, frames, size):
    canvas = Image.new("RGB", size, "white")
    x, y, _, _ = box
    for frame in frames:
        if not intersects(box, frame.box):
            continue
        fx, fy, fw, fh = frame.box
        dx, dy, scale = frame.crop
        with Image.open(frame.photo["file"]) as raw:
            source = ImageOps.exif_transpose(raw).convert("RGB")
        affine = (
            1 / (RASTER * scale),
            0,
            (x - fx - dx) / scale,
            0,
            1 / (RASTER * scale),
            (y - fy - dy) / scale,
        )
        patch = source.transform(
            size, Image.Transform.AFFINE, affine, Image.Resampling.BILINEAR
        )
        clip = Image.new("L", size)
        ImageDraw.Draw(clip).rectangle(
            (
                max(0, (fx - x) * RASTER),
                max(0, (fy - y) * RASTER),
                min(size[0], (fx + fw - x) * RASTER) - 1,
                min(size[1], (fy + fh - y) * RASTER) - 1,
            ),
            fill=255,
        )
        canvas.paste(patch, (0, 0), clip)
    return canvas


def luminance(rgb):
    channels = np.asarray(rgb)
    linear = np.where(
        channels <= 0.04045, channels / 12.92, ((channels + 0.055) / 1.055) ** 2.4
    )
    return np.array([0.2126, 0.7152, 0.0722]) @ linear


def contrast_warning(box, style, mask, frames):
    bg = background(box, frames, mask.size)
    ink = luminance([int(style[2][i : i + 2], 16) / 255 for i in (0, 2, 4)])
    pixels = np.asarray(bg)[np.asarray(mask) >= 128] / 255
    if not pixels.size:
        return "no measurable glyph pixels, inspect text manually"
    lum = luminance(pixels.T)
    ratios = (np.maximum(ink, lum) + 0.05) / (np.minimum(ink, lum) + 0.05)
    low = np.mean(ratios < 3)
    if low >= 0.05:
        return (
            "ERROR " if low >= 0.5 else ""
        ) + f"low contrast beneath {low:.0%} of glyph pixels (ratio below 3:1)"
    return None


def protected_overlap(box, frame):
    return any(
        intersects(box, project_box(frame, region)) for region in frame.protected
    )


def text_findings(key, sheet, frames, lettering):
    """Return warnings for planned (box, style) pairs; never mutate the plan."""
    findings = []
    for number, (box, style) in enumerate(lettering, 1):
        notes = []
        x, y, w, h = box
        width, height = sheet.size
        gap = spine_half(key, width) + 50
        if x < width / 2 + gap and x + w > width / 2 - gap:
            notes.append("text crosses binding/spine safety zone")
        if min(x, y, width - x - w, height - y - h) < 50:
            notes.append("text within 5 mm of trim")
        if any(protected_overlap(box, frame) for frame in frames):
            notes.append("ERROR text overlaps protected face or subject")
        if not re.fullmatch(
            r"(?:[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ0-9] +){2,}[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ0-9]", style[3]
        ) and re.search(
            r"(?<!\w)[kKsSvVzZoOuUaAiI] +\S|\d +(?:%|Kč|mm|cm|km)(?!\w)", style[3]
        ):
            notes.append(
                "Czech typography: use nonbreaking spaces after single-letter words and before units"
            )
        mask, metrics = glyph_mask(box, style)
        if mask is None:
            notes.append(
                f"font unavailable: {style[0]}; metrics and contrast unverified"
            )
        else:
            if metrics[0] > mask.width or metrics[1] > mask.height:
                notes.append(
                    "ERROR font metrics exceed text frame; wrapping or clipping likely"
                )
            warning = contrast_warning(box, style, mask, frames)
            if warning:
                notes.append(warning)
        findings.extend(
            ("ERROR " if note.startswith("ERROR ") else "")
            + f"Spread {key}, text {number}: {note.removeprefix('ERROR ')}"
            for note in notes
        )
    return findings
