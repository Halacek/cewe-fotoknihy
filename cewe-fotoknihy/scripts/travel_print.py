"""Vector travel proofs in millimetres. Keep names legible at the final size."""

import math
from itertools import pairwise
from pathlib import Path
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from geometry import intersects, require

SAND = "#F7F1E5"
INK = "#203B3E"
RUST = "#A14122"
SEA = "#17636A"
MODES = {
    "road": ("Autem · odhad", RUST, ()),
    "walk": ("Pěšky", "#596A35", (1, 0.8)),
    "boat": ("Plavba", SEA, (3, 1)),
    "flight": ("Let", "#634F78", (2, 0.8, 0.4, 0.8)),
    "approx": ("Orientačně", "#66594E", (0.4, 1)),
}


def fonts(file):
    face = Path(file or "/System/Library/Fonts/Supplemental/Arial.ttf")
    require(
        face.is_file(),
        "Set font to an installed TrueType file with the required characters",
    )
    pdfmetrics.registerFont(TTFont("Travel", str(face)))


def width(text, size):
    return pdfmetrics.stringWidth(text, "Travel", size) / mm


def label(c, x, y, text, size, limit, color=INK):
    require(
        text.strip() and len(text.splitlines()) == 1 and width(text, size) <= limit,
        f"Shorten or split this line: {text}",
    )
    c.setFont("Travel", size / mm)
    c.setFillColor(color)
    c.drawString(x, y, text)


def sheet(c, w, h, title):
    require(80 <= w <= 600 and 100 <= h <= 600, "Check printable size in mm")
    c.setPageSize((w * mm, h * mm))
    c.scale(mm, mm)
    c.setFillColor(SAND)
    c.rect(0, 0, w, h, stroke=0, fill=1)
    label(c, 9, h - 17, title, 22, w - 18)
    c.setStrokeColor(RUST)
    c.setLineWidth(0.3)
    c.line(9, h - 22, w - 9, h - 22)


def projection(all_points, w, h, bottom):
    xs, ys = zip(*all_points)
    cx = (max(xs) + min(xs)) / 2
    cy = (max(ys) + min(ys)) / 2
    require(
        max(xs) - min(xs) < 180 and max(map(abs, ys)) < 85,
        "Split the map at the date line or use a polar projection",
    )
    cos = math.cos(math.radians(cy))
    top = h - 33
    require(top - bottom >= 28, "Increase map height for the legend")
    scale = min(
        (w - 34) / max(0.001, (max(xs) - min(xs)) * cos),
        (top - bottom) / max(0.001, max(ys) - min(ys)),
    )
    return lambda x, y: (
        w / 2 + (x - cx) * scale * cos,
        (top + bottom) / 2 + (y - cy) * scale,
    )


def line(c, points, mode):
    _, color, dash = MODES[mode]
    c.setDash(list(dash))
    c.setStrokeColor(color)
    c.setLineWidth(0.82)
    c.setLineJoin(1)
    c.setLineCap(1)
    p = c.beginPath()
    p.moveTo(*points[0])
    for xy in points[1:]:
        p.lineTo(*xy)
    c.drawPath(p)
    c.setDash()


def legend(c, modes, w, credit):
    label(c, 9, 8, credit, 7, w - 18)
    x, y = 9, 15
    for mode in modes:
        text = MODES[mode][0]
        length = width(text, 8) + 15
        if x + length > w - 7:
            x, y = 9, y + 6
        line(c, [(x, y + 1), (x + 8, y + 1)], mode)
        label(c, x + 10, y, text, 8, w - x - 15)
        x += length
    return y + 12


def route_samples(lines):
    """Reserve footprints on the printed page, including between sparse vertices."""
    for pts in lines:
        for (x, y), (u, v) in pairwise(pts):
            n = max(1, math.ceil(math.hypot(u - x, v - y)))
            for i in range(n):
                yield (x + (u - x) * i / n - 0.65, y + (v - y) * i / n - 0.65, 1.3, 1.3)


def positions(x, y, length, offset):
    if offset is not None:
        yield x + offset[0], y + offset[1]
        return
    for dx, dy in [
        (3, -1),
        (-length - 3, -1),
        (-length / 2, 4),
        (-length / 2, -6),
        (3, 4),
        (-length - 3, 4),
        (3, -6),
        (-length - 3, -6),
        (-length / 2, 8),
        (-length / 2, -10),
        (4, 8),
        (-length - 4, 8),
        (4, -10),
        (-length - 4, -10),
    ]:
        yield x + dx, y + dy


def text_box(x, y, stop, reserved, area):
    length = width(stop["name"], 9)
    w, top, base = area
    for left, b in positions(x, y, length, stop.get("offset_mm")):
        box = (left - 0.7, b - 1.3, length + 1.4, 4.7)
        if left < 8 or left + length > w - 8 or b < base or b + 4 > top:
            continue
        if not any(intersects(box, other) for other in reserved):
            return box
    raise ValueError(f"Move label with offset_mm or group nearby stops: {stop['name']}")


def markers(c, stops, xy, area, routes):
    keys = [key for key, stop in stops.items() if stop.get("name")]
    require(keys, "Name at least one visible stop")
    reserved = []
    for key in keys:
        x, y = xy[key]
        require(
            not any(intersects((x - 1.5, y - 1.5, 3, 3), box) for box in reserved),
            f"Group these nearby markers: {key}",
        )
        reserved.append((x - 1.5, y - 1.5, 3, 3))
        c.setStrokeColor(SAND)
        c.setLineWidth(0.55)
        c.setFillColor(INK)
        c.circle(x, y, 1.35, fill=1, stroke=1)
    reserved.extend(route_samples(routes))
    for key in sorted(keys, key=lambda k: "offset_mm" not in stops[k]):
        x, y = xy[key]
        box = text_box(x, y, stops[key], reserved, area)
        reserved.append(box)
        left, b, length, height = box
        if (
            math.hypot(
                max(left - x, 0, x - left - length), max(b - y, 0, y - b - height)
            )
            > 4
        ):
            c.setStrokeColor(INK)
            c.setLineWidth(0.18)
            c.line(x, y, max(left, min(x, left + length)), max(b, min(y, b + height)))
        c.setFillColor(SAND)
        c.rect(*box, fill=1, stroke=0)
        label(c, left + 0.7, b + 1.3, stops[key]["name"], 9, length)


def land(c, polygons, project, w, top, base):
    """Clip a local WGS84 GeoJSON land layer to the map panel."""
    c.saveState()
    clip = c.beginPath()
    clip.rect(0, base, w, top - base)
    c.clipPath(clip, stroke=0)
    c.setFillColor("#BBDCDD")
    c.rect(0, base, w, top - base, fill=1, stroke=0)
    c.setFillColor(SAND)
    c.setStrokeColor("#AAC0B9")
    c.setLineWidth(0.25)
    for feature in polygons["features"]:
        geometry = feature["geometry"]
        require(
            geometry["type"] in ("Polygon", "MultiPolygon"), "Expected land polygons"
        )
        group = geometry["coordinates"]
        for polygon in [group] if geometry["type"] == "Polygon" else group:
            path = c.beginPath()
            for ring in polygon:
                path.moveTo(*project(*ring[0]))
                for pt in ring[1:]:
                    path.lineTo(*project(*pt))
                path.close()
            c.drawPath(path, stroke=1, fill=1, fillMode=0)
    c.restoreState()


def draw_map(c, spec, points, legs, polygons=None):
    w, h = spec.get("size_mm", [120, 211])
    sheet(c, w, h, spec["title"])
    modes = list(dict.fromkeys(mode for mode, _ in legs))
    credit = spec.get("credit", "")
    if polygons is not None:
        require(credit, "Credit the local basemap in credit")
    if "road" in modes:
        credit = "© OpenStreetMap contributors · osm.org/copyright" + (
            " · " + credit if credit else ""
        )
    base = legend(c, modes, w, credit or "Výběr zastávek")
    project = projection(
        [*points.values(), *(pt for _, pts in legs for pt in pts)], w, h, base
    )
    if polygons is not None:
        land(c, polygons, project, w, h - 24, base - 8)
    routes = []
    for mode, pts in legs:
        routes.append([project(*p) for p in pts])
        line(c, routes[-1], mode)
    xy = {k: project(*point) for k, point in points.items()}
    markers(c, spec["stops"], xy, (w, h - 24, base - 6), routes)
    c.showPage()


def draw_diary(c, spec):
    rows = spec["diary"]
    require(rows, "Supply reviewed diary entries")
    for start in range(0, len(rows), 10):
        sheet(c, 210, 210, spec.get("diary_title", spec["title"]))
        for i, row in enumerate(rows[start : start + 10]):
            y = 177 - 17 * i
            label(c, 9, y, row["date"], 10, 30, RUST)
            label(c, 41, y, row["title"], 12, 130)
            if row.get("pages"):
                label(c, 174, y, "s. " + str(row["pages"]), 9, 27)
            if row.get("note"):
                label(c, 41, y - 5.5, row["note"], 9, 159)
        c.showPage()
