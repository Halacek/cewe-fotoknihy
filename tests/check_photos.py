"""Synthetic metadata contract checks; no Photos library access."""

import datetime as dt
import importlib.util
from pathlib import Path
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import json

for name in ("osxphotos", "osxphotos.photoexporter", "osxphotos.exportoptions"):
    sys.modules[name] = ModuleType(name)
sys.modules["osxphotos.photoexporter"].PhotoExporter = object
sys.modules["osxphotos.exportoptions"].ExportOptions = object
spec = importlib.util.spec_from_file_location(
    "photos", Path(__file__).resolve().parents[1] / "cewe-fotoknihy/scripts/photos.py"
)
photos = importlib.util.module_from_spec(spec)
spec.loader.exec_module(photos)
uid = "00000000-0000-0000-0000-000000000001"
p = SimpleNamespace(
    uuid=uid,
    original_filename="sample.jpg",
    date=dt.datetime(2026, 1, 1, 12),
    hasadjustments=False,
    favorite=False,
    live_photo=False,
    burst=True,
    burst_key_photo=SimpleNamespace(uuid="series-a"),
    burst_photos=[],
    screenshot=False,
    width=100,
    height=100,
    original_width=100,
    original_height=100,
    path="synthetic",
    hidden=False,
    shared=False,
    syndicated=False,
)
row = photos.describe(p)
assert row["burst_id"] == "series-a"
assert "latitude" not in row and "longitude" not in row
p.location = (0.25, -0.75)
located = photos.describe(p, locations=True)
assert (located["latitude"], located["longitude"]) == p.location
p.location = None
assert photos.describe(p, locations=True)["latitude"] is None
p.burst_key_photo = None
assert photos.describe(p)["burst_id"] == uid
p.burst = False
assert photos.describe(p)["burst_id"] is None
with tempfile.TemporaryDirectory() as directory:
    base = Path(directory)
    index = base / "index.json"
    index.write_text(json.dumps([row]))
    ids = base / "ids.txt"
    ids.write_text(uid + "\n" + uid + "\n")
    assert len(photos.selected(index, ids)) == 1
    photos.osxphotos.PhotosDB = lambda: SimpleNamespace(photos=lambda **kwargs: [p])
    photos.export_one = lambda *args: {"file": "synthetic.jpg", "version": "original"}
    args = SimpleNamespace(
        index=index, ids=ids, out=base / "export", version="original", icloud=False
    )
    assert photos.export(args) == 0
    exported = json.loads((args.out / "export.json").read_text())[0]
    assert all(exported[k] == row[k] for k in ("name", "date", "burst", "burst_id"))
    ids.write_text("00000000-0000-0000-0000-000000000002")
    try:
        photos.selected(index, ids)
    except ValueError:
        pass
    else:
        raise AssertionError("Unknown UUID accepted")
print("Photos metadata synthetic checks passed")
