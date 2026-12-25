#!/usr/bin/env python3
"""
Downloads real CC0 2K PBR textures & Overcast HDRI from Poly Haven
and generates custom high-res Vietnamese alley textures, puddle/ripple maps, and drizzle audio.
"""
import os
import json
import math
import wave
import struct
import urllib.request
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = Path("/home/antigravity/vn-rain-alley-ue5/assets")
PBR_DIR = BASE / "pbr"
HDRI_DIR = BASE / "hdri"
CUSTOM_DIR = BASE / "custom"
AUDIO_DIR = BASE / "audio"

for d in (PBR_DIR, HDRI_DIR, CUSTOM_DIR, AUDIO_DIR):
    d.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "VNRainAlleyUE5/1.0"}


def fetch_json(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())


def download_file(url, dest: Path):
    if dest.exists() and dest.stat().st_size > 1000:
        print(f"  [skip] {dest.name}")
        return
    print(f"  [down] {dest.name} <- {url}")
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as r, open(dest, "wb") as f:
        f.write(r.read())


def download_polyhaven():
    # 1. Overcast HDRI (2k)
    hdri_id = "kloofendal_overcast_puresky"
    print(f"Fetching HDRI: {hdri_id}")
    files = fetch_json(f"https://api.polyhaven.com/files/{hdri_id}")
    hdr_url = files["hdri"]["2k"]["hdr"]["url"]
    download_file(hdr_url, HDRI_DIR / f"{hdri_id}_2k.hdr")

    # 2. Curated 2K PBR textures for authentic Vietnamese rainy alley
    textures = [
        "asphalt_02",
        "concrete_floor_damaged_01",
        "damaged_plaster",
        "beige_wall_001",
        "blue_plaster_weathered",
        "grey_plaster_02",
        "rusty_corrugated_iron",
        "rusted_shutter",
        "green_metal_rust",
        "concrete_moss",
        "wood_planks_dirt",
        "clay_roof_tiles_02",
    ]
    for tid in textures:
        print(f"Fetching PBR 2K: {tid}")
        tdir = PBR_DIR / tid
        tdir.mkdir(exist_ok=True)
        files = fetch_json(f"https://api.polyhaven.com/files/{tid}")
        # Maps to grab: Diffuse, Rough (or arm), nor_gl (for Blender)
        wanted = {
            "Diffuse": "diff",
            "Rough": "rough",
            "nor_gl": "nor_gl",
            "AO": "ao",
            "Displacement": "disp",
        }
        for key, short in wanted.items():
            if key not in files:
                continue
            res_map = files[key].get("2k") or files[key].get("1k")
            if not res_map:
                continue
            # Prefer jpg for diffuse/rough/ao/disp (lighter for 16GB RAM) and png/jpg for normal
            fmt = "jpg" if "jpg" in res_map else ("png" if "png" in res_map else next(iter(res_map)))
            if key == "nor_gl" and "png" in res_map:
                fmt = "png"
            url = res_map[fmt]["url"]
            ext = ".png" if fmt == "png" else ".jpg"
            download_file(url, tdir / f"{tid}_{short}{ext}")


def find_font(bold=True, size=64):
    candidates = (
        [
            "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def add_weathering(img: Image.Image, strength=0.35, seed=42) -> Image.Image:
    rng = np.random.default_rng(seed)
    arr = np.array(img, dtype=np.float32)
    h, w = arr.shape[:2]

    # Vertical rain streaks from top
    streak_base = rng.normal(0.0, 1.0, (1, w)).astype(np.float32)
    # Smooth horizontally
    kernel = np.ones(7, dtype=np.float32) / 7.0
    streak_col = np.convolve(streak_base[0], kernel, mode="same")
    y_grad = np.linspace(1.0, 0.15, h, dtype=np.float32)[:, None]
    streaks = np.clip(streak_col[None, :] * y_grad * 45.0 * strength, -35, 10)

    # Fine grime grain
    grain = rng.normal(0, 12 * strength, (h, w, 1)).astype(np.float32)

    # Edge vignette/rust darkening
    yy, xx = np.mgrid[0:h, 0:w]
    edge_dist = np.minimum(np.minimum(xx / w, 1 - xx / w), np.minimum(yy / h, 1 - yy / h))
    edge_dark = np.clip((0.08 - edge_dist) / 0.08, 0, 1) * 55 * strength

    arr[:, :, 0] = np.clip(arr[:, :, 0] + streaks + grain[:, :, 0] - edge_dark * 0.6, 0, 255)
    arr[:, :, 1] = np.clip(arr[:, :, 1] + streaks * 1.05 + grain[:, :, 0] - edge_dark * 0.9, 0, 255)
    arr[:, :, 2] = np.clip(arr[:, :, 2] + streaks * 1.15 + grain[:, :, 0] - edge_dark * 1.1, 0, 255)
    return Image.fromarray(arr.astype(np.uint8))


def generate_custom_textures():
    print("Generating custom Vietnamese 2K textures...")

    # 1. Cafe Lightbox Sign (CÀ PHÊ SỮA ĐÁ - TRÀ ĐÁ) 1024x1536 (vertical hanging box)
    W, H = 1024, 1536
    img = Image.new("RGB", (W, H), (242, 232, 200))
    d = ImageDraw.Draw(img)
    # Outer retro red border + inner thin blue border
    d.rectangle([24, 24, W - 24, H - 24], outline=(188, 28, 24), width=26)
    d.rectangle([62, 62, W - 62, H - 62], outline=(24, 62, 145), width=8)
    # Top header banner
    d.rectangle([82, 82, W - 82, 310], fill=(190, 26, 22))
    f_xl = find_font(True, 138)
    f_lg = find_font(True, 108)
    f_md = find_font(True, 72)
    f_sm = find_font(True, 52)
    d.text((W // 2, 195), "CÀ PHÊ", fill=(255, 228, 80), font=f_xl, anchor="mm")
    d.text((W // 2, 430), "SỮA ĐÁ", fill=(185, 25, 22), font=f_xl, anchor="mm")
    d.line([140, 540, W - 140, 540], fill=(24, 62, 145), width=10)
    d.text((W // 2, 675), "TRÀ ĐÁ", fill=(18, 86, 155), font=f_lg, anchor="mm")
    d.text((W // 2, 825), "NƯỚC NGỌT", fill=(28, 72, 128), font=f_md, anchor="mm")
    d.text((W // 2, 955), "BẠC XỈU - CA CAO", fill=(140, 52, 24), font=f_sm, anchor="mm")
    # Retro coffee cup emblem
    d.ellipse([W // 2 - 120, 1050, W // 2 + 120, 1270], outline=(165, 42, 26), width=12)
    d.text((W // 2, 1160), "PHIN", fill=(165, 42, 26), font=f_md, anchor="mm")
    # Footer address
    d.rectangle([82, 1320, W - 82, H - 82], fill=(22, 58, 130))
    d.text((W // 2, 1388), "HẺM 42/18 • MỞ CỬA 5H-22H", fill=(255, 242, 195), font=find_font(True, 44), anchor="mm")

    weathered = add_weathering(img, strength=0.45, seed=11)
    weathered.save(CUSTOM_DIR / "sign_cafe_albedo.png")

    # Emissive map: fluorescent tube brightness falloff (brighter middle, dirtier corners)
    arr = np.array(weathered, dtype=np.float32) / 255.0
    yy, xx = np.mgrid[0:H, 0:W]
    # Two vertical internal fluorescent tubes at x=0.33 and x=0.67
    tube1 = np.exp(-((xx / W - 0.34) ** 2) / 0.06)
    tube2 = np.exp(-((xx / W - 0.66) ** 2) / 0.06)
    vfall = 1.0 - 0.35 * ((yy / H - 0.5) * 2.0) ** 2
    glow = np.clip((0.55 + 0.55 * np.maximum(tube1, tube2)) * vfall, 0.25, 1.15)
    # Warm tint
    emis = arr * glow[:, :, None] * np.array([1.05, 0.92, 0.72])[None, None, :]
    Image.fromarray(np.clip(emis * 255, 0, 255).astype(np.uint8)).save(CUSTOM_DIR / "sign_cafe_emissive.png")

    # 2. Horizontal Weathered Shop Sign (TẠP HÓA CÔ BA) 2048x640
    W, H = 2048, 640
    img = Image.new("RGB", (W, H), (28, 76, 148))
    d = ImageDraw.Draw(img)
    d.rectangle([18, 18, W - 18, H - 18], outline=(240, 208, 72), width=16)
    d.text((W // 2, 200), "TẠP HÓA CÔ BA", fill=(250, 220, 68), font=find_font(True, 155), anchor="mm")
    d.line([160, 325, W - 160, 325], fill=(240, 240, 230), width=6)
    d.text((W // 2, 425), "NƯỚC GIẢI KHÁT • BIA • MÌ GÓI • THẺ CÀO", fill=(238, 242, 245), font=find_font(True, 66), anchor="mm")
    d.text((W // 2, 535), "CÓ BƠM VÁ XE MÁY - ĐỔI GAS", fill=(255, 196, 110), font=find_font(True, 52), anchor="mm")
    weathered2 = add_weathering(img, strength=0.72, seed=23)
    weathered2.save(CUSTOM_DIR / "sign_taphoa_albedo.png")

    # 3. Vietnamese Blue Enamel House Number Plate (42/18) 512x320
    W, H = 512, 320
    img = Image.new("RGB", (W, H), (16, 48, 118))
    d = ImageDraw.Draw(img)
    d.rectangle([14, 14, W - 14, H - 14], outline=(235, 238, 242), width=10)
    d.text((W // 2, 138), "42/18", fill=(242, 245, 248), font=find_font(True, 132), anchor="mm")
    d.text((W // 2, 255), "HẺM 42 • PHƯỜNG 6", fill=(220, 228, 238), font=find_font(True, 34), anchor="mm")
    add_weathering(img, strength=0.55, seed=31).save(CUSTOM_DIR / "house_plate_albedo.png")

    # 4. Pole Flyers & Wall Stencils (512x512)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (225, 218, 200))
    d = ImageDraw.Draw(img)
    d.rectangle([16, 16, W - 16, H - 16], outline=(180, 30, 25), width=8)
    d.text((W // 2, 105), "KHOAN CẮT", fill=(185, 28, 24), font=find_font(True, 66), anchor="mm")
    d.text((W // 2, 195), "BÊ TÔNG", fill=(185, 28, 24), font=find_font(True, 72), anchor="mm")
    d.text((W // 2, 305), "HÚT HẦM CẦU", fill=(20, 52, 125), font=find_font(True, 50), anchor="mm")
    d.text((W // 2, 415), "0903.412.889", fill=(25, 25, 25), font=find_font(True, 58), anchor="mm")
    add_weathering(img, strength=0.75, seed=41).save(CUSTOM_DIR / "pole_flyer_albedo.png")

    # 5. Vintage Vietnamese Cement Tile (Gạch Bông) 1024x1024 (2x2 tiles seamless)
    W = 1024
    img = Image.new("RGB", (W, W), (212, 204, 186))
    d = ImageDraw.Draw(img)
    half = W // 2
    for gx in (0, half):
        for gy in (0, half):
            cx, cy = gx + half // 2, gy + half // 2
            # Tile grout border
            d.rectangle([gx, gy, gx + half - 1, gy + half - 1], outline=(118, 114, 106), width=8)
            # Outer teal square
            d.rectangle([gx + 26, gy + 26, gx + half - 26, gy + half - 26], outline=(48, 96, 94), width=16)
            # Diamond motif
            pts = [(cx, gy + 58), (gx + half - 58, cy), (cx, gy + half - 58), (gx + 58, cy)]
            d.polygon(pts, fill=(176, 134, 68), outline=(42, 74, 72))
            # Inner flower petals
            for ang in range(0, 360, 45):
                rad = math.radians(ang)
                px = cx + int(math.cos(rad) * 86)
                py = cy + int(math.sin(rad) * 86)
                d.ellipse([px - 36, py - 36, px + 36, py + 36], fill=(48, 96, 94))
            d.ellipse([cx - 46, cy - 46, cx + 46, cy + 46], fill=(224, 214, 192), outline=(140, 56, 42), width=10)
    add_weathering(img, strength=0.35, seed=55).save(CUSTOM_DIR / "gach_bong_albedo.png")

    # 6. Vietnamese Red Wall Calendar (Lịch Bloc) 512x768
    W, H = 512, 768
    img = Image.new("RGB", (W, H), (178, 22, 22))
    d = ImageDraw.Draw(img)
    d.rectangle([18, 18, W - 18, H - 18], outline=(235, 195, 65), width=10)
    d.text((W // 2, 130), "PHÚC • LỘC • THỌ", fill=(248, 212, 78), font=find_font(True, 44), anchor="mm")
    d.rectangle([58, 250, W - 58, 690], fill=(242, 236, 224))
    d.text((W // 2, 330), "THÁNG 10", fill=(185, 25, 25), font=find_font(True, 46), anchor="mm")
    d.text((W // 2, 495), "24", fill=(24, 24, 24), font=find_font(True, 185), anchor="mm")
    d.text((W // 2, 635), "THỨ BẢY", fill=(185, 25, 25), font=find_font(True, 42), anchor="mm")
    add_weathering(img, strength=0.2, seed=61).save(CUSTOM_DIR / "vn_calendar_albedo.png")

    # 7. Puddle Mask (2048x2048) & Concentric Raindrop Ripple Normal Map (1024x1024)
    print("Generating puddle mask & raindrop ripple normal map...")
    S = 1024
    rng = np.random.default_rng(77)
    # Multi-octave smooth noise via FFT for organic puddles
    fy = np.fft.fftfreq(S)[:, None]
    fx = np.fft.fftfreq(S)[None, :]
    freq = np.sqrt(fx ** 2 + fy ** 2)
    freq[0, 0] = 1.0
    spectrum = (rng.normal(size=(S, S)) + 1j * rng.normal(size=(S, S))) / (freq ** 2.15)
    spectrum[0, 0] = 0
    noise = np.fft.ifft2(spectrum).real
    noise = (noise - noise.min()) / (noise.max() - noise.min())

    # Bias puddles toward alley center-left & wheel ruts (U=X across road, V=Y along road)
    yy, xx = np.mgrid[0:S, 0:S]
    u = xx / S  # 0..1 across width
    v = yy / S  # 0..1 along length
    # Stronger pooling near center & cafe side (u around 0.35..0.68) and multiple spots along v
    rut1 = np.exp(-((u - 0.38) ** 2) / 0.045)
    rut2 = np.exp(-((u - 0.65) ** 2) / 0.038)
    edge_dry = np.clip(np.minimum(u, 1.0 - u) * 7.0, 0.0, 1.0)
    # Add deliberate hero puddles in foreground (v~0.22), cafe reflection zone (v~0.42), streetlamp zone (v~0.68)
    hero1 = np.exp(-(((u - 0.44) ** 2) / 0.035 + ((v - 0.24) ** 2) / 0.014))
    hero2 = np.exp(-(((u - 0.52) ** 2) / 0.055 + ((v - 0.48) ** 2) / 0.022))
    hero3 = np.exp(-(((u - 0.46) ** 2) / 0.045 + ((v - 0.72) ** 2) / 0.018))
    puddle_field = (0.58 * noise + 0.30 * np.maximum(rut1, rut2) + 0.42 * np.maximum.reduce([hero1, hero2, hero3])) * edge_dry
    # Smooth threshold into standing water (1.0) vs damp concrete (0.25..0.55)
    puddle_mask = np.clip((puddle_field - 0.46) / 0.14, 0.0, 1.0)
    # Smoothstep
    puddle_mask = puddle_mask * puddle_mask * (3.0 - 2.0 * puddle_mask)
    Image.fromarray((puddle_mask * 255).astype(np.uint8)).resize((2048, 2048), Image.BICUBIC).save(
        CUSTOM_DIR / "puddle_mask.png"
    )

    # Raindrop ripple normal map (tileable 1024x1024) for active light drizzle!
    R = 1024
    hmap = np.zeros((R, R), dtype=np.float32)
    yy, xx = np.mgrid[0:R, 0:R]
    # 55 scattered raindrop impacts with tileable wrap-around distance
    for _ in range(55):
        cx = rng.uniform(0, R)
        cy = rng.uniform(0, R)
        max_rad = rng.uniform(18, 56)
        amp = rng.uniform(0.35, 1.0)
        dx = np.abs(xx - cx)
        dx = np.minimum(dx, R - dx)
        dy = np.abs(yy - cy)
        dy = np.minimum(dy, R - dy)
        dist = np.sqrt(dx * dx + dy * dy)
        # Damped concentric wave ring
        env = np.exp(-((dist - max_rad * 0.55) ** 2) / (2.0 * (max_rad * 0.22) ** 2)) * (dist < max_rad)
        wave_v = np.sin(dist * (2.0 * math.pi / 11.0)) * env * amp
        hmap += wave_v

    # Compute OpenGL tangent-space normal map from heightmap
    gx = (np.roll(hmap, -1, axis=1) - np.roll(hmap, 1, axis=1)) * 2.2
    gy = (np.roll(hmap, -1, axis=0) - np.roll(hmap, 1, axis=0)) * 2.2
    nz = np.ones_like(hmap)
    length = np.sqrt(gx * gx + gy * gy + nz * nz)
    nx = (-gx / length) * 0.5 + 0.5
    ny = (gy / length) * 0.5 + 0.5
    nz_n = (nz / length) * 0.5 + 0.5
    norm_rgb = np.stack([nx, ny, nz_n], axis=-1)
    Image.fromarray(np.clip(norm_rgb * 255, 0, 255).astype(np.uint8)).save(
        CUSTOM_DIR / "puddle_ripples_normal.png"
    )


def generate_rain_audio():
    """Generate seamless stereo WAV audio loops for UE5 3D ambient drizzle & tin roof drips."""
    print("Generating 3D drizzle & tin-roof rain audio loops...")
    sr = 44100
    dur = 12.0
    n = int(sr * dur)
    rng = np.random.default_rng(101)

    # 1. Soft alley drizzle + distant city rumble (seamless pink-ish noise + soft drops)
    freqs = np.fft.rfftfreq(n, 1.0 / sr)
    spec_l = rng.normal(size=len(freqs)) + 1j * rng.normal(size=len(freqs))
    spec_r = rng.normal(size=len(freqs)) + 1j * rng.normal(size=len(freqs))
    # Shape: gentle low rumble + soft high rain hiss
    shaper = 0.35 / np.maximum(freqs, 30.0) ** 0.55 + 0.008 * np.exp(-((freqs - 3600.0) / 2400.0) ** 2)
    shaper[0] = 0
    left = np.fft.irfft(spec_l * shaper, n)
    right = np.fft.irfft(spec_r * shaper, n)
    left /= np.max(np.abs(left)) * 4.5
    right /= np.max(np.abs(right)) * 4.5

    # Scatter gentle puddle plinks (light sporadic drizzle)
    for _ in range(140):
        t0 = int(rng.uniform(0, n - 4000))
        f0 = rng.uniform(900, 2600)
        tt = np.arange(2200) / sr
        # Slight upward pitch chirp like real water drop in puddle!
        plink = np.sin(2 * math.pi * (f0 * tt + 450 * tt * tt)) * np.exp(-tt * 75.0) * rng.uniform(0.04, 0.16)
        pan = rng.uniform(0.15, 0.85)
        left[t0 : t0 + len(plink)] += plink * (1.0 - pan)
        right[t0 : t0 + len(plink)] += plink * pan

    def save_wav(path, l_ch, r_ch):
        interleaved = np.empty(len(l_ch) * 2, dtype=np.int16)
        interleaved[0::2] = np.clip(l_ch * 32767, -32767, 32767).astype(np.int16)
        interleaved[1::2] = np.clip(r_ch * 32767, -32767, 32767).astype(np.int16)
        with wave.open(str(path), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(interleaved.tobytes())

    save_wav(AUDIO_DIR / "rain_drizzle_alley.wav", left, right)

    # 2. Tin roof metallic drips (for localized 3D sound above cafe awning!)
    tl = np.zeros(n, dtype=np.float32)
    tr = np.zeros(n, dtype=np.float32)
    for _ in range(180):
        t0 = int(rng.uniform(0, n - 3000))
        f_base = rng.uniform(260, 620)
        tt = np.arange(2600) / sr
        hit = (
            (np.sin(2 * math.pi * f_base * tt) + 0.5 * np.sin(2 * math.pi * f_base * 2.37 * tt))
            * np.exp(-tt * 38.0)
            + rng.normal(0, 0.35, len(tt)) * np.exp(-tt * 240.0)
        ) * rng.uniform(0.06, 0.22)
        pan = rng.uniform(0.2, 0.8)
        tl[t0 : t0 + len(hit)] += hit * (1.0 - pan)
        tr[t0 : t0 + len(hit)] += hit * pan
    save_wav(AUDIO_DIR / "tin_roof_drips.wav", tl, tr)
    print("Audio generated successfully.")


if __name__ == "__main__":
    download_polyhaven()
    generate_custom_textures()
    generate_rain_audio()
    print("ALL ASSETS READY!")
