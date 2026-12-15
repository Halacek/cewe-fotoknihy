"""End-page and cover geometry boundaries for the PDF proof."""

import sys
from types import SimpleNamespace
from io import BytesIO
from PIL import Image, ImageDraw
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cewe-fotoknihy/scripts"))
from album import Sheet
from render import viewport, picture, PT


def sheet(sides, width=5400, height=2050):
    page = Element("page")
    SubElement(page, "bundlesize", width=str(width), height=str(height))
    return Sheet(page, sides, True)


def check_print_crop():
    original = Image.new("RGB", (600, 600), "black")
    draw = ImageDraw.Draw(original)
    for i, color in enumerate(["red", "green", "blue", "white"]):
        x, y = 200 + 200 * (i % 2), 150 + 200 * (i // 2)
        draw.rectangle((x - 38, y - 38, x + 38, y + 38), fill=color)
    data = BytesIO()
    original.save(data, "JPEG", quality=95)
    frame = SimpleNamespace(
        box=(-30, -30, 460, 460), crop=(-70, -20, 1), read=data.getvalue
    )

    def capture(image, x, y, w, h):
        assert (x, y, w, h) == (0, 0, 400 * PT, 400 * PT)
        proof = Image.frombytes("RGB", image.getSize(), image.getRGBData())
        for i, expected in enumerate(
            [(255, 0, 0), (0, 128, 0), (0, 0, 255), (255, 255, 255)]
        ):
            pixel = proof.getpixel(
                (
                    int(proof.width * (0.25 + 0.5 * (i % 2))),
                    int(proof.height * (0.25 + 0.5 * (i // 2))),
                )
            )
            assert max(abs(a - b) for a, b in zip(pixel, expected)) <= 5
        calls.append(True)

    calls = []
    picture(SimpleNamespace(drawImage=capture), frame, (0, 0, 400, 400))
    assert calls == [True]


def main():
    check_print_crop()
    assert viewport("1", sheet({"right": "1"})) == (2700, 0, 5400, 2050)
    assert viewport("82", sheet({"left": "82"}), True) == (-30, -30, 2700, 2080)
    cover = sheet({"left": "back", "right": "front"}, 5695, 2100)
    assert viewport("cover", cover, True) == (-100, -100, 5795, 2200)
    assert viewport("cover", cover) == (0, 0, 5695, 2100)
    print("PASS: single ends, cover and bleed viewports")


if __name__ == "__main__":
    main()
