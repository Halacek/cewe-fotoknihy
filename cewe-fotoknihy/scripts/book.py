"""Inspect, build a fresh editable draft, or compare a saved book to its approved photos."""

import argparse
import hashlib
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from album import blob, describe, document, opened, sheets_for, write_book
from geometry import rect, require
from layout import plan_for
from preflight import inspect_plan
from lettering import verify_lettering


def check_frame(db, area, expected, saved):
    require(
        all(abs(a - b) < 0.1 for a, b in zip(rect(area), expected.box)), "Frame moved"
    )
    image = area.find("image")
    name = image.get("filename", "")
    require(name.startswith("safecontainer:/"), "Not embedded")
    data = blob(db, name.removeprefix("safecontainer:/"))
    digest = hashlib.sha256(data).hexdigest()
    require(digest == expected.photo["sha256"], f"Wrong image: {name}")
    require(
        image.get("useABK") == str(int(expected.correction)), "CEWE correction changed"
    )
    cut = image.find("cutout")
    require(cut is not None, "Missing crop")
    left, top, scale = (float(cut.get(k)) for k in ("left", "top", "scale"))
    x, y, s = expected.crop
    delta = max(
        abs(left - x),
        abs(top - y),
        abs(scale - s) * max(expected.photo["width"], expected.photo["height"]),
    )
    require(scale > 0 and delta < 0.2, "Crop changed")
    quality = image.find("quality")
    score = quality.get("resolution") if quality is not None else None
    print(
        f"  {digest[:12]}  {254 / scale:.0f} ppi  CEWE={score}  ABK={image.get('useABK')}"
    )
    if saved:
        require(score is not None and float(score) == 1, "Inspect resolution in CEWE")


def verify(db, root, sheets, plan, saved):
    owners = {s.page for s in sheets.values()}
    require(
        not any(
            p.findall("area/image") for p in root.findall("page") if p not in owners
        ),
        "Invisible placement on secondary XML page",
    )
    for key, expected in plan.items():
        print("Spread", key)
        areas = sheets[key].page.findall("area[@areatype='imagearea']")
        require(len(areas) == len(expected), "Photo count changed")
        for area, frame in zip(
            sorted(areas, key=rect), sorted(expected, key=lambda f: f.box)
        ):
            check_frame(db, area, frame, saved)
    if sheets["cover"].full_bleed:
        verify_lettering(root, sheets, plan)


def build(source, plan, target):
    require(
        target.suffix.lower() == ".mcfx" and not target.exists(),
        "Choose a new .mcfx filename",
    )
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        path = Path(temp) / "book.mcfx"
        with closing(sqlite3.connect(path)) as db:
            source.backup(db)
            root = document(db)
            with db:
                write_book(db, root, sheets_for(root), plan)
        with opened(path) as db:
            root = document(db)
            verify(db, root, sheets_for(root), plan, False)
        os.link(path, target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("plan", type=Path, nargs="?")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--build", metavar="NEW.mcfx", type=Path)
    group.add_argument("--preflight", action="store_true")
    group.add_argument("--saved", action="store_true")
    args = parser.parse_args()
    if not args.plan and (args.saved or args.build or args.preflight):
        parser.error("Provide a plan")
    with opened(args.project) as db:
        root = document(db)
        if not args.plan:
            return describe(root)
        sheets = sheets_for(root)
        plan = plan_for(args.plan, sheets)
        if args.build or args.preflight:
            inspect_plan(plan, sheets, args.preflight)
        if args.preflight:
            return
        if args.build:
            build(db, plan, args.build)
        else:
            verify(db, root, sheets, plan, args.saved)


if __name__ == "__main__":
    main()
