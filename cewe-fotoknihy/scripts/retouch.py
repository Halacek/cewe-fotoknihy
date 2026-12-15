#!/usr/bin/env python3
"""Find potential distractions in full-resolution JPEGs for visual review."""

import argparse
from dataclasses import dataclass
from html import escape
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps


@dataclass(frozen=True)
class Candidate:
    x: int
    y: int
    score: float
    radius: int


def open_jpeg(path):
    with Image.open(path) as source:
        if source.format != "JPEG" or source.mode != "RGB":
            raise ValueError(f"{path.name}: očekávám RGB JPEG v plném rozlišení")
        return ImageOps.exif_transpose(source)


def blurred(gray, radius):
    return np.asarray(gray.filter(ImageFilter.GaussianBlur(radius)), dtype=np.int16)


def patch(values, x, y, radius, step=1):
    return values[
        y - radius : y + radius + 1 : step, x - radius : x + radius + 1 : step
    ]


def peak_patches(response, block_size, threshold, radius, margin):
    """One seed per tile, then reject any seed dominated in its neighbourhood."""
    height, width = response.shape
    rows, columns = height // block_size, width // block_size
    tiles = response[: rows * block_size, : columns * block_size]
    tiles = tiles.reshape(rows, block_size, columns, block_size)
    tile_rows, tile_columns = np.where(tiles.max(axis=(1, 3)) >= threshold)
    for row, column in zip(tile_rows, tile_columns):
        tile = tiles[row, :, column, :]
        dy, dx = divmod(int(tile.argmax()), block_size)
        x, y = int(column) * block_size + dx, int(row) * block_size + dy
        if margin <= x < width - margin and margin <= y < height - margin:
            window = patch(response, x, y, radius)
            if window.max() == response[y, x]:
                yield x, y, int(response[y, x]), window


def footprint(window, peak):
    rows, columns = np.nonzero(window > peak * 0.5)
    return rows.size, int(np.ptp(rows)) + 1, int(np.ptp(columns)) + 1


def flank_texture(window):
    """Measure high-frequency texture along the four sides of a window."""
    edge = window.shape[0] // 4
    outer = (window[:edge], window[-edge:], window[:, :edge], window[:, -edge:])
    return sorted(float(np.abs(side).mean()) for side in outer)


def sharp_candidates(luma, response, light):
    radius = 17
    context_radius = radius if light else 43
    for x, y, peak, window in peak_patches(
        response, 12, 24 if light else 18, radius, context_radius
    ):
        area, height, width = footprint(window, peak)
        if area > 180 or min(height, width) < 2 or max(height, width) > 34:
            continue
        background = float(np.median(patch(luma, x, y, radius)))
        texture = flank_texture(patch(response, x, y, context_radius))
        if light:
            center = int(luma[y, x])
            difference = center - background
            if center < 150 or difference < 30:
                continue
            brightness = min(1, (center - 140) / 70)
            score = (
                difference
                * brightness
                * (peak / difference) ** 0.35
                / (1 + texture[0] / 20)
            )
            yield Candidate(x, y, score, radius)
        elif background >= 95:
            noise = sum(texture) / 4
            score = peak * (background / 180) ** 2 / (1 + (noise / 2.5) ** 2)
            yield Candidate(x, y, score, radius)


def diffuse_candidates(luma, response, sharp):
    radius = 32
    grid_y, grid_x = np.ogrid[-56:57:4, -56:57:4]
    distance = np.hypot(grid_y, grid_x)
    rings = [
        (distance >= inner) & (distance < outer)
        for inner, outer in ((0, 11), (15, 25), (30, 45))
    ]
    annulus = (distance >= 34) & (distance < 54)
    sides = [
        annulus & side for side in (grid_x >= 0, grid_x <= 0, grid_y >= 0, grid_y <= 0)
    ]
    for x, y, peak, window in peak_patches(response, 20, 5, radius, 56):
        _, height, width = footprint(window, peak)
        if min(height, width) < 7 or max(height, width) > min(height, width) * 2.6:
            continue
        if max(height, width) > 2 * radius - 3:
            continue
        neighbourhood = patch(luma, x, y, 56, step=4)
        center, inner, outer = (float(np.median(neighbourhood[ring])) for ring in rings)
        all_sides = (
            min(float(np.median(neighbourhood[side])) for side in sides) - center
        )
        if all_sides < 4 or inner < center + 1 or outer < inner + 1:
            continue
        texture = np.percentile(np.abs(patch(sharp, x, y, 15)), 90)
        variation = flank_texture(window)[1]
        score = float(all_sides / (1 + texture / 4 + variation / 10))
        yield Candidate(x, y, score, radius)


def strongest(candidates, limit, spacing):
    selected = []
    for item in sorted(candidates, key=lambda candidate: candidate.score, reverse=True):
        if any(
            (item.x - other.x) ** 2 + (item.y - other.y) ** 2 < spacing**2
            for other in selected
        ):
            continue
        selected.append(item)
        if len(selected) == limit:
            break
    return selected


def detect(image, limit, placement=None):
    # Replicated border supplies context without inventing reflected objects.
    padding = 64
    gray = Image.fromarray(np.pad(np.asarray(image.convert("L")), padding, mode="edge"))
    luma = blurred(gray, 0.85)
    sharp = luma - blurred(gray, 8)
    diffuse = blurred(gray, 32) - blurred(gray, 6)
    sources = [
        ("Světlé kompaktní detaily", sharp_candidates(luma, sharp, True), 49),
        ("Tmavé kompaktní detaily", sharp_candidates(luma, -sharp, False), 49),
        ("Rozptýlené tmavé skvrny", diffuse_candidates(luma, diffuse, sharp), 75),
    ]
    groups = []
    edges = []
    for label, source, spacing in sources:
        candidates = [
            Candidate(c.x - padding, c.y - padding, c.score, c.radius)
            for c in source
            if padding <= c.x < image.width + padding
            and padding <= c.y < image.height + padding
        ]
        if placement:
            candidates = [c for c in candidates if placement.visible(c)]
        boundary = placement.bounds if placement else (0, 0, image.width, image.height)
        for c in candidates:
            if min(
                c.x - boundary[0],
                c.y - boundary[1],
                boundary[2] - c.x,
                boundary[3] - c.y,
            ) <= max(56, c.radius):
                edges.append(c)
        ranked = prioritize(candidates, placement)
        groups.append((label, strongest(ranked, limit, spacing)))
    groups.append(
        (
            "Samostatná kontrola krajů",
            strongest(prioritize(edges, placement), limit, 49),
        )
    )
    return groups


@dataclass(frozen=True)
class Placement:
    label: str
    bounds: tuple
    mm_per_pixel: float

    def visible(self, candidate):
        x0, y0, x1, y1 = self.bounds
        r = candidate.radius
        return (
            candidate.x + r > x0
            and candidate.x - r < x1
            and candidate.y + r > y0
            and candidate.y - r < y1
        )


def prioritize(candidates, placement):
    if placement is None:
        return candidates
    return [
        Candidate(
            c.x, c.y, c.score * min(1, 2 * c.radius * placement.mm_per_pixel), c.radius
        )
        for c in candidates
    ]


def placement_for(label, frame, sheet):
    x, y, w, h = frame.box
    dx, dy, scale = frame.crop
    sw, sh = sheet.size
    bounds = (
        (max(x, 0) - x - dx) / scale,
        (max(y, 0) - y - dy) / scale,
        (min(x + w, sw) - x - dx) / scale,
        (min(y + h, sh) - y - dy) / scale,
    )
    return Placement(label, bounds, scale / 10)


def planned_images(project, path):
    from album import opened, document, sheets_for
    from layout import plan_for

    with opened(project) as db:
        sheets = sheets_for(document(db))
    plan = plan_for(path, sheets)
    for key, frames in plan.items():
        for number, frame in enumerate(frames, 1):
            frame.read()  # Validate approved bytes and orientation before analysis.
            yield (
                Path(frame.photo["file"]),
                placement_for(f"{key} / {number}", frame, sheets[key]),
            )


def mark(draw, x, y, radius):
    bounds = (x - radius, y - radius, x + radius, y + radius)
    draw.ellipse(bounds, outline="black", width=3)
    draw.ellipse(bounds, outline="#ffde42", width=1)


def save_png(image, path):
    profile = image.info.get("icc_profile")
    image.save(path, icc_profile=profile)


def write_crop(image, output, stem, candidate, number, placement=None):
    half = 92
    left = max(0, candidate.x - half)
    top = max(0, candidate.y - half)
    crop = image.crop(
        (
            left,
            top,
            min(image.width, candidate.x + half),
            min(image.height, candidate.y + half),
        )
    )
    mark(ImageDraw.Draw(crop), candidate.x - left, candidate.y - top, candidate.radius)
    filename = f"{stem}-{number:02}.png"
    save_png(crop, output / filename)
    caption = f"{number}. x {candidate.x}, y {candidate.y}"
    if placement:
        caption += f" · kontrolní okolí Ø {2 * candidate.radius * placement.mm_per_pixel:.2f} mm"
    return (
        f'<figure id="{stem}-{number}"><img class="detail" src="{filename}" '
        f'width="{crop.width}" height="{crop.height}" alt="Výřez {caption}">'
        f"<figcaption>{caption}</figcaption></figure>"
    )


def write_overview(image, output, stem, candidates, placement=None):
    overview = image.copy()
    overview.thumbnail((980, 650), Image.Resampling.LANCZOS)
    sx, sy = overview.width / image.width, overview.height / image.height
    draw = ImageDraw.Draw(overview)
    if placement:
        x0, y0, x1, y1 = placement.bounds
        draw.rectangle((x0 * sx, y0 * sy, x1 * sx, y1 * sy), outline="#00d8ff", width=2)
    for number, candidate in enumerate(candidates, 1):
        x, y = round(candidate.x * sx), round(candidate.y * sy)
        mark(draw, x, y, 6)
        label = str(number)
        label_x = min(x + 7, max(0, overview.width - 8 * len(label)))
        draw.text(
            (label_x, max(0, y - 8)),
            label,
            fill="#ffde42",
            stroke_width=1,
            stroke_fill="black",
        )
    filename = f"{stem}-overview.png"
    save_png(overview, output / filename)
    return (
        f'<img class="overview" src="{filename}" alt="Poloha kandidátů v celém snímku">'
    )


def image_section(path, output, index, limit, placement=None):
    image = open_jpeg(path)
    groups = detect(image, limit, placement)
    stem = f"snimek-{index:03}"
    candidates = [candidate for _, group in groups for candidate in group]
    overview = write_overview(image, output, stem, candidates, placement)
    sections = [
        f"<article><h2>{escape(path.name)} {escape(placement.label) if placement else ''}</h2>",
        f"<p>Výřez zdroje (px): {placement.bounds}; měřítko {placement.mm_per_pixel:.4f} mm/px</p>"
        if placement
        else "",
        f"<p>{image.width} × {image.height} px · {len(candidates)} kandidátů</p>",
        overview,
    ]
    number = 1
    for label, group in groups:
        if group:
            sections.append(f'<h3>{label}</h3><div class="details">')
            for candidate in group:
                sections.append(
                    write_crop(image, output, stem, candidate, number, placement)
                )
                number += 1
            sections.append("</div>")
    return "\n".join([*sections, "</article>"])


def write_report(output, sections):
    title = "Místa k prohlédnutí před retuší"
    html = f"""<!doctype html>
<html lang="cs"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>{title}</title>
<style>
body {{font: 1rem system-ui,sans-serif; margin: 2rem auto; max-width: 70rem; padding: 0 1rem;}}
article {{border-top: 1px solid #aaa; margin-top: 2.5rem;}}
.overview {{display: block; max-width: 100%; height: auto;}}
.details {{display: flex; flex-wrap: wrap; gap: .75rem;}}
figure {{margin: 0;}}
.detail {{display: block; max-width: none;}}
figcaption {{font-variant-numeric: tabular-nums;}}
</style>
<h1>{title}</h1>
<p>Kruh ukazuje místo navržené ke kontrole. Zda je detail rušivý, posuďte v celé fotografii.
Výřezy mají původní rozlišení. Souřadnice jsou v pixelech od levého horního rohu orientovaného snímku.</p>
{sections}
</html>
"""
    (output / "index.html").write_text(html, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", required=True, type=Path, help="nová složka pro kontrolní přehled"
    )
    parser.add_argument(
        "--limit", type=int, default=12, help="počet výřezů v každé skupině na snímek"
    )
    parser.add_argument("--plan", type=Path, help="schválený plán knihy")
    parser.add_argument("--project", type=Path, help="šablona CEWE pro geometrii plánu")
    parser.add_argument("jpeg", nargs="*", type=Path)
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit musí být kladné celé číslo")
    if (
        bool(args.plan) != bool(args.project)
        or (args.plan and args.jpeg)
        or not (args.plan or args.jpeg)
    ):
        parser.error("zadejte JPEGy nebo dvojici --plan a --project")
    try:
        inputs = (
            list(planned_images(args.project, args.plan))
            if args.plan
            else [(p, None) for p in args.jpeg]
        )
        args.out.mkdir()
        sections = []
        for index, (path, placement) in enumerate(inputs, 1):
            sections.append(image_section(path, args.out, index, args.limit, placement))
        write_report(args.out, "\n".join(sections))
    except (OSError, ValueError) as error:
        parser.exit(1, f"retouch: {error}\n")
    print(args.out / "index.html")


if __name__ == "__main__":
    main()
