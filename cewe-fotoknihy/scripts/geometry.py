"""Geometry and units for the supported CEWE book layouts."""

import math


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def numbers(values, n):
    require(
        len(values) == n
        and all(type(v) in (float, int) and math.isfinite(v) for v in values),
        f"Expected {n} numbers: {values}",
    )
    return tuple(values)


def intersects(a, b):
    x, y, w, h = a
    u, v, s, t = b
    return x < u + s and u < x + w and y < v + t and v < y + h


def rect(area):
    pos = area.find("position")
    require(float(pos.get("rotation", 0)) == 0, "Review rotated frame in CEWE")
    return tuple(float(pos.get(k)) for k in ("left", "top", "width", "height"))


def box_for(values):
    return tuple(round(v * 10, 5) for v in numbers(values, 4))


def edges(box):
    x, y, w, h = box
    return x, y, round(x + w, 5), round(y + h, 5)


def side_of(key, size, box, full_bleed=False):
    # Design insets for text, and for photos on the original inset route.
    width, height = size
    x, y, w, h = box
    outer, inner = (150, 200) if key == "cover" else (80, 120 if full_bleed else 140)
    inner = max(inner, spine_half(key, width) + 150) if key == "cover" else inner
    require(
        w > 0
        and h > 0
        and x >= outer
        and y >= outer
        and x + w <= width - outer
        and y + h <= height - outer,
        "Frame outside working margins",
    )
    if x + w <= width / 2 - inner:
        return "left"
    require(x >= width / 2 + inner, "Frame enters binding zone")
    return "right"


def bleed_edges(key, sheet):
    width, height = sheet.size
    bleed = 100 if key == "cover" else 30
    left = -bleed if "left" in sheet.sides else width / 2
    right = width + bleed if "right" in sheet.sides else width / 2
    return left, -bleed, right, height + bleed


def check_bleed_box(key, sheet, box, slot):
    left, top, right, bottom = bleed_edges(key, sheet)
    x, y, r, b = edges(box)
    require(
        left <= x < r <= right and top <= y < b <= bottom,
        "Frame outside bleed or on endpaper",
    )
    across = slot.get("across", False)
    require(
        type(across) is bool and across == (x < sheet.size[0] / 2 < r),
        "Use across:true for every frame that crosses the binding",
    )


def check_bleed_coverage(key, sheet, boxes):
    left, top, right, bottom = bleed_edges(key, sheet)
    if key == "cover":
        require(len(boxes) == 1, "Use one image on the whole cover")
    boxes = [edges(box) for box in boxes]
    rows = sorted(
        {top, bottom, *(y for _, y, _, _ in boxes), *(b for _, _, _, b in boxes)}
    )
    for row in rows[:-1]:
        edge = left
        for x, r in sorted((x, r) for x, y, r, b in boxes if y <= row < b):
            require(x == edge, "Gap or overlap between full-bleed frames")
            edge = r
        require(edge == right, "Spread is not fully covered to the bleed")


def spine_half(key, width):
    """Distance from centre line to the edge of the ALB41 spine."""
    return (width - 5500) / 2 if key == "cover" and width >= 5500 else 0


def project_box(frame, region):
    x, y, _, _ = frame.box
    dx, dy, scale = frame.crop
    u, v, w, h = region
    pw, ph = (frame.photo[k] * scale for k in ("width", "height"))
    return x + dx + u * pw, y + dy + v * ph, w * pw, h * ph
