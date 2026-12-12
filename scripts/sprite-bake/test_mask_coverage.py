"""Regression for independent base/key resampling leaving RGB outside alpha."""
import unittest
import numpy as np
from PIL import Image
from bake_masters import mask_of

class MaskCoverageTests(unittest.TestCase):
    def test_transparent_base_clears_all_channels(self):
        base = Image.fromarray(np.array([[[0,0,0,0],[64,64,64,128],[80,80,80,255]]],dtype=np.uint8))
        keyed = Image.fromarray(np.array([[[255,0,0,10],[255,0,0,128],[255,255,255,255]]],dtype=np.uint8))
        out = np.asarray(mask_of(base,keyed))
        self.assertEqual(out[0,0].tolist(),[0,0,0,0])
        self.assertEqual(out[0,1].tolist(),[255,0,0,128])
        self.assertEqual(out[0,2].tolist(),[255,255,255,255])

    def test_no_key_difference_stays_empty(self):
        base = Image.new("RGBA",(4,4),(60,60,60,255))
        self.assertFalse(np.asarray(mask_of(base,base)).any())

if __name__ == "__main__":
    unittest.main()
