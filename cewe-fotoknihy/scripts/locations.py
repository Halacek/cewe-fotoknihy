"""Report page locations and optional caption counts from a local book plan."""

import argparse
import json
import math
from collections import Counter
from pathlib import Path

from album import document, opened, sheets_for
from geometry import box_for, edges, require, side_of
from lettering import letter_plan


ASSETS = Path(__file__).resolve().parents[1] / "assets"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def template_sheets(spreads):
    matches = []
    for template in sorted(ASSETS.glob("*.mcfx")):
        with opened(template) as db:
            sheets = sheets_for(document(db))
        if sheets.keys() == spreads.keys():
            matches.append(sheets)
    require(len(matches) == 1, "Expected the spreads of one supported book template")
    return matches[0]


def valid_gps(lat, lon):
    return (
        type(lat) in (float, int)
        and type(lon) in (float, int)
        and -90 <= lat <= 90
        and -180 <= lon <= 180
    )


def location_index(records):
    if isinstance(records, list):
        entries = (
            (row["uuid"], [row.get("date"), row.get("latitude"), row.get("longitude")])
            for row in records
        )
    else:
        require(isinstance(records, dict), "Expected a Photos index or keyed locations")
        entries = records.items()
    index = {}
    for key, record in entries:
        require(
            isinstance(record, list) and len(record) >= 3, "Expected [time, lat, lon]"
        )
        require(key.casefold() not in index, "Duplicate location key")
        index[key.casefold()] = record[:3]
    return index


def reviewed_places(records):
    require(isinstance(records, list), "Expected an array of places")
    for place in records:
        name, lat, lon, radius = (place[k] for k in ("name", "lat", "lon", "radius_km"))
        require(isinstance(name, str) and name.strip(), "Expected a place name")
        require(valid_gps(lat, lon), "Invalid place coordinates")
        require(
            type(radius) in (float, int) and 0 <= radius < math.inf,
            "Expected a finite nonnegative radius_km",
        )
    return records


def distance_km(lat, lon, other_lat, other_lon):
    a, b = map(math.radians, (lat, other_lat))
    delta_lon = math.radians(other_lon - lon)
    haversine = (
        math.sin((b - a) / 2) ** 2
        + math.cos(a) * math.cos(b) * math.sin(delta_lon / 2) ** 2
    )
    return 12742 * math.asin(math.sqrt(min(1, haversine)))


def nearby(lat, lon, places):
    candidates = []
    for place in places:
        distance = distance_km(lat, lon, place["lat"], place["lon"])
        if distance <= place["radius_km"]:
            candidates.append((distance, place["name"]))
    return [
        {"name": name, "distance_km": round(distance, 3)}
        for distance, name in sorted(candidates)
    ]


def photo_location(slot, pick, index, places):
    pid = slot["id"]
    uuid = pick.get("uuid") or slot.get("uuid")
    keys = [uuid.casefold(), pid.casefold()] if uuid else [pid.casefold()]
    time, lat, lon = next(
        (index[key] for key in keys if key in index), (None, None, None)
    )
    gps = valid_gps(lat, lon)
    return {
        "id": pid,
        "uuid": uuid,
        "role": slot.get("role"),
        "time": time or pick.get("date"),
        "gps": [lat, lon] if gps else None,
        "place_candidates": nearby(lat, lon, places) if gps else [],
    }


def frame_pages(sheet, slot):
    left, _, right, _ = edges(box_for(slot["box"]))
    centre = sheet.size[0] / 2
    sides = (
        ["left"]
        if right <= centre
        else ["right"]
        if left >= centre
        else ["left", "right"]
    )
    require(all(side in sheet.sides for side in sides), "Photo frame touches endpaper")
    return tuple(int(sheet.sides[side]) for side in sides)


def page_groups(sheet, slots):
    """Treat one photograph spanning the binding as a single caption group."""
    if len(slots) == 1 and slots[0].get("role") != "map":
        pages = frame_pages(sheet, slots[0])
        if len(pages) == 2:
            return [pages]
    return [(int(page),) for page in sheet.sides.values()]


def caption_counts(key, sheet, lines):
    return Counter(
        int(sheet.sides[side_of(key, sheet.size, box, full_bleed=True)])
        for box, _ in lines
    )


def spread_report(sheet, slots, picks, index, places, counts):
    groups = page_groups(sheet, slots)
    selected = []
    for slot in slots:
        if slot.get("role") == "map":
            continue
        row = photo_location(slot, picks.get(slot["id"], {}), index, places)
        selected.append((frame_pages(sheet, slot), row))
    reports = []
    for pages in groups:
        rows = [row for occupied, row in selected if set(pages).intersection(occupied)]
        report = {
            "pages": pages,
            "panorama": len(pages) == 2,
            "photo_count": len(rows),
            "photos": rows,
        }
        if counts is not None:
            report["caption_count"] = sum(counts[page] for page in pages)
        reports.append(report)
    return reports, selected


def book_report(plan, sheets, index, places, check_captions):
    captions = letter_plan(plan, sheets)[0] if check_captions else {}
    pages, missing_gps, photo_count = [], [], 0
    for key, sheet in sheets.items():
        if key == "cover":
            continue
        counts = (
            caption_counts(key, sheet, captions.get(key, []))
            if check_captions
            else None
        )
        reports, selected = spread_report(
            sheet, plan["spreads"][key], plan.get("picks", {}), index, places, counts
        )
        pages.extend(reports)
        photo_count += len(selected)
        missing_gps.extend(
            {"pages": occupied, "id": row["id"]}
            for occupied, row in selected
            if row["gps"] is None
        )
    report = {"photo_count": photo_count, "pages": pages, "missing_gps": missing_gps}
    if check_captions:
        report["caption_issues"] = [
            {"pages": page["pages"], "caption_count": page["caption_count"]}
            for page in pages
            if page["caption_count"] != 1
        ]
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--locations", type=Path, help="Local UUID or plan ID metadata")
    parser.add_argument(
        "--places", type=Path, help="Local place names with search radii in km"
    )
    parser.add_argument("--check-captions", action="store_true")
    args = parser.parse_args()
    try:
        plan = read_json(args.plan)
        sheets = template_sheets(plan["spreads"])
        index = location_index(read_json(args.locations)) if args.locations else {}
        places = reviewed_places(read_json(args.places)) if args.places else []
        report = book_report(plan, sheets, index, places, args.check_captions)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(bool(report.get("caption_issues")))


if __name__ == "__main__":
    raise SystemExit(main())
