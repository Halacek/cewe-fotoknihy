"""Compare two CEWE plans and optionally their full-size, one-spread-per-page PDFs."""

import argparse
import hashlib
import json
import re
import sys
from contextlib import closing
from pathlib import Path

from geometry import box_for, require
from layout import make_frame, read_photos
from lettering import text_style


def spread_order(keys):
    return sorted(keys, key=lambda key: 0 if key == "cover" else int(key))


def checked_object(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "Duplicate JSON object key")
    return result


def frame_signature(slot, photos, picks, verified):
    photo_id = slot["id"]
    photo, pick = photos[photo_id], picks[photo_id]
    box = box_for(slot["box"])
    require(min(box[2:]) > 0, "Empty photo frame")
    frame = make_frame(photo, pick, slot, box)
    source = (photo["file"], photo["sha256"], photo["width"], photo["height"])
    if source not in verified:
        frame.read()
        verified.add(source)
    return photo["sha256"], frame.box, frame.crop, frame.correction


def spread_signature(slots, lines, photos, picks, verified):
    frames = [frame_signature(slot, photos, picks, verified) for slot in slots]
    return {
        label: tuple(frame[index] for frame in frames)
        for index, label in enumerate(("photos", "frames", "crop", "ABK"))
    } | {"text": tuple((box_for(box), text_style(style)) for box, *style in lines)}


def read_plan(path, verified):
    plan = json.loads(
        path.read_text(encoding="utf-8"), object_pairs_hook=checked_object
    )
    spreads = plan["spreads"]
    require(isinstance(spreads, dict) and "cover" in spreads, "Missing cover spread")
    require(
        all(key == "cover" or re.fullmatch(r"[1-9][0-9]*", key) for key in spreads),
        "Invalid spread key",
    )
    lines = plan.get("text", {})
    require(
        isinstance(lines, dict) and lines.keys() <= spreads.keys(),
        "Unknown text spread",
    )
    photos = read_photos(path.parent, plan["proofs"])
    result = {}
    for key, slots in spreads.items():
        try:
            require(isinstance(slots, list), "Expected a list of photo frames")
            require(
                isinstance(lines.get(key, []), list), "Expected a list of text frames"
            )
            result[key] = spread_signature(
                slots, lines.get(key, []), photos, plan["picks"], verified
            )
        except (ValueError, KeyError, TypeError, OSError) as exc:
            raise ValueError(f"{path}, spread {key}: {exc}") from exc
    result["cover"]["spine"] = text_style(plan["spine"]) if "spine" in plan else None
    return result


def pdf_signature(doc, index):
    with closing(doc[index]) as page, closing(page.render(scale=2)) as bitmap:
        with bitmap.to_pil() as image:
            return page.get_size(), image.size, hashlib.sha256(image.tobytes()).digest()


def pdf_changes(paths, keys):
    try:
        from pypdfium2 import PdfDocument
    except ImportError as exc:
        raise ValueError(
            "PDF comparison requires the optional pypdfium2 package"
        ) from exc
    with PdfDocument(paths[0]) as old, PdfDocument(paths[1]) as new:
        require(
            len(old) == len(new) == len(keys),
            f"PDF page counts {len(old)} and {len(new)}; expected {len(keys)} in each",
        )
        return {
            key
            for index, key in enumerate(keys)
            if pdf_signature(old, index) != pdf_signature(new, index)
        }


def compare(old, new, pdf=None):
    removed = spread_order(old.keys() - new.keys())
    added = spread_order(new.keys() - old.keys())
    require(
        not (removed or added), f"Spread sets differ (removed {removed}, added {added})"
    )
    keys = spread_order(old)
    visual = pdf_changes(pdf, keys) if pdf else set()
    return {
        key: [label for label in old[key] if old[key][label] != new[key][label]]
        + (["PDF"] if key in visual else [])
        for key in keys
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("old_plan", type=Path)
    parser.add_argument("new_plan", type=Path)
    parser.add_argument("--pdf", type=Path, nargs=2, metavar=("OLD.pdf", "NEW.pdf"))
    parser.add_argument("--expect", nargs="*", metavar="SPREAD")
    args = parser.parse_args()
    try:
        verified = set()
        old = read_plan(args.old_plan, verified)
        new = read_plan(args.new_plan, verified)
        expected = set(args.expect) if args.expect is not None else None
        require(
            expected is None or expected <= old.keys() | new.keys(),
            "Unknown expected spread",
        )
        changes = {
            key: labels for key, labels in compare(old, new, args.pdf).items() if labels
        }
    except (ValueError, KeyError, TypeError, OSError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    for key, labels in changes.items():
        print(f"{key}: {', '.join(labels)}")
    if not changes:
        print("No changes")
    if expected is not None and expected != changes.keys():
        unexpected = spread_order(changes.keys() - expected)
        missing = spread_order(expected - changes.keys())
        print(
            f"Unexpected changes: {unexpected}; missing changes: {missing}",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
