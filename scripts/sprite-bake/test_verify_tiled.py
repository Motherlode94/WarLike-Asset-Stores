"""Synthetic guards for the tiled verifier; no GLB or Chromium required."""
import unittest
from PIL import Image
from verify_tiled import check_frame, compare_pixels, compare_sockets, diagnostic_context, verify_tiled

class TiledChecks(unittest.TestCase):
    def setUp(self):
        self.image = Image.new("RGBA", (16,16))
        self.image.paste((50,80,100,255), (4,4,12,12))
        self.mask = Image.new("RGBA", self.image.size)

    def test_valid_frame(self):
        check_frame(self.image,self.mask)

    def test_rejects_empty_clipped_or_mask_outside_coverage(self):
        with self.assertRaisesRegex(ValueError,"Empty"):
            check_frame(Image.new("RGBA",(16,16)),self.mask)
        self.image.putpixel((0,5),(100,100,100,255))
        with self.assertRaisesRegex(ValueError,"border"):
            check_frame(self.image,self.mask)
        self.image.putpixel((0,5),(0,0,0,0))
        self.mask.putpixel((0,0),(255,0,0,255))
        with self.assertRaisesRegex(ValueError,"coverage"):
            check_frame(self.image,self.mask)

    def test_same_scale_identity(self):
        compare_pixels(self.image,self.image.copy(),1)
        changed = self.image.copy()
        changed.putpixel((8,8),(100,80,100,255))
        with self.assertRaisesRegex(ValueError,"RGBA differs"):
            compare_pixels(self.image,changed,1)

    def test_socket_scale_and_angle(self):
        a = {"mount":{"x":8,"y":12,"angle":179.99}}
        b = {"mount":{"x":4,"y":6,"angle":-180.01}}
        compare_sockets(a,b,.5)
        b["mount"]["x"] = 5
        with self.assertRaisesRegex(ValueError,"differs"):
            compare_sockets(a,b,.5)
        with self.assertRaisesRegex(ValueError,"names"):
            compare_sockets(a,{},.5)

    def test_pixel_error_reports_coordinates_and_count(self):
        self.mask.putpixel((3,2),(255,0,0,0))
        with self.assertRaisesRegex(ValueError, "x=3, y=2; count=1"):
            check_frame(self.image,self.mask)

    def test_nested_context_preserves_original_cause(self):
        with self.assertRaisesRegex(ValueError, "package=pilot: clip=Idle: frame=2: Empty frame") as error:
            with diagnostic_context("package=pilot"):
                with diagnostic_context("clip=Idle"):
                    with diagnostic_context("frame=2"):
                        check_frame(Image.new("RGBA",(16,16)),self.mask)
        self.assertIsInstance(error.exception.__cause__.__cause__.__cause__, ValueError)

    def test_missing_runtime_page_identifies_model_and_entry(self):
        import tempfile
        rec = {"id":"pilot","pixelsPerMeter":{"master":64,"rts":32},
               "masterAtlases":[{}],
               "static":[{"pixelsPerMeter":32,"layer":"static","view":"iso","json":"missing.json"}]}
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaisesRegex(ValueError, "model=pilot group=static layer=static view=iso json=missing.json"):
                verify_tiled(root,rec)

if __name__ == "__main__":
    unittest.main()
