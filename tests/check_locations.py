"""Synthetic boundaries for location matching and printable caption groups."""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cewe-fotoknihy/scripts"))
from locations import book_report, location_index, reviewed_places


def slot(pid, box, role=None):
    return {"id": pid, "box": box, "role": role}


def sheet(**sides):
    return SimpleNamespace(size=(4000, 1000), sides=sides)


def caption(x):
    return [[x, 15, 70, 10], "Arial", 12, "FFFFFF", "Test"]


class Locations(unittest.TestCase):
    def setUp(self):
        self.sheets = {
            "cover": sheet(left="back", right="front"),
            "1": sheet(right="1"),
            "2": sheet(left="2", right="3"),
            "4": sheet(left="4", right="5"),
            "6": sheet(left="6"),
        }
        self.plan = {
            "spreads": {
                "cover": [slot("cover", [0, 0, 400, 100])],
                "1": [
                    slot("open", [200, 0, 100, 100], "opening"),
                    slot("map", [300, 0, 100, 100], "map"),
                ],
                "2": [slot("wide", [0, 0, 400, 100], "panorama")],
                "4": [slot("a", [0, 0, 200, 100]), slot("b", [200, 0, 200, 100])],
                "6": [slot("close", [0, 0, 200, 100], "closing")],
            },
            "picks": {"a": {"uuid": "KEY-A"}, "b": {"date": "2000-01-03"}},
        }

    def test_selected_photos_uuid_id_and_places(self):
        index = location_index(
            {
                "key-a": ["2000-01-01", 0, 0, None],
                "A": ["2000-01-02", 1, 1],
                "b": [None, None, -180],
                "close": [None, 2, 2],
            }
        )
        places = reviewed_places(
            [
                {"name": "Second", "lat": 0.02, "lon": 0, "radius_km": 10},
                {"name": "First", "lat": 0, "lon": 0, "radius_km": 1},
                {"name": "Outside radius", "lat": 0.03, "lon": 0, "radius_km": 1},
            ]
        )
        result = book_report(self.plan, self.sheets, index, places, False)
        self.assertEqual(result["photo_count"], 5)
        self.assertNotIn("caption_issues", result)
        self.assertEqual(
            [x["id"] for x in result["missing_gps"]], ["open", "wide", "b"]
        )
        self.assertEqual(result["pages"][1]["pages"], (2, 3))
        self.assertTrue(result["pages"][1]["panorama"])
        photo = result["pages"][2]["photos"][0]
        self.assertEqual(photo["time"], "2000-01-01")
        self.assertEqual(photo["gps"], [0, 0])
        self.assertEqual(
            [item["name"] for item in photo["place_candidates"]], ["First", "Second"]
        )
        self.assertEqual(result["pages"][3]["photos"][0]["time"], "2000-01-03")
        self.assertEqual(result["pages"][4]["photos"][0]["gps"], [2, 2])
        self.assertEqual(
            location_index(
                [{"uuid": "KEY-A", "date": "2000-01-01", "latitude": 0, "longitude": 0}]
            )["key-a"],
            index["key-a"],
        )

    def test_caption_groups_cover_and_endpaper(self):
        self.plan["text"] = {
            "1": [caption(220)],
            "2": [caption(20), caption(220)],
            "4": [caption(20)],
            "6": [caption(20)],
        }
        result = book_report(self.plan, self.sheets, {}, [], True)
        self.assertEqual(
            result["caption_issues"],
            [
                {"pages": (2, 3), "caption_count": 2},
                {"pages": (5,), "caption_count": 0},
            ],
        )
        self.plan["text"]["2"].pop()
        self.plan["text"]["4"].append(caption(220))
        result = book_report(self.plan, self.sheets, {}, [], True)
        self.assertEqual(result["caption_issues"], [])


if __name__ == "__main__":
    unittest.main()
