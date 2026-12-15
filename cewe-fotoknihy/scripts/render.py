"""Lightweight geometry proof, not a CEWE color/ABK or typography simulation.

Requires Pillow and reportlab. Fonts must be installed as TrueType files.
"""

import argparse
import io

from pathlib import Path

from PIL import Image, ImageOps
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from album import opened, document, sheets_for
from geometry import bleed_edges
from layout import plan_for
from preflight import region_checks
from geometry import project_box, spine_half
from text_audit import font_catalog

PT = 72 / 254  # CEWE tenths of a millimetre -> PDF points


def viewport(key, sheet, guides=False):
    w, h = sheet.size
    if guides and sheet.full_bleed:
        return bleed_edges(key, sheet)
    return (
        0 if "left" in sheet.sides else w / 2,
        0,
        w if "right" in sheet.sides else w / 2,
        h,
    )


def font_for(family):
    if family in pdfmetrics.getRegisteredFontNames():
        return family
    found = font_catalog().get(family.casefold())
    if found:
        path, index = found
        pdfmetrics.registerFont(TTFont(family, path, subfontIndex=index))
        return family
    raise ValueError(f"Install the exact TrueType font: {family}")


def picture(c, frame, bounds):
    """Rasterize only the visible crop at 120 ppi; never alter the source."""
    xmin, t, r, b = bounds
    x, y, w, h = frame.box
    left, top, right, bottom = max(xmin, x), max(t, y), min(r, x + w), min(b, y + h)
    if right <= left or bottom <= top:
        return
    dx, dy, scale = frame.crop
    source = (
        (left - x - dx) / scale,
        (top - y - dy) / scale,
        (right - x - dx) / scale,
        (bottom - y - dy) / scale,
    )
    with Image.open(io.BytesIO(frame.read())) as original:
        im = ImageOps.exif_transpose(original).convert("RGB")
        size = (
            max(1, round((right - left) * 120 / 254)),
            max(1, round((bottom - top) * 120 / 254)),
        )
        crop = im.resize(
            size,
            Image.Resampling.LANCZOS,
            box=tuple(max(0, min(val, im.size[i % 2])) for i, val in enumerate(source)),
        )
        encoded = io.BytesIO()
        crop.save(encoded, "JPEG", quality=86)
    c.drawImage(
        ImageReader(encoded),
        (left - xmin) * PT,
        (b - bottom) * PT,
        (right - left) * PT,
        (bottom - top) * PT,
    )


def text(c, box, style, bounds, rotation=0):
    x, y, w, h = box
    xmin, _, _, b = bounds
    family, size, color, words = style
    font = font_for(family)
    c.saveState()
    c.translate((x + w / 2 - xmin) * PT, (b - y - h / 2) * PT)
    c.rotate(-rotation)
    c.setFont(font, size)
    c.setFillColor("#" + color)
    ascent, descent = pdfmetrics.getAscentDescent(font, size)
    c.drawCentredString(0, -(ascent + descent) / 2, words)
    c.restoreState()


def outline(c, box, bounds, color):
    x, y, w, h = box
    xmin, _, _, b = bounds
    c.setStrokeColor(color)
    c.setLineWidth(0.6)
    c.rect((x - xmin) * PT, (b - y - h) * PT, w * PT, h * PT)


def guides(c, key, sheet, frames, bounds, letters):
    w, h = sheet.size
    trim = viewport(key, sheet)
    outline(c, (trim[0], 0, trim[2] - trim[0], h), bounds, "#00FFFF")
    if len(sheet.sides) == 2:
        folds = [w / 2]
        if key == "cover" and sheet.full_bleed:
            folds = [w / 2 + sign * spine_half(key, w) for sign in (-1, 1)]
        for fold in folds:
            outline(c, (fold, 0, 0, h), bounds, "#FF00FF")
    for frame in frames:
        outline(c, frame.box, bounds, "#FFFF00")
        for kind, regions in (
            ("face", frame.faces),
            ("keep", frame.keep),
            ("subject", frame.subjects),
        ):
            for region in regions:
                risk = any(region_checks(frame, region, kind, sheet.size, key))
                outline(
                    c,
                    project_box(frame, region),
                    bounds,
                    "#FF0000" if risk else "#00FF00",
                )
    for box, _ in letters:
        outline(c, box, bounds, "#0080FF")


def render(template, path, output, show_guides=False, overview=False):
    if output.exists():
        raise FileExistsError(output)
    with opened(template) as db:
        sheets = sheets_for(document(db))
    plan = plan_for(path, sheets)

    c = canvas.Canvas(str(output), pageCompression=1)
    c.setTitle("Layout proof — verify in CEWE before printing")
    for index, (key, frames) in enumerate(plan.items()):
        sheet = sheets[key]
        bounds = viewport(key, sheet, show_guides)
        xmin, t, r, b = bounds
        width, height = (r - xmin) * PT, (b - t) * PT
        if overview:
            c.setPageSize((842, 595))
            if index % 6 == 0:
                c.setFont("Helvetica", 9)
                c.drawString(
                    15,
                    580,
                    "Layout overview — " + ("guides" if show_guides else "clean"),
                )
            factor = min(390 / width, 155 / height)
            c.saveState()
            c.translate(15 + (index % 2) * 415, 400 - (index % 6 // 2) * 185)
            c.setFont("Helvetica", 10)
            c.drawString(0, -15, key)
            c.scale(factor, factor)
        else:
            c.setPageSize((width, height))
        c.setFillColor("white")
        c.rect(0, 0, width, height, fill=1, stroke=0)
        for frame in frames:
            picture(c, frame, bounds)
        for box, style in plan.text.get(key, []):
            text(c, box, style, bounds)
        if key == "cover" and plan.spine:
            pos = sheet.page.find("area[@areatype='spinetextarea']/position")
            box = tuple(float(pos.get(k)) for k in ("left", "top", "width", "height"))
            text(c, box, plan.spine, bounds, float(pos.get("rotation", 0)))
        if show_guides:
            guides(c, key, sheet, frames, bounds, plan.text.get(key, []))
        if overview:
            c.restoreState()
        if not overview or index % 6 == 5 or index == len(plan) - 1:
            c.showPage()
    c.save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("template", type=Path)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument(
        "--guides",
        action="store_true",
        help="cyan trim, magenta folds, yellow frames, green/red subjects, blue text",
    )
    parser.add_argument(
        "--overview", action="store_true", help="six spreads per PDF page"
    )
    args = parser.parse_args()
    render(args.template, args.plan, args.out, args.guides, args.overview)


if __name__ == "__main__":
    main()
