import unittest
from regenerate_hd import choose

class FrozenBatchTests(unittest.TestCase):
    def row(self, key, ppm=32, ok=True):
        return {"id": key, "masterPpm": ppm, "ok": ok, "collection": "pilot"}

    def test_selects_only_low_resolution_in_stable_order(self):
        rows = [self.row("z"), self.row("a",16), self.row("keep",64)]
        self.assertEqual([x["id"] for x in choose(rows,2)], ["a","z"])

    def test_rejects_wrong_count_duplicate_failed_and_unsafe(self):
        for rows, expected in [
            ([self.row("a")], 2),
            ([self.row("a"),self.row("a")], 2),
            ([self.row("a"),self.row("b",ok=False)], 1),
            ([self.row("../x")], 1),
        ]:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                choose(rows, expected)

if __name__ == "__main__":
    unittest.main()
