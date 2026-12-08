#!/usr/bin/env python3
"""Makes the catalogue thumbnails of the imported WarLike collections transparent, like the Kit 2 ones.

The Engine renders its previews on a neutral vertical gradient. On a Store card that gradient shows as a grey square
inside the dark card, next to Kit 2 thumbnails that have no background. The gradient is known exactly (it is the same
on every row), so it is removed here: alpha comes from the distance to the gradient, colours are un-mixed from it, and
the soft ground shadow stays as a translucent shadow.

  python3 scripts/matte-previews.py [file.png …]     (default: every imported preview; already transparent files are skipped)
"""
import glob, os, sys
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
LOW, HIGH = 3.0, 26.0  # distance to the background (0..255) where a pixel starts and finishes being opaque

def matte(path):
    im = Image.open(path)
    if im.mode == 'RGBA' and np.array(im)[..., 3].min() < 255: return False
    p = np.array(im.convert('RGB')).astype(np.float64); h, w, _ = p.shape
    # Background of each row: the edge columns where left and right agree, then a straight line through them.
    left, right = p[:, :3].mean(1), p[:, -3:].mean(1); ok = np.abs(left - right).max(1) < 4
    if ok.sum() < h * .3: raise SystemExit(path + ': the background cannot be read from the edges')
    rows = np.arange(h); bg = np.stack([np.polyval(np.polyfit(rows[ok], ((left + right) / 2)[ok, c], 1), rows) for c in range(3)], 1)[:, None, :]
    d = np.abs(p - bg).max(2); a = np.clip((d - LOW) / (HIGH - LOW), 0, 1)
    rgb = np.where(a[..., None] > 0, bg + (p - bg) / np.maximum(a[..., None], 1e-3), 0).clip(0, 255)
    Image.fromarray(np.dstack([rgb, a * 255]).round().astype(np.uint8), 'RGBA').save(path, optimize=True); return True

if __name__ == '__main__':
    files = sys.argv[1:] or sorted(glob.glob(os.path.join(ROOT, 'assets/free/warlike-originals/*/previews/*.png')))
    done = sum(matte(f) for f in files); print(f'{done} vignettes détourées sur {len(files)}')
