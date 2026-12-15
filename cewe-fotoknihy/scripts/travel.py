"""Create only the requested local travel outputs from reviewed stops."""

import argparse
import io
import math
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from geometry import require
from locations import read_json, valid_gps
from roads import Roads, road_lines
from travel_print import draw_map, draw_diary, fonts, MODES


def point(coords):
    lon, lat = coords
    require(valid_gps(lat, lon), "Use [longitude, latitude] in WGS84")
    return lon, lat


def stop_points(stops):
    require(isinstance(stops, dict) and stops, "Supply named stops")
    return {key: point(stop["xy"]) for key, stop in stops.items()}


def road_network(path, points, padding):
    require(path is not None, "Road legs require --roads with a local SHP layer")
    require(math.isfinite(padding) and padding > 0, "Invalid road margin")
    x, y = zip(*points)
    bbox = (min(x) - padding, min(y) - padding, max(x) + padding, max(y) + padding)
    return Roads(road_lines(path, bbox))


def resolve(spec, path=None):
    points = stop_points(spec["stops"])
    legs = spec.get("legs", [])
    road_points = [
        points[key] for leg in legs if leg["mode"] == "road" for key in leg["via"]
    ]
    network = None
    resolved = []
    for i, leg in enumerate(legs, 1):
        try:
            mode = leg["mode"]
            require(mode in MODES, "Unknown transport mode")
            keys = leg["via"]
            require(
                isinstance(keys, list) and len(keys) >= 2, "Supply ordered stop IDs"
            )
            line = [points[key] for key in keys]
            if mode == "road":
                if network is None:
                    network = road_network(
                        path, road_points, spec.get("margin_deg", 0.5)
                    )
                line = network.route(line, leg.get("snap_km", 1))
            resolved.append((mode, line))
        except (ValueError, KeyError) as exc:
            raise ValueError(f"Leg {i}: {exc}") from exc
    return points, resolved


def pdf(title, draw):
    data = io.BytesIO()
    canvas = Canvas(data)
    canvas.setTitle(title)
    draw(canvas)
    canvas.save()
    return data.getvalue()


def outputs(args, spec):
    fonts(spec.get("font"))
    title = spec["title"]
    if args.map:
        points, legs = resolve(spec, args.roads)
        polygons = read_json(args.land) if args.land else None
        yield args.map, pdf(title, lambda c: draw_map(c, spec, points, legs, polygons))
    if args.diary:
        yield args.diary, pdf(title, lambda c: draw_diary(c, spec))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trip", type=Path)
    parser.add_argument("--land", type=Path, help="Local GeoJSON land polygons")
    parser.add_argument("--roads", type=Path)
    parser.add_argument("--map", type=Path)
    parser.add_argument("--diary", type=Path)
    args = parser.parse_args()
    files = [f for f in (args.map, args.diary) if f]
    if (
        not files
        or len(set(files)) != len(files)
        or any(f.exists() or f.suffix.lower() != ".pdf" for f in files)
    ):
        parser.error("Choose distinct new PDF files for --map and/or --diary")
    try:
        ready = list(outputs(args, read_json(args.trip)))
        for path, data in ready:
            with path.open("xb") as out:
                out.write(data)
    except (ValueError, TypeError, KeyError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
