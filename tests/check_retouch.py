"""Synthetic checks; no private photographs or CEWE installation required."""

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cewe-fotoknihy/scripts"))
from PIL import Image, ImageDraw
from retouch import Candidate, Placement, detect, placement_for, prioritize

frame = SimpleNamespace(box=(-30, 0, 1030, 1000), crop=(-100, 0, 2))
p = placement_for("test", frame, SimpleNamespace(size=(1000, 1000)))
assert p.bounds == (65, 0, 565, 500)
assert p.mm_per_pixel == 0.2
assert not p.visible(Candidate(40, 100, 30, 17))
assert p.visible(Candidate(66, 100, 30, 17))
small = Candidate(100, 100, 30, 2)
large = Candidate(200, 100, 30, 17)
assert (
    prioritize([small, large], Placement("test", (0, 0, 500, 500), 0.01))[0].score
    < prioritize([small, large], Placement("test", (0, 0, 500, 500), 0.01))[1].score
)
im = Image.new("RGB", (400, 300), (180, 180, 180))
draw = ImageDraw.Draw(im)
draw.ellipse((3, 140, 11, 148), fill=(255, 255, 255))
draw.ellipse((190, 140, 198, 148), fill=(255, 255, 255))
groups = detect(im, 12)
assert any(c.x < 20 for c in groups[-1][1]), groups
cropped = detect(im, 12, Placement("test", (100, 0, 400, 300), 0.1))
assert not any(c.x < 20 for _, group in cropped for c in group)
assert any(abs(c.x - 194) < 10 for _, group in cropped for c in group)
print("PASS: trim geometry, excluded crop, print priority, source edge detection")
