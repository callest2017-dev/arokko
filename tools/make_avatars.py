#!/usr/bin/env python3
"""아로꼬 아바타: 생성 원본 -> 200x200 흰 바탕 웹용 PNG(15KB 이하).

얼굴 내용 경계를 찾아 200x200 흰 캔버스 가운데에 앉히되, CSS에서 원형으로
잘라도(border-radius:50%) 어떤 픽셀도 잘리지 않도록 내접원(반지름 95) 안에
들어오는 최대 크기로 맞춘다. 팔레트 색 수를 줄여 가며 15KB 이하로 맞춘다.
"""
import io
import math
import os
from PIL import Image

SRC = "avatars-src"
OUT = "avatars"
SIZE = 200
R_MAX = 95          # 내접원 반지름(200 기준) - 살짝 여유
LIMIT = 15 * 1024

JOBS = [
    ("5-corgi.png", "corgi.png"),
    ("2-golden.png", "golden.png"),
    ("1-maltese.png", "maltese.png"),
    ("4-poodle.png", "poodle.png"),
    ("3-pomeranian.png", "pomeranian.png"),
    ("6-border.png", "border.png"),
    ("8-bichon.png", "bichon.png"),
    ("7-shiba.png", "shiba.png"),
    ("9-chihuahua.png", "chihuahua.png"),
    ("10-shihtzu.png", "shihtzu.png"),
    ("11-dachshund.png", "dachshund.png"),
    ("12-yorkshire.png", "yorkshire.png"),
    ("13-jindo.png", "jindo.png"),
    ("14-frenchie.png", "frenchie.png"),
    ("15-spitz.png", "spitz.png"),
    ("16-mix.png", "mix.png"),
]


def max_radius(img):
    """흰 바탕이 아닌 픽셀의 중심(100,100)으로부터 최대 거리."""
    g = img.convert("L")
    px = g.load()
    c = SIZE / 2.0
    best = 0.0
    for y in range(SIZE):
        for x in range(SIZE):
            if px[x, y] < 246:
                d = math.hypot(x + 0.5 - c, y + 0.5 - c)
                if d > best:
                    best = d
    return best


os.makedirs(OUT, exist_ok=True)
for src, dst in JOBS:
    im = Image.open(os.path.join(SRC, src)).convert("RGB")
    mask = im.convert("L").point(lambda v: 255 if v < 246 else 0)
    box = mask.getbbox()
    if box:
        im = im.crop(box)
    w, h = im.size
    scale = 176.0 / max(w, h)
    # 내접원 안에 다 들어오게 반복 축소
    for _ in range(12):
        nw, nh = max(1, round(w * scale)), max(1, round(h * scale))
        face = im.resize((nw, nh), Image.LANCZOS)
        canvas = Image.new("RGB", (SIZE, SIZE), (255, 255, 255))
        canvas.paste(face, ((SIZE - nw) // 2, (SIZE - nh) // 2))
        r = max_radius(canvas)
        if r <= R_MAX:
            break
        scale *= (R_MAX - 1.5) / r

    best = None
    for colors in (256, 224, 192, 160, 128, 112, 96, 80, 64, 48, 32):
        q = canvas.quantize(colors=colors, method=Image.MEDIANCUT, dither=Image.FLOYDSTEINBERG)
        buf = io.BytesIO()
        q.save(buf, "PNG", optimize=True)
        if len(buf.getvalue()) <= LIMIT:
            best = (colors, buf.getvalue())
            break
    if best is None:
        q = canvas.quantize(colors=32, method=Image.MEDIANCUT, dither=Image.FLOYDSTEINBERG)
        buf = io.BytesIO()
        q.save(buf, "PNG", optimize=True)
        colors, data = 32, buf.getvalue()
        print(f"  ! {dst} over limit at 32 colors: {len(data)} bytes")
    else:
        colors, data = best
    with open(os.path.join(OUT, dst), "wb") as f:
        f.write(data)
    print(f"{dst}: content {nw}x{nh}, radius {r:.1f}, {colors} colors, {len(data)} bytes")
