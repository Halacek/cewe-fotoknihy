"""Narrow, local bridge to a supported CEWE 8.1.3 book project on macOS."""

import sqlite3
import time
import uuid
from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET

from geometry import require
from lettering import add_lettering, blank_lettering


@contextmanager
def opened(path):
    with closing(
        sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
    ) as db:
        require(
            db.execute("PRAGMA integrity_check").fetchall() == [("ok",)],
            "Damaged SQLite file",
        )
        yield db


def blob(db, name):
    row = db.execute("SELECT Data FROM Files WHERE Filename=?", (name,)).fetchone()
    require(row is not None, f"Missing embedded file: {name}")
    return row[0]


def document(db):
    return ET.fromstring(blob(db, "data.mcf").split(b"\0", 1)[0])


def describe(root):
    info = root.find("articleConfig")
    print(
        "CEWE",
        root.find("savingVersion").get("programversion"),
        root.get("productname"),
        "pages",
        info.get("normalpages"),
        "article",
        root.get("art_id"),
    )
    for i, page in enumerate(root.findall("page")):
        size = page.find("bundlesize")
        print(
            i,
            page.get("type"),
            page.get("pagenr"),
            size.get("width"),
            size.get("height"),
            "photos",
            len(page.findall("area/image")),
        )


@dataclass(frozen=True)
class Sheet:
    page: ET.Element
    sides: dict
    full_bleed: bool = False

    @property
    def size(self):
        size = self.page.find("bundlesize")
        return tuple(float(size.get(k)) for k in ("width", "height"))


def sheets_for(root):
    product = root.get("productname")
    require(
        product in {"ALB15", "ALB41"}
        and (product != "ALB41" or root.get("art_id") == "9733")
        and root.find("savingVersion").get("programversion") == "8.1.3",
        "Use CEWE editor for this product/version",
    )
    full_bleed = product == "ALB41"
    count = int(root.find("articleConfig").get("normalpages"))
    if full_bleed:
        cover_widths = {38: 5605, 82: 5695}
        require(count in cover_widths, "Use CEWE editor for this page count")
        cover, inside = (cover_widths[count], 2100), (5400, 2050)
    else:
        require(count == 26, "Use CEWE editor for this page count")
        cover, inside = (4275, 2750), (4100, 2700)
    pages = root.findall("page")
    expected = [("fullcover", 0), ("spine", 0), ("fullcover", 0), ("emptypage", 0)]
    expected.extend(("normalpage", i) for i in range(1, count + 1))
    expected.append(("emptypage", 0))
    require(
        [(p.get("type"), int(p.get("pagenr"))) for p in pages] == expected,
        "Unsupported book structure",
    )
    for i, page in enumerate(pages):
        require(
            Sheet(page, {}).size == (cover if i < 3 else inside)
            and float(page.get("rotation", 0)) == 0,
            "Unexpected size or page rotation",
        )
    # Only the first XML page of each spread owns the visible frames.
    sheets = {
        "cover": Sheet(pages[0], {"left": "back", "right": "front"}, full_bleed),
        "1": Sheet(pages[3], {"right": "1"}, full_bleed),
    }
    for i in range(2, count + 1, 2):
        sides = {"left": str(i)}
        if i < count:
            sides["right"] = str(i + 1)
        sheets[str(i)] = Sheet(pages[3 + i], sides, full_bleed)
    return sheets


def prepare(db, root, cover):
    require(
        {row[0] for row in db.execute("SELECT Filename FROM Files")}
        == {"data.mcf", "data.mcf~", "folderid.xml"},
        "Use a new blank project",
    )
    for page in root.findall("page"):
        for area in page.findall("area"):
            panorama_cover = page is cover.page and cover.full_bleed
            if blank_lettering(area, panorama_cover):
                continue
            if panorama_cover and area.get("areatype") == "textarea":
                page.remove(area)
                continue
            require(
                area.get("areatype") in {"imagearea", "smartlayoutarea"}
                and area.find(".//image[@filename]") is None
                and area.find(".//text") is None,
                "Remove custom content in a fresh blank copy first",
            )
            page.remove(area)
    new_id = str(uuid.uuid4())
    root.set("folderID", new_id)
    root.find("project").set("projectID", str(uuid.uuid4()))
    record = blob(db, "folderid.xml")
    old = ET.fromstring(record).get("folderID")
    require(old and record.count(old.encode()) == 1, "Unexpected folder ID")
    db.execute(
        "UPDATE Files SET Data=? WHERE Filename='folderid.xml'",
        (record.replace(old.encode(), new_id.encode()),),
    )


def photo_name(frame):
    pid = frame.photo["sha256"][:12]
    return f"book-{pid}.jpg"


def embed(db, frame):
    name = photo_name(frame)
    if not db.execute("SELECT 1 FROM Files WHERE Filename=?", (name,)).fetchone():
        db.execute(
            "INSERT INTO Files(Filename,Data,LastModified) VALUES(?,?,?)",
            (name, frame.read(), int(time.time() * 1000)),
        )


def add_photo(page, frame, index):
    name = photo_name(frame)
    area = ET.SubElement(page, "area", areatype="imagearea")
    x, y, w, h = frame.box
    ET.SubElement(
        area,
        "position",
        left=str(x),
        top=str(y),
        width=str(w),
        height=str(h),
        rotation="0",
        zposition=str(101 + index),
    )
    ET.SubElement(area, "decoration")
    image = ET.SubElement(
        area,
        "image",
        filename="safecontainer:/" + name,
        useABK=str(int(frame.correction)),
    )
    left, top, scale = frame.crop
    ET.SubElement(image, "cutout", left=str(left), top=str(top), scale=str(scale))


def write_book(db, root, sheets, plan):
    prepare(db, root, sheets["cover"])
    for key, frames in plan.items():
        for i, frame in enumerate(frames):
            add_photo(sheets[key].page, frame, i)
    if sheets["cover"].full_bleed:
        add_lettering(sheets, plan)
    xml = ET.tostring(root, encoding="UTF-8", xml_declaration=True) + b"\n\0"
    capacity = len(blob(db, "data.mcf"))
    require(len(xml) <= capacity, "Project exceeds template capacity")
    print(f"XML {len(xml)} / {capacity} bytes")
    for frames in plan.values():
        for frame in frames:
            embed(db, frame)
    db.execute(
        "UPDATE Files SET Data=? WHERE Filename IN ('data.mcf','data.mcf~')",
        (xml.ljust(capacity, b"\xfb"),),
    )
