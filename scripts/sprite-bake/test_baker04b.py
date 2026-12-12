"""BAKER.04b unit guards; no browser or production asset writes."""
import os
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
import bake_masters as B

class PilotGuards(unittest.TestCase):
    def setUp(self):
        self.pilot = patch.object(B, "HD_PILOT", True)
        self.pilot.start()
        self.addCleanup(self.pilot.stop)

    def test_v1_oversized_cell_rejected_before_render(self):
        with self.assertRaisesRegex(ValueError, "V1 dimensions"):
            B.write_pages([], 4097, 64, (0, 0), "unused", {}, 350*1024)

    def test_v1_clip_too_large_for_page(self):
        # Distinct cells, no allocations of a giant atlas: reject before render.
        units = [("walk", [(Image.new("RGBA", (1, 1), (v, 0, 0, 255)),
                            Image.new("RGBA", (1, 1)), {}) for v in (1, 2)], 1, True)]
        with patch.object(B, "MAX_SIDE", 1):
            with self.assertRaisesRegex(ValueError, "clip exceeds"):
                B.write_pages(units, 1, 1, (0, 0), "unused", {}, 350*1024)

    def test_existing_destination_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            with patch.object(B, "OUT", d), patch.dict(os.environ, {"WARLIKE_OUT": d, "WARLIKE_ENGINE": "/unused"}):
                with self.assertRaises(FileExistsError):
                    B.main(["pilot"])

    def test_no_bulk_default(self):
        with patch.dict(os.environ, {"WARLIKE_OUT": "/unused", "WARLIKE_ENGINE": "/unused"}):
            with self.assertRaisesRegex(ValueError, "explicit unique"):
                B.main([])

if __name__ == "__main__":
    unittest.main()
