"""Offline route decisions and independent travel outputs with synthetic data."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cewe-fotoknihy/scripts"))
from roads import Roads
from travel import resolve
from travel_print import projection, route_samples, text_box, fonts


class Travel(unittest.TestCase):
    def test_one_way_detour_and_gaps(self):
        a, b, c, d = (0, 0), (0.1, 0), (0.1, 0.1), (0.2, 0.2)
        graph = Roads([([a, b, c], 1, "F"), ([d, (0.2, 0.3)], 2, "B")])
        self.assertEqual(graph.route([a, c], 1), [a, b, c])
        for end in (a, d):
            with self.assertRaisesRegex(ValueError, "Disconnected"):
                graph.route([c, end], 1)
        with self.assertRaisesRegex(ValueError, "Closest road"):
            graph.route([a, (0.6, 0.3)], 1)

    def test_explicit_modes(self):
        spec = dict(stops={"a": {"xy": [0, 0]}, "b": {"xy": [1, 1]}})
        self.assertEqual(resolve(spec)[1], [])
        spec["legs"] = [
            dict(via=["a", "b"], mode=m) for m in ("walk", "boat", "flight", "approx")
        ]
        self.assertEqual(
            [m for m, _ in resolve(spec)[1]], ["walk", "boat", "flight", "approx"]
        )
        spec["legs"][0]["mode"] = "road"
        with self.assertRaisesRegex(ValueError, "require --roads"):
            resolve(spec)
        with self.assertRaisesRegex(ValueError, "date line"):
            projection([(179, 0), (-179, 0)], 120, 180, 30)

    def test_labels_respect_line_between_vertices(self):
        fonts(None)
        reserved = list(route_samples([[(10, 60), (100, 60)]]))
        box = text_box(15, 60, dict(name="Port"), reserved, (120, 150, 20))
        self.assertTrue(box[1] > 60 or box[1] + box[3] < 60)

    def test_separate_deliverables(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            doc = root / "trip.json"
            dest = root / "output.pdf"
            for option, content in [
                ("--diary", dict(diary=[dict(date="1. 5.", title="Den na vodě")])),
                ("--map", dict(stops={"a": {"xy": [0, 0], "name": "Park"}})),
            ]:
                doc.write_text(json.dumps(dict(title="Výlet", **content)))
                cmd = [
                    sys.executable,
                    "-B",
                    str(Path(sys.path[0]) / "travel.py"),
                    str(doc),
                    option,
                    str(dest),
                ]
                subprocess.run(cmd, check=True)
                first = dest.read_bytes()
                self.assertTrue(first.startswith(b"%PDF-"))
                self.assertNotEqual(
                    subprocess.run(cmd, capture_output=True).returncode, 0
                )
                self.assertEqual(dest.read_bytes(), first)
                dest.unlink()


if __name__ == "__main__":
    unittest.main()
