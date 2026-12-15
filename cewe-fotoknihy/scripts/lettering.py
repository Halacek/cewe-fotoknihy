"""Write and verify editable CEWE text objects on the full-bleed book."""

import re
from html import escape
from html.parser import HTMLParser
from xml.etree import ElementTree as ET

from geometry import box_for, intersects, numbers, rect, require, side_of


def text_style(values):
    require(
        isinstance(values, list) and len(values) == 4,
        "Expected font, pt, color and text",
    )
    font, pt, color, words = values
    require(
        isinstance(font, str) and re.fullmatch(r"[\w -]+", font) and font.strip(),
        "Invalid font family",
    )
    require(numbers([pt], 1)[0] > 0, "Font size must be positive")
    require(
        isinstance(color, str) and re.fullmatch(r"[0-9a-fA-F]{6}", color),
        "Expected RRGGBB",
    )
    require(
        isinstance(words, str) and words.strip() and len(words.splitlines()) == 1,
        "Expected a single nonempty text line",
    )
    return font, pt, color, words


def letter_plan(data, sheets):
    text = data.get("text", {})
    require(
        isinstance(text, dict) and text.keys() <= sheets.keys(), "Unknown text spread"
    )
    result = {}
    for key, lines in text.items():
        sheet = sheets[key]
        placed = result[key] = []
        for coords, *style in lines:
            box = box_for(coords)
            require(
                side_of(key, sheet.size, box, full_bleed=True) in sheet.sides,
                f"Spread {key}: text on endpaper",
            )
            require(
                not any(intersects(box, other) for other, _ in placed),
                f"Spread {key}: overlapping text frames",
            )
            placed.append((box, text_style(style)))
    spine = text_style(data["spine"]) if "spine" in data else None
    return result, spine


def blank_lettering(area, panorama_cover):
    kind = area.get("areatype")
    if kind == "spinetextarea" or (panorama_cover and kind == "textarea"):
        rich_text = area.findtext("text", "")
        require(
            "-qt-paragraph-type:empty" in rich_text and not visible_words(rich_text),
            "Use a blank project without custom lettering",
        )
        return kind == "spinetextarea"
    if panorama_cover and kind == "spinelogoarea":
        clipart = area.find("clipart")
        require(
            clipart is not None
            and clipart.get("designElementId") == "0"
            and "filename" not in clipart.attrib,
            "Use the built-in CEWE spine logo",
        )
        return True
    return False


def typeset(area, line, text_type):
    font, pt, color, words = line
    text = ET.SubElement(area, "text", applySpotColor="0", areaTextType=text_type)
    text.text = (
        '<html><head><meta name="qrichtext" content="1" /></head>'
        f"<body style=\"font-family:'{font}';font-size:{pt}pt;\">"
        '<p align="center" style="margin:0px;white-space:pre-wrap;">'
        f"<span style=\"font-family:'{font}';font-size:{pt}pt;color:#{color};\">"
        f"{escape(words)}</span></p></body></html>"
    )
    ET.SubElement(text, "outline", width="0")
    ET.SubElement(
        text,
        "textFormat",
        Alignment="ALIGNVCENTER,ALIGNHCENTER",
        IndentMargin="0",
        VerticalIndentMargin="0",
        backgroundColor="#00000000",
        font=f"{font},{pt},-1,5,400,0,0,0,0,0,0,0,0,0,0,1",
        foregroundColor="#ff" + color,
        hasOutline="0",
        lineHeight="100",
    )


def z_position(area):
    return int(area.find("position").get("zposition"))


def image_z(page):
    return max(
        (z_position(a) for a in page.findall("area[@areatype='imagearea']")), default=0
    )


def cover_areas(cover):
    spines = cover.findall("area[@areatype='spinetextarea']")
    logos = cover.findall("area[@areatype='spinelogoarea']")
    require(len(spines) == 1 and len(logos) <= 1, "Unexpected spine objects")
    return spines[0], logos[0] if logos else None


def add_lettering(sheets, plan):
    for key, lines in plan.text.items():
        page = sheets[key].page
        for z, (box, style) in enumerate(lines, start=max(400, image_z(page) + 1)):
            area = ET.SubElement(page, "area", areatype="textarea")
            x, y, w, h = map(str, box)
            ET.SubElement(
                area,
                "position",
                left=x,
                top=y,
                width=w,
                height=h,
                rotation="0",
                zposition=str(z),
            )
            ET.SubElement(area, "decoration")
            typeset(area, style, "content")
    cover = sheets["cover"].page
    spine, logo = cover_areas(cover)
    over = max(
        z_position(area) for area in cover.findall("area") if area not in (spine, logo)
    )
    if logo is not None and z_position(logo) <= over:
        logo.find("position").set("zposition", str(over + 1))
    over = max(over, z_position(logo)) if logo is not None else over
    if z_position(spine) <= over:
        spine.find("position").set("zposition", str(over + 1))
    if plan.spine is not None:
        spine.remove(spine.find("text"))
        typeset(spine, plan.spine, "spine")


class BodyWords(HTMLParser):
    def __init__(self):
        super().__init__()
        self.body = False
        self.words = []

    def handle_starttag(self, tag, attrs):
        if tag == "body":
            self.body = True

    def handle_endtag(self, tag):
        if tag == "body":
            self.body = False

    def handle_data(self, data):
        if self.body:
            self.words.append(data)


def visible_words(markup):
    parser = BodyWords()
    parser.feed(markup)
    return re.sub(r"[ \t\r\n\f\v]+", " ", "".join(parser.words)).strip(" ")


def check_text(area, text_type, words):
    text = area.find("text")
    require(
        text is not None
        and text.get("areaTextType") == text_type
        and text.find("textFormat") is not None
        and visible_words(text.text or "")
        == re.sub(r"[ \t\r\n\f\v]+", " ", words).strip(" "),
        "Editable text content changed",
    )


def verify_lettering(root, sheets, plan):
    owners = {sheet.page for sheet in sheets.values()}
    for page in root.findall("page"):
        if page not in owners:
            require(
                not page.findall("area/text"), "Invisible text on secondary XML page"
            )
    for key, sheet in sheets.items():
        lines = plan.text.get(key, [])
        actual = sheet.page.findall("area[@areatype='textarea']")
        require(len(actual) == len(lines), f"Spread {key}: text count changed")
        for area, (box, style) in zip(sorted(actual, key=rect), sorted(lines)):
            require(
                all(abs(a - b) < 0.1 for a, b in zip(rect(area), box)),
                f"Spread {key}: text frame moved",
            )
            require(
                z_position(area) > image_z(sheet.page),
                f"Spread {key}: text behind image",
            )
            check_text(area, "content", style[-1])
    cover = sheets["cover"].page
    spine, logo = cover_areas(cover)
    require(z_position(spine) > image_z(cover), "Spine text behind cover image")
    if root.get("useSpineLogo") == "1":
        require(
            logo is not None and z_position(logo) > image_z(cover),
            "Missing spine logo or spine logo behind cover image",
        )
    check_text(spine, "spine", plan.spine[-1] if plan.spine else "")
