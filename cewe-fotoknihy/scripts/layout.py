"""Match reviewed content to spreads. Input geometry is in mm, cutouts in CEWE tenths of a mm."""

import hashlib
import io
import json
import math
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from geometry import box_for, check_bleed_box, check_bleed_coverage, numbers, side_of
from geometry import intersects as intersects
from geometry import require as require
from lettering import letter_plan


def read_photos(folder, proofs):
    photos = {}
    for name in proofs:
        for entry in json.loads((folder / name).read_text(encoding="utf-8")):
            if entry.get("error") or entry.get("previewOnly"):
                continue
            key = entry["sha256"][:12]
            if key in photos:
                require(photos[key]["sha256"] == entry["sha256"], f"ID collision {key}")
                continue
            photos[key] = entry
    return photos


def reviewed(photo, pick):
    decision = pick.get("eyes")
    faces = photo["faces"]
    require(
        decision in {"open", "intentional", "none", "exception"},
        "Unreviewed or rejected expression",
    )
    skipped = set(pick.get("ignore", []))
    require(skipped <= set(range(1, len(faces) + 1)), "Invalid face number")
    if photo.get("warnings") or skipped or decision in {"intentional", "exception"}:
        require(
            str(pick.get("note") or "").strip(), "Record the visual check and exception"
        )
    protected = [b for i, b in enumerate(faces, 1) if i not in skipped]
    require(not protected or decision != "none", "Detected faces still require review")
    protected.extend(pick.get("keep", []))
    protected.extend(pick.get("subjects", []))
    require(protected or decision == "none", "Mark undetected subject in keep")
    return protected


def axis_offset(size, frame, intervals, focus, padding):
    """Fit all protected regions. Never override a deliberate crop."""
    overflow = max(0, size - frame)
    low, high = 0, overflow
    for a, length in intervals:
        require(0 <= a < a + length <= 1.000001, "Bad normalized subject box")
        low = max(low, (a + length) * size + padding - frame)
        high = min(high, a * size - padding)
    require(
        low <= high + 1e-6, "Subject clipped: change frame shape, inset or photograph"
    )
    if focus is None:
        return -min(max(overflow / 2, low), high)
    require(
        0 <= focus <= 1 and low - 1e-6 <= focus * overflow <= high + 1e-6,
        "Chosen crop cuts through protected region",
    )
    return -focus * overflow


def cutout(pixels, frame, boxes, slot):
    width, height = pixels
    w, h = frame
    zoom = numbers([slot.get("zoom", 1)], 1)[0]
    require(zoom >= 1, "Zoom must fill the whole frame")
    scale = max(w / width, h / height) * zoom
    padding = slot.get("pad", 3) * 10
    require(math.isfinite(padding) and padding >= 0, "Bad subject padding")
    fx, fy = numbers(slot["focus"], 2) if "focus" in slot else (None, None)
    boxes = [numbers(b, 4) for b in boxes]
    left = axis_offset(
        width * scale, w, [(x, bw) for x, _, bw, _ in boxes], fx, padding
    )
    top = axis_offset(
        height * scale, h, [(y, bh) for _, y, _, bh in boxes], fy, padding
    )
    return (left, top, scale)


@dataclass(frozen=True)
class Frame:
    photo: dict
    box: tuple
    crop: tuple
    correction: bool

    def read(self):
        data = Path(self.photo["file"]).read_bytes()
        require(
            hashlib.sha256(data).hexdigest() == self.photo["sha256"],
            "Source changed since review",
        )
        with Image.open(io.BytesIO(data)) as im:
            require(
                im.format in ("JPEG", "MPO") and im.mode in ("RGB", "L"),
                "Use an RGB JPEG",
            )
            im.load()
            size = (
                im.size[::-1] if im.getexif().get(274, 1) in (5, 6, 7, 8) else im.size
            )
        require(
            size == (self.photo["width"], self.photo["height"]),
            "Orientation or dimensions changed",
        )
        return data


def check_subject(frame, subject, size, key):
    """Check the protected silhouette in visible coordinates after trim."""
    x, y, w, h = frame.box
    dx, dy, scale = frame.crop
    sx, sy, sw, sh = subject
    full_w, full_h = (frame.photo[k] * scale for k in ("width", "height"))
    left, top = x + dx + sx * full_w, y + dy + sy * full_h
    right, bottom = left + sw * full_w, top + sh * full_h
    width, height = size
    margin = 50
    require(
        max(x, 0) + margin <= left
        and right <= min(x + w, width) - margin
        and max(0, y) + margin <= top
        and bottom <= min(y + h, height) - margin,
        "Protected subject too close to trim or adjoining frame",
    )
    half_gap = (
        (width - 5500) / 2 + margin if key == "cover" and width >= 5500 else margin
    )
    require(
        right <= width / 2 - half_gap or left >= width / 2 + half_gap,
        "Protected subject crosses binding or spine",
    )


class BookPlan(dict):
    def __init__(self, text, spine):
        super().__init__()
        self.text = text
        self.spine = spine


def make_spread(key, sheet, slots, photos, picks, seen, quiet):
    result = []
    used = set()
    for slot in slots:
        pid = slot["id"]
        require(pid in photos and pid in picks, f"Missing proof or decision: {pid}")
        require(pid not in seen or slot.get("repeat") is True, f"Duplicate {pid}")
        photo, pick = photos[pid], picks[pid]
        box = box_for(slot["box"])
        if sheet.full_bleed:
            check_bleed_box(key, sheet, box, slot)
        else:
            side = side_of(key, sheet.size, box)
            require(side in sheet.sides, "Endpaper is not editable")
            require(
                not any(intersects(other.box, box) for other in result),
                "Overlapping frames",
            )
            used.add(side)
        keep = reviewed(photo, pick)
        crop = cutout((photo["width"], photo["height"]), box[2:], keep, slot)
        abk = pick.get("abk", False)
        require(
            type(abk) is bool and not (abk and pick.get("developed")),
            "Double correction or invalid ABK",
        )
        frame = Frame(photo, box, crop, abk)
        for subject in pick.get("subjects", []):
            check_subject(frame, subject, sheet.size, key)
        result.append(frame)
        seen.add(pid)
    if sheet.full_bleed:
        check_bleed_coverage(key, sheet, [frame.box for frame in result])
        return result
    for side in sheet.sides.keys() - used:
        label = sheet.sides[side]
        require(
            str(quiet.get(label) or "").strip(),
            f"No photo or intentional quiet page: {label}",
        )
    return result


def plan_for(path, sheets):
    plan = json.loads(path.read_text(encoding="utf-8"))
    photos = read_photos(path.parent, plan["proofs"])
    require(
        set(plan["spreads"]) == set(sheets), "Expected spreads: " + ", ".join(sheets)
    )
    text, spine = (
        letter_plan(plan, sheets) if sheets["cover"].full_bleed else ({}, None)
    )
    result = BookPlan(text, spine)
    seen = set()
    for key, sheet in sheets.items():
        try:
            result[key] = make_spread(
                key,
                sheet,
                plan["spreads"][key],
                photos,
                plan["picks"],
                seen,
                plan.get("quiet", {}),
            )
        except (ValueError, KeyError, TypeError) as exc:
            raise ValueError(f"Spread {key}: {exc}") from exc
    return result
