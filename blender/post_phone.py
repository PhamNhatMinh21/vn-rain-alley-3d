#!/usr/bin/env python3
"""
Smartphone computational-photography post-processing pass (inspired by gary-hometown-3d/post/phone.py).
Takes denoised Cycles renders and applies authentic late-afternoon rainy handheld-phone optical traits:
  1. Cool-cyan shadow lift (matching overcast post-rain ambient sky photography)
  2. Subtle radial chromatic aberration near frame corners (~0.75 px)
  3. Gentle smartphone micro-contrast / sharpening
  4. Realistic optical vignette & subtle ISO-640 sensor luminance grain
"""
import sys
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter


def process_phone_look(in_path: Path, out_path: Path):
    tmp = out_path.with_suffix(".tmp_denoise.png")
    # Step 1: Edge-preserving denoise + gentle detail sharpen via ffmpeg
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", str(in_path),
            "-vf", "nlmeans=s=2.4:p=5:r=9,unsharp=5:5:0.42:3:3:0.12",
            str(tmp),
        ],
        check=True,
    )

    img = Image.open(tmp).convert("RGB")
    arr = np.array(img, dtype=np.float32) / 255.0
    h, w, _ = arr.shape

    # Step 2: Subtle corner radial chromatic aberration (R slightly out, B slightly in)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cy, cx = h * 0.5, w * 0.5
    dy = (yy - cy) / h
    dx = (xx - cx) / w
    r2 = dx * dx + dy * dy

    def shift_channel(ch, scale):
        sx = np.clip(cx + (xx - cx) * (1.0 + scale * r2), 0, w - 1)
        sy = np.clip(cy + (yy - cy) * (1.0 + scale * r2), 0, h - 1)
        ix = np.floor(sx).astype(np.int32)
        iy = np.floor(sy).astype(np.int32)
        ix1 = np.minimum(ix + 1, w - 1)
        iy1 = np.minimum(iy + 1, h - 1)
        fx = sx - ix
        fy = sy - iy
        return (
            ch[iy, ix] * (1 - fx) * (1 - fy)
            + ch[iy, ix1] * fx * (1 - fy)
            + ch[iy1, ix] * (1 - fx) * fy
            + ch[iy1, ix1] * fx * fy
        )

    arr[:, :, 0] = shift_channel(arr[:, :, 0], 0.0022)
    arr[:, :, 2] = shift_channel(arr[:, :, 2], -0.0022)

    # Step 3: Photographic overcast rainy split-toning (cool blue-cyan lift in deep shadows, warm highlights intact)
    luma = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
    shadow_w = np.clip((0.36 - luma) / 0.36, 0.0, 1.0) ** 1.6
    arr[:, :, 0] -= shadow_w * 0.010
    arr[:, :, 1] += shadow_w * 0.004
    arr[:, :, 2] += shadow_w * 0.024

    # Step 4: Gentle S-curve micro-contrast & optical corner vignette
    arr = np.clip(arr, 0.0, 1.0)
    arr = arr * 0.90 + (arr * arr * (3.0 - 2.0 * arr)) * 0.10
    vignette = 1.0 - 0.22 * np.clip(r2 * 1.45, 0.0, 1.0)
    arr *= vignette[:, :, None]

    # Step 5: Fine natural ISO-640 smartphone luminance grain (stronger in shadows like real CMOS sensors!)
    rng = np.random.default_rng(2026)
    grain_sigma = (0.008 + 0.014 * shadow_w)[:, :, None]
    grain = rng.normal(0.0, 1.0, (h, w, 1)).astype(np.float32) * grain_sigma
    arr = np.clip(arr + grain, 0.0, 1.0)

    Image.fromarray((arr * 255.0).astype(np.uint8)).save(out_path, optimize=True)
    if tmp.exists():
        tmp.unlink()
    print(f"Phone-camera polished: {out_path.name}")


if __name__ == "__main__":
    for p_str in sys.argv[1:]:
        p = Path(p_str)
        out = p.with_name(p.stem + "_phone.png")
        process_phone_look(p, out)
