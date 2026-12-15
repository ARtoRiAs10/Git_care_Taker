#!/usr/bin/env python3
"""Generate original animated GIFs for the GitHub profile (PIL, no external assets):
racing car at dusk, a glowing golden ring (Elden-Ring-inspired), and a
blue-flame knight (Artorias-inspired). All drawings are original code art."""
import math, random
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path("/workspaces/ARtoRiAs10-profile/assets")
W, H, N = 480, 220, 24

def lerp(a, b, t): return a + (b - a) * t

def sky(d, top, mid, bot):
    for y in range(H):
        t = y / H
        c = tuple(int(lerp(lerp(top[i], mid[i], t), bot[i], t)) if t > .5 else int(lerp(top[i], mid[i], t*2)) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)

def racing():
    frames = []
    rng = random.Random(7)
    stars = [(rng.randrange(W), rng.randrange(70)) for _ in range(40)]
    for f in range(N):
        im = Image.new("RGB", (W, H), (10, 10, 25)); d = ImageDraw.Draw(im, "RGBA")
        sky(d, (8, 8, 30), (60, 30, 70), (200, 90, 60))
        for x, y in stars: d.point((x, y), fill=(255, 255, 230))
        d.ellipse([330, 18, 378, 66], fill=(255, 214, 140))  # low sun/moon
        # mountains parallax
        off = (f * 2) % 60
        d.polygon([(x-off, 150) for x in range(0, W+120, 60)] + [(W, 165), (0, 165)], fill=(35, 25, 55))
        # road
        d.rectangle([0, 165, W, H], fill=(22, 22, 30))
        dash = (f * 14) % 48
        for x in range(-48, W, 48): d.rectangle([x+dash, 190, x+dash+26, 195], fill=(240, 200, 90))
        d.line([(0, 168), (W, 168)], fill=(255, 90, 90), width=3)
        # speed lines
        for i in range(6):
            y = 120 + i * 9; x = (f * 30 + i * 90) % 520
            d.line([(x, y), (x+36, y)], fill=(180, 200, 255, 120), width=2)
        # car (side profile, original polygon)
        bob = int(math.sin(f / 3) * 2)
        cx, cy = 120, 150 + bob
        d.polygon([(cx, cy+26), (cx+14, cy+6), (cx+44, cy-8), (cx+86, cy-12), (cx+118, cy+2), (cx+150, cy+10), (cx+176, cy+26)], fill=(190, 25, 35))
        d.polygon([(cx+52, cy-8), (cx+66, cy-26), (cx+108, cy-28), (cx+124, cy-10)], fill=(150, 200, 255))  # glasshouse
        d.rectangle([cx+8, cy+22, cx+168, cy+30], fill=(120, 15, 25))
        for wx in (cx+42, cx+132):  # wheels with rotating spoke
            d.ellipse([wx-16, cy+14, wx+16, cy+46], fill=(12, 12, 14), outline=(200, 200, 200), width=2)
            a = f * 0.9 + wx
            d.line([(wx, cy+30), (wx+13*math.cos(a), cy+30+13*math.sin(a))], fill=(220, 220, 220), width=3)
        d.text((8, 6), "MIDNIGHT GP - 3D MOTION STUDY", fill=(255, 220, 150))
        frames.append(im)
    return frames

def ring():
    frames = []; rng = random.Random(11)
    motes = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(.4, 1.6)) for _ in range(70)]
    for f in range(N):
        im = Image.new("RGB", (W, H), (6, 6, 10)); d = ImageDraw.Draw(im, "RGBA")
        sky(d, (4, 4, 12), (18, 16, 30), (42, 34, 20))
        cx, cy = W//2, 105
        # tree silhouette
        d.polygon([(cx-8, 200), (cx+8, 200), (cx+3, 120), (cx-3, 120)], fill=(12, 10, 8))
        for dx, dy, w in ((-46, 78, 5), (-30, 66, 4), (34, 70, 4), (24, 58, 5), (0, 48, 6), (-14, 56, 3)):
            hw = w + int(2*math.sin(f/4 + dx))
            d.line([(cx, 108), (cx+dx, dy)], fill=(90, 70, 30), width=max(1, hw))
        # the ring: glowing arcs rotating
        for r, col in ((74, (255, 190, 60, 60)), (66, (255, 205, 90, 255))):
            start = f * 6
            for k in range(3):
                d.arc([cx-r, cy-r, cx+r, cy+r], start + k*120, start + k*120 + 78, fill=col, width=5 if r > 70 else 4)
        d.ellipse([cx-52, cy-52, cx+52, cy+52], outline=(255, 225, 160, 140), width=1)
        # rising golden motes
        for x, y, s in motes:
            yy = (y - f * s * 2) % H
            d.ellipse([x, yy, x+2, yy+2], fill=(255, 210, 110))
        d.text((8, 6), "THE GOLDEN RING - 3D STUDY", fill=(255, 220, 150))
        frames.append(im)
    return frames

def knight():
    frames = []; rng = random.Random(3)
    wisps = [(rng.uniform(0, W), rng.uniform(0, H)) for _ in range(50)]
    for f in range(N):
        im = Image.new("RGB", (W, H), (8, 12, 22)); d = ImageDraw.Draw(im, "RGBA")
        sky(d, (8, 12, 22), (16, 26, 44), (30, 45, 70))
        # broken pillars
        for x, h in ((30, 90), (70, 60), (400, 110), (440, 70)):
            d.rectangle([x, 200-h, x+18, 200], fill=(40, 48, 66))
            d.rectangle([x-4, 200-h, x+22, 200-h+8], fill=(52, 62, 84))
        # mist
        for x, y in wisps:
            xx = (x + f * 0.7) % W
            d.ellipse([xx, y, xx+22, y+5], fill=(90, 140, 200, 40))
        cx, cy = 240, 96  # knight silhouette (original polygon art)
        d.polygon([(cx-26, cy+86), (cx-20, cy+30), (cx-30, cy-6), (cx-16, cy-38), (cx-4, cy-54), (cx+10, cy-50),
                   (cx+22, cy-34), (cx+28, cy-2), (cx+24, cy+34), (cx+30, cy+86)], fill=(16, 20, 30))  # cloak/body
        d.ellipse([cx-17, cy-58, cx+17, cy-24], fill=(24, 30, 44), outline=(120, 180, 255), width=2)  # helm
        for dx, dy in ((-10, -56), (0, -62), (10, -56)):  # plume
            d.line([(cx+dx//2, cy-52), (cx+dx, cy+dy+6)], fill=(70, 150, 255), width=4)
        # greatsword diagonal, raised, with animated blue flame
        hx, hy = cx+18, cy-24
        tx, ty = cx+120, cy-88
        d.line([(hx, hy), (tx, ty)], fill=(190, 215, 255), width=7)
        d.line([(hx+14, hy+16), (hx+34, hy-2)], fill=(90, 100, 120), width=6)
        for k in range(7):
            t = k / 6; px, py = lerp(hx, tx, t), lerp(hy, ty, t)
            fl = 8 + 5 * math.sin(f * 1.7 + k * 1.3)
            d.polygon([(px-7, py+3), (px, py-fl-8), (px+7, py+3)], fill=(80, 170, 255, 200))
        d.text((8, 6), "THE BLUE-FLAME KNIGHT - 3D STUDY", fill=(170, 210, 255))
        frames.append(im)
    return frames

def save(frames, name):
    path = OUT / name
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=70, loops=0, optimize=True)
    print(name, round(path.stat().st_size/1024), "KB")

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    save(racing(), "racing-3d.gif")
    save(ring(), "elden-ring-3d.gif")
    save(knight(), "artorias-3d.gif")
