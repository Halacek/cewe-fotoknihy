import copy
import hashlib
import json
import sqlite3
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image

from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[1]
skill = root / "cewe-fotoknihy"
scratch = TemporaryDirectory()
work = Path(scratch.name)
sys.path.insert(0, str(skill / "scripts"))

from album import document, opened, sheets_for  # noqa: E402

photo = work / "synthetic.jpg"
Image.new("RGB", (4200, 2800), (164, 128, 90)).save(photo, quality=90)
sha = hashlib.sha256(photo.read_bytes()).hexdigest()
pid = sha[:12]
(work / "proofs.json").write_text(
    json.dumps([dict(file=str(photo), sha256=sha, width=4200, height=2800, faces=[])])
)


def slot(box, across=False):
    return dict(id=pid, box=box, across=across, role="story", repeat=True)


def command(template, plan, *args, error=None):
    (work / "plan.json").write_text(json.dumps(plan))
    result = subprocess.run(
        [
            sys.executable,
            str(skill / "scripts/book.py"),
            str(template),
            str(work / "plan.json"),
            *map(str, args),
        ],
        capture_output=True,
        text=True,
    )
    if error:
        assert result.returncode and error in result.stderr, result.stderr
    else:
        assert result.returncode == 0, result.stderr
    return result


def valid_case(template, plan, label):
    target = work / f"{label}.mcfx"
    command(template, plan, "--build", target)
    command(target, plan)
    return target


pano = skill / "assets/Panorama38.mcfx"
spreads = {str(i): [slot([-3, -3, 546, 211], True)] for i in range(2, 38, 2)}
spreads.update(
    {
        "cover": [slot([-10, -10, 580.5, 230], True)],
        "1": [slot([270, -3, 273, 211])],
        "2": [
            slot([-3, -3, 273, 211]),
            slot([270, -3, 273, 105.75]),
            slot([270, 102.75, 273, 105.25]),
        ],
        "38": [slot([-3, -3, 273, 211])],
    }
)
plan = dict(
    proofs=["proofs.json"],
    spreads=spreads,
    picks={
        pid: {
            "eyes": "none",
            "visible_faces": 0,
            "note": "open landscape",
            "subjects": [],
            "developed": True,
        }
    },
    text={
        "cover": [[[310, 130, 215, 15], "Georgia", 24, "000000", "A  &  B"]],
        "1": [[[290, 150, 210, 15], "Arial", 15, "000000", "Černý kůň"]],
    },
    spine=["Arial", 12, "FFFFFF", "EDICE  /  2026"],
)
target = valid_case(pano, plan, "panorama")
with opened(target) as d:
    cover = sheets_for(document(d))["cover"].page
    for kind in ("spinetextarea", "spinelogoarea", "textarea"):
        assert (
            int(cover.find(f"area[@areatype='{kind}']/position").get("zposition")) > 101
        )
    assert cover.find("area/image").get("useABK") == "0"

for name, key, update, error in [
    ("missing across", "cover", lambda s: s[0].pop("across"), "Use across:true"),
    ("gap", "2", lambda s: s[0]["box"].__setitem__(2, 272.99), "Gap or overlap"),
    ("overlap", "2", lambda s: s[1]["box"].__setitem__(3, 106), "Gap or overlap"),
    ("endpaper", "38", lambda s: s[0]["box"].__setitem__(2, 274), "or on endpaper"),
    ("split cover", "cover", lambda s: s.append(s[0]), "one image"),
    ("crop", "4", lambda s: s[0].update(keep=[], focus=[0, 3]), "Chosen crop"),
]:
    bad = copy.deepcopy(plan)
    update(bad["spreads"][key])
    command(pano, bad, error=error)

bad = copy.deepcopy(plan)
bad["text"]["1"][0][0][0] = 270
command(pano, bad, error="binding zone")
bad = copy.deepcopy(plan)
bad["picks"][pid]["abk"] = True
command(pano, bad, error="Double correction")
bad = copy.deepcopy(plan)
bad["picks"][pid]["keep"] = [[0.01, 0.01, 0.98, 0.98]]
command(pano, bad, error="Subject clipped")

for area, reason in [
    ([0.49, 0.43, 0.02, 0.1], "crosses binding"),
    ([0.02, 0.43, 0.05, 0.1], "too close to trim"),
]:
    bad = copy.deepcopy(plan)
    bad["picks"][pid]["subjects"] = [area]
    bad["spreads"]["cover"][0]["pad"] = 0
    command(pano, bad, "--preflight", error=reason)

with sqlite3.connect(target) as db:
    doc = document(db)
    cover = sheets_for(doc)["cover"].page
    cover.find("area[@areatype='textarea']/position").set("zposition", "1")
    db.execute("UPDATE Files SET Data=? WHERE Filename='data.mcf'", (ET.tostring(doc),))
command(target, plan, error="text behind image")

large = copy.deepcopy(plan)
large["spreads"]["cover"][0]["box"][2] = 589.5
large["spreads"]["82"] = large["spreads"].pop("38")
for i in range(38, 82, 2):
    large["spreads"][str(i)] = [slot([-3, -3, 546, 211], True)]
# Two side-by-side scenes per page, plus cover and ends.
for i in range(2, 82, 2):
    large["spreads"][str(i)] = [
        slot([x, -3, 136.5, 211]) for x in (-3, 133.5, 270, 406.5)
    ]
    if i <= 60:
        large["text"][str(i)] = [
            [[x, 22, 104, 12], "Arial", 14, "000000", "Léto"] for x in (15, 290)
        ]
dense = valid_case(skill / "assets/Panorama82.mcfx", large, "large")
command(dense, large, "--saved", error="Inspect resolution")
with sqlite3.connect(dense) as db:
    doc = document(db)
    for img in doc.findall("page/area/image"):
        ET.SubElement(img, "quality", resolution="1")
    db.execute("UPDATE Files SET Data=? WHERE Filename='data.mcf'", (ET.tostring(doc),))
command(dense, large, "--saved")


def proof(boxes, width=4200):
    (work / "proofs.json").write_text(
        json.dumps(
            [dict(file=str(photo), sha256=sha, width=width, height=2800, faces=boxes)]
        )
    )


proof([], 1600)
failure = command(pano, plan, "--build", work / "blocked.mcfx", error="below 150")
assert "Spread 4," in failure.stderr and "Spread 36," in failure.stderr
assert not (work / "blocked.mcfx").exists()
people = copy.deepcopy(plan)
pick = people["picks"][pid]
pick.update(eyes="open", visible_faces=1)
proof([[0.47, 0.4, 0.06, 0.1]])
command(pano, people, "--preflight", error="crosses binding")
proof([[0.36, 0.4, 0.02, 0.06]])
command(pano, people, "--preflight")
proof([[0.36, 0.4, 0.02, 0.06]] * 5)
pick.update(visible_faces=5)
command(pano, people, "--preflight", error="one decision per protected face")
pick.update(face_reviews=["open"] * 4 + ["rejected"])
command(pano, people, "--preflight", error="one decision per protected face")
pick.update(ignore=[5], visible_faces=4, face_reviews=["open"] * 4)
command(pano, people, "--preflight")
pick.update(ignore=[], visible_faces=1, face_reviews=[])
proof([[0.36, 0.22, 0.02, 0.06]])
people["spreads"]["cover"][0].update(pad=0)
command(pano, people, "--preflight", error="too close to trim")
proof([])

legacy = skill / "assets/A4-26.mcfx"
with opened(legacy) as d:
    sheets = sheets_for(document(d))
legacy_plan = dict(proofs=["proofs.json"], picks=plan["picks"], spreads={}, quiet={})
for key, sheet in sheets.items():
    legacy_plan["spreads"][key] = [
        slot([25 if "left" in sheet.sides else 230, 20, 130, 180])
    ]
    if "right" in sheet.sides and "left" in sheet.sides:
        legacy_plan["quiet"][sheet.sides["right"]] = "intentional quiet"
valid_case(legacy, legacy_plan, "legacy")
print(
    "ALB41 and ALB15 CLI round trips, rejection checks, editability and layering passed"
)
