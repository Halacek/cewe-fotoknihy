"""Bounded Apple Photos search and UUID-selected still export via osxphotos run."""

import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import sys
from unicodedata import normalize
from uuid import UUID

import osxphotos
from osxphotos.photoexporter import PhotoExporter
from osxphotos.exportoptions import ExportOptions


def key(name):
    return normalize("NFC", name or "").casefold()


def visible(photo):
    return not (
        photo.hidden
        or photo.shared
        or (photo.syndicated and not photo.saved_to_library)
    )


def matching(db, args):
    albums = None
    if args.album:
        matches = [
            a
            for a in db.album_info
            if a.uuid == args.album or key(a.title) == key(args.album)
        ]
        if len(matches) != 1:
            raise ValueError(
                f"Expected 1 ordinary album. Matches (use UUID): {[a.uuid for a in matches]}"
            )
        albums = {p.uuid for p in matches[0].photos}

    # Buffer the query for timezone boundaries. Filter on each photo's local calendar date.
    def bound(date, delta):
        if date:
            return dt.datetime.combine(date + dt.timedelta(days=delta), dt.time())

    photos = db.photos(
        movies=False, from_date=bound(args.start, -2), to_date=bound(args.until, 2)
    )
    names = {key(name) for name in args.name}
    for p in photos:
        if not visible(p) or albums is not None and p.uuid not in albums:
            continue
        if args.start and not args.start <= p.date.date() < args.until:
            continue
        if names and key(p.original_filename) not in names:
            continue
        if args.person and key(args.person) not in map(key, p.persons):
            continue
        if args.favorites and not p.favorite:
            continue
        yield p


def burst_id(p):
    if not p.burst:
        return None
    lead = p.burst_key_photo
    if lead:
        return lead.uuid
    return min([p.uuid, *(member.uuid for member in p.burst_photos)])


def describe(p, *, locations=False):
    row = dict(
        uuid=p.uuid,
        name=p.original_filename,
        date=p.date.isoformat(),
        edited=bool(p.hasadjustments),
        favorite=bool(p.favorite),
        live=bool(p.live_photo),
        burst=bool(p.burst),
        burst_id=burst_id(p),
        screenshot=bool(p.screenshot),
        current_size=[p.width, p.height],
        original_size=[p.original_width, p.original_height],
        local=bool(p.path),
        edited_local=bool(p.path_edited) if p.hasadjustments else False,
    )

    if locations:
        lat, lon = p.location or (None, None)
        row.update(latitude=lat, longitude=lon)
    return row


def copy_preview(p, folder):
    for file in p.path_derivatives:
        source = Path(file)
        if (
            source.suffix.lower() in (".jpg", ".jpeg", ".heic", ".png")
            and source.is_file()
        ):
            target = folder / f"PREVIEW-{p.uuid}{source.suffix.lower()}"
            shutil.copyfile(source, target)
            return target.name
    return None


def write(path, data):
    with path.open("x", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)


def scan(args):
    if bool(args.start) != bool(args.until) or args.start and args.start >= args.until:
        raise ValueError("Supply both --start and exclusive --until in order")
    if not any((args.album, args.start, args.name)):
        raise ValueError("Bound the search by date range, album or exact filename")
    if any(
        not name.strip()
        for name in [*args.name, args.person, args.album]
        if name is not None
    ):
        raise ValueError("Empty filters are not allowed")
    args.out.mkdir(mode=0o700)
    db = osxphotos.PhotosDB()
    rows = []
    for p in sorted(matching(db, args), key=lambda p: (p.date, p.uuid)):
        item = describe(p, locations=args.locations)
        if args.previews:
            try:
                item["preview"] = copy_preview(p, args.out)
            except OSError as error:
                item["preview_error"] = str(error)
        rows.append(item)
    write(args.out / "index.json", rows)
    print(
        len(rows),
        "candidates,",
        sum(bool(r.get("preview")) for r in rows),
        "local previews",
    )


def selected(index, ids):
    eligible = {p["uuid"]: p for p in json.loads(index.read_text(encoding="utf-8"))}
    wanted = dict.fromkeys(
        str(UUID(v.strip())).upper() for v in ids.read_text().splitlines() if v.strip()
    )
    if not wanted or not wanted.keys() <= eligible.keys():
        raise ValueError("Select at least one exact UUID and only from this index")
    return {u: eligible[u] for u in wanted}


def export_one(p, out, version, cloud):
    edited = version == "current" and p.hasadjustments
    local = p.path_edited if edited else p.path
    if not local and not cloud:
        raise ValueError("Requested version unavailable locally")
    if not local and (p.burst or p.has_raw):
        raise ValueError("Check exact burst/RAW version in Photos")
    dest = out / p.uuid
    dest.mkdir(mode=0o700)
    options = ExportOptions(
        edited=bool(edited),
        increment=False,
        download_missing=cloud,
        use_photokit=True,
        live_photo=False,
        raw_photo=False,
        use_photos_export=False,
        export_as_hardlink=False,
    )
    result = PhotoExporter(p).export(str(dest), options=options)
    if result.error or len(result.exported) != 1:
        raise ValueError(f"Expected a single still, errors: {result.error}")
    path = Path(result.exported[0])
    if (
        not path.is_file()
        or not path.stat().st_size
        or path.resolve().parent != dest.resolve()
    ):
        raise ValueError("Missing or unexpected export path")
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    return dict(
        file=str(path.resolve()),
        sha256=digest,
        version="edited" if edited else "original",
    )


def export(args):
    wanted = selected(args.index, args.ids)
    args.out.mkdir(mode=0o700)
    db = osxphotos.PhotosDB()
    photos = {
        p.uuid: p for p in db.photos(uuid=list(wanted), movies=False) if visible(p)
    }
    rows = []
    for uid, entry in wanted.items():
        row = {
            "uuid": uid,
            **{k: entry.get(k) for k in ("name", "date", "burst", "burst_id")},
        }
        try:
            p = photos.get(uid)
            if (
                not p
                or p.original_filename != entry["name"]
                or p.date.isoformat() != entry["date"]
            ):
                raise ValueError("Asset changed or unavailable, repeat scoped scan")
            row.update(export_one(p, args.out, args.version, args.icloud))
        except Exception as error:
            row["error"] = str(error)
        rows.append(row)
    write(args.out / "export.json", rows)
    failed = sum("error" in r for r in rows)
    print(len(rows) - failed, "stills,", failed, "unavailable")
    return int(bool(failed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(required=True)
    search = modes.add_parser("scan")
    search.add_argument("out", type=Path)
    search.add_argument("--start", type=dt.date.fromisoformat)
    search.add_argument("--until", type=dt.date.fromisoformat)
    search.add_argument("--album")
    search.add_argument("--person")
    search.add_argument("--name", action="append", default=[])
    search.add_argument("--favorites", action="store_true")
    search.add_argument("--previews", action="store_true")
    search.add_argument(
        "--locations",
        action="store_true",
        help="Include private GPS coordinates in the local index",
    )
    search.set_defaults(run=scan)
    pull = modes.add_parser("export")
    pull.add_argument("index", type=Path)
    pull.add_argument("ids", type=Path)
    pull.add_argument("out", type=Path)
    pull.add_argument("--version", choices=("original", "current"), required=True)
    pull.add_argument("--icloud", action="store_true")
    pull.set_defaults(run=export)
    args = parser.parse_args()
    return args.run(args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as error:
        sys.exit(str(error))
