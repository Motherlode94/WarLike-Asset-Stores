import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image
from large_atlas import write_master_atlas, reconstruct_frame


class MasterAtlasTests(unittest.TestCase):
    def test_lossless_odd_large_frame_and_mask(self):
        with tempfile.TemporaryDirectory() as tmp:
            size = (4101, 1031)
            im = Image.new("RGBA", size)
            mask = Image.new("RGBA", size)
            im.paste((34, 55, 78, 127), (1019, 1000, 4101, 1031))
            mask.paste((255, 0, 0, 255), (1020, 1001, 4100, 1031))
            # Invisible RGB is still data and must survive the round trip.
            im.putpixel((0, 0), (1, 2, 3, 0))
            units = [("Idle_se", [(im, mask, {"mount": [1, 2]}),
                                  (im, mask, {"mount": [3, 4]})], 12, True)]
            a, b = Path(tmp)/"a", Path(tmp)/"b"
            opts = dict(cell=size, pivot=(2050.5, 800), pixels_per_meter=64,
                        tile_size=1024, page_side=2048)
            m = write_master_atlas(a, units, **opts)
            write_master_atlas(b, units, **opts)
            self.assertEqual(m["clips"][0]["sequence"], [0, 0])
            self.assertEqual(m["clips"][0]["sockets"][1], {"mount": [3, 4]})
            self.assertEqual(m["pivotPx"], [2050.5, 800])
            self.assertTrue(all(max(p["size"]) <= 2048 for p in m["pages"]))
            self.assertGreater(len(m["pages"]), 1)
            got, weights = reconstruct_frame(a, 0)
            self.assertEqual(got.tobytes(), im.tobytes())
            self.assertEqual(weights.tobytes(), mask.tobytes())
            self.assertEqual({p.name: p.read_bytes() for p in a.iterdir()},
                             {p.name: p.read_bytes() for p in b.iterdir()})
            with self.assertRaises(FileExistsError):
                write_master_atlas(a, units, **opts)

    def test_budget_and_invalid_inputs_are_atomic(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"output"
            im = Image.new("RGBA", (17, 15), (10, 20, 30, 255))
            units = [("idle", [(im, im, {})], 1, True)]
            with self.assertRaises(ValueError):
                write_master_atlas(out, units, cell=im.size, pivot=(1, 2),
                                   pixels_per_meter=64, byte_limit=1)
            self.assertFalse(out.exists())
            with self.assertRaises(ValueError):
                write_master_atlas(out, units, cell=(18, 15), pivot=(1, 2),
                                   pixels_per_meter=64)
            self.assertFalse(out.exists())

    def test_blank_frame_and_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            im = Image.new("RGBA", (17, 15))
            visible = im.copy()
            visible.putpixel((16, 14), (3, 4, 5, 255))
            out = Path(tmp)/"out"
            m = write_master_atlas(out, [("idle", [(im, im, {}), (visible, im, {})], 1, True)],
                                   cell=im.size, pivot=(1, 2), pixels_per_meter=64, tile_size=8)
            self.assertEqual(reconstruct_frame(out, 0)[0].tobytes(), im.tobytes())
            self.assertEqual(reconstruct_frame(out, 1)[0].tobytes(), visible.tobytes())
            (out/m["pages"][0]["image"]).write_bytes(b"bad")
            with self.assertRaises(ValueError):
                reconstruct_frame(out, 1)


if __name__ == "__main__":
    unittest.main()
