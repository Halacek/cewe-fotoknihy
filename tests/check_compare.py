"""Exercise the comparison CLI with generated photos, plans and optional PDFs."""

import copy
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

COMPARE = Path(__file__).resolve().parents[1] / "cewe-fotoknihy/scripts/compare.py"


def write_json(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def synthetic_photo(folder, color):
    path = folder / (color + ".jpg")
    Image.new("RGB", (240, 120), color).save(path)
    return {
        "file": str(path),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "width": 240,
        "height": 120,
        "faces": [],
    }


def plan_for(photo):
    key = photo["sha256"][:12]
    return {
        "proofs": ["proof.json"],
        "picks": {key: {"eyes": "none"}},
        "spreads": {
            spread: [{"id": key, "box": [0, 0, 10, 10]}]
            for spread in ("cover", "1", "2", "4", "6")
        },
        "text": {"4": [[[0, 0, 10, 10], "Helvetica", 9, "000000", "Before"]]},
        "spine": ["Helvetica", 10, "000000", "Before"],
    }


def run(old, new, *args, status):
    result = subprocess.run(
        [sys.executable, "-B", str(COMPARE), old, new, *args],
        capture_output=True,
        text=True,
    )
    assert result.returncode == status, (result.args, result.stdout, result.stderr)
    return result.stdout + result.stderr


def plan_checks(folder):
    red, blue = (synthetic_photo(folder, color) for color in ("red", "blue"))
    write_json(folder / "proof.json", [red, blue])
    source = plan_for(red)
    baseline = write_json(folder / "old.json", source)
    modified = copy.deepcopy(source)
    blue_id = blue["sha256"][:12]
    modified["picks"][blue_id] = {"eyes": "none", "abk": True}
    modified["spreads"]["1"][0]["id"] = blue_id
    modified["spreads"]["2"][0]["focus"] = [0, 0]
    modified["text"]["4"][0][-1] = "After"
    modified["spine"][-1] = "After"
    changed = write_json(folder / "new.json", modified)

    output = run(baseline, changed, "--expect", "cover", "1", "2", "4", status=0)
    for reason in ("cover: spine", "1: photos, ABK", "2: crop", "4: text"):
        assert reason in output, output
    output = run(baseline, changed, "--expect", "cover", "1", "2", "6", status=1)
    assert "Unexpected changes: ['4']; missing changes: ['6']" in output, output
    assert "No changes" in run(baseline, baseline, "--expect", status=0)

    modified["spreads"]["8"] = modified["spreads"].pop("6")
    changed = write_json(changed, modified)
    assert "Spread sets differ" in run(baseline, changed, status=2)
    return baseline, red


def make_pdf(path, colors):
    from reportlab.pdfgen.canvas import Canvas

    canvas = Canvas(str(path), pagesize=(72, 72))
    for color in colors:
        canvas.setFillColor(color)
        canvas.rect(2, 2, 20, 20, fill=1)
        canvas.showPage()
    canvas.save()
    return path


def pdf_checks(folder, plan):
    old = make_pdf(folder / "old.pdf", ["black"] * 5)
    new = make_pdf(folder / "new.pdf", ["red", "black", "black", "black", "blue"])
    output = run(plan, plan, "--pdf", old, new, "--expect", "cover", "6", status=0)
    assert "cover: PDF" in output and "6: PDF" in output, output
    extra = make_pdf(folder / "extra.pdf", ["black"] * 6)
    assert "PDF page counts 5 and 6" in run(plan, plan, "--pdf", old, extra, status=2)
    assert "PDF page counts 6 and 6" in run(plan, plan, "--pdf", extra, extra, status=2)


def main():
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        baseline, first_photo = plan_checks(folder)
        if all(importlib.util.find_spec(name) for name in ("pypdfium2", "reportlab")):
            pdf_checks(folder, baseline)
        else:
            print("SKIP: optional PDF comparison checks")
        Path(first_photo["file"]).write_bytes(b"changed")
        assert "Source changed since review" in run(baseline, baseline, status=2)
    print("PASS: plan comparison and failure boundaries")


if __name__ == "__main__":
    main()
