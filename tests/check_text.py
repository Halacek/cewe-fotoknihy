"""Synthetic, independent boundaries for the advisory typography audit."""

import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cewe-fotoknihy/scripts"))
from PIL import Image, ImageFont
from text_audit import text_findings
from lettering import check_text, typeset
from xml.etree import ElementTree as ET


class TextAudit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "sky.jpg"
        Image.new("RGB", (100, 100), "white").save(self.path)
        self.sheet = SimpleNamespace(size=(2000, 1000))
        self.frame = SimpleNamespace(
            photo={"file": str(self.path), "width": 100, "height": 100},
            box=(0, 0, 1000, 1000),
            crop=(0, 0, 10),
            protected=(),
        )
        # Deterministic shipped Pillow font; no dependency on host font selection.
        font = ImageFont.load_default(size=16)
        self.patch = patch(
            "text_audit.font_catalog", return_value={"test": ("test-font", 0)}
        )
        self.patch.start()
        raster_font = patch("text_audit.ImageFont.truetype", return_value=font)
        raster_font.start()
        self.addCleanup(raster_font.stop)
        self.addCleanup(self.patch.stop)

    def findings(
        self, color="000000", words="Pobřeží", box=(100, 100, 700, 200), family="Test"
    ):
        return "\n".join(
            text_findings(
                "2", self.sheet, [self.frame], [(box, (family, 20, color, words))]
            )
        )

    def test_actual_glyph_contrast(self):
        self.assertTrue(self.findings("FFFFFF").startswith("ERROR "))
        self.assertNotIn("low contrast", self.findings())

    def test_missing_font_and_overflow(self):
        self.assertIn("font unavailable", self.findings(family="Missing"))
        self.assertNotIn("ERROR ", self.findings(family="Missing"))
        self.assertIn(
            "metrics exceed",
            self.findings(words="Long inscription", box=(100, 100, 30, 20)),
        )

    def test_subject_and_binding(self):
        self.frame.protected = ((0.2, 0.15, 0.1, 0.1),)
        self.assertTrue(self.findings().startswith("ERROR "))
        self.assertIn("binding/spine", self.findings(box=(900, 100, 200, 200)))
        self.frame.protected = ((0.2, 0.7, 0.1, 0.1),)
        self.assertNotIn("protected face", self.findings())

    def test_czech_nonbreaking_spaces(self):
        self.assertIn("Czech typography", self.findings(words="V poušti"))
        self.assertNotIn("Czech typography", self.findings(words="V\u00a0poušti"))

    def test_tracking_and_exact_nbsp_roundtrip(self):
        self.assertNotIn("Czech typography", self.findings(words="N A M I B I E"))
        area = ET.Element("area")
        typeset(area, ("Test", 20, "000000", "V\u00a0poušti"), "content")
        check_text(area, "content", "V\u00a0poušti")
        with self.assertRaises(ValueError):
            check_text(area, "content", "V poušti")


if __name__ == "__main__":
    unittest.main()
