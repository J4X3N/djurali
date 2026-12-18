#!/usr/bin/env python3
"""
Turn an AI-made picture (front view on the left, back view on the right, white background)
into Pokémon Emerald expansion sprite files.

Usage: python3 tools/djurali/make_sprite.py IMAGE folder_name FRONT_SIZE [--float]
  IMAGE        the picture
  folder_name  e.g. devlet  -> graphics/pokemon/devlet/
  FRONT_SIZE   biggest side of the front sprite in pixels (about 40 for a first stage, 52 middle, 62 final)
  --float      for Pokémon that hover (sprite is raised and given a shadow)

Writes: anim_front.png, back.png, normal.pal, shiny.pal, icon.png, footprint.png
and records sizes in tools/djurali/sprites.json (read by gen.py).
"""
import sys, json, os, colorsys
from collections import deque
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TRANSPARENT = (152, 208, 160)   # index 0, never shown


def background_mask(im, thresh=232):
    """True where the pixel is background: near-white AND connected to the image edge.
    (So white markings inside the creature are kept.)"""
    w, h = im.size
    px = im.load()
    def bg(x, y):
        r, g, b = px[x, y][:3]
        return r >= thresh and g >= thresh and b >= thresh
    mask = [[False] * w for _ in range(h)]
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if bg(x, y) and not mask[y][x]:
                mask[y][x] = True; q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if bg(x, y) and not mask[y][x]:
                mask[y][x] = True; q.append((x, y))
    while q:
        x, y = q.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and not mask[ny][nx] and bg(nx, ny):
                mask[ny][nx] = True; q.append((nx, ny))
    return mask


def split_views(im):
    """Split at the widest empty column gap near the middle."""
    w, h = im.size
    small = im.convert("RGB")
    px = small.load()
    empty = [all(min(px[x, y]) >= 232 for y in range(0, h, 3)) for x in range(w)]
    best, run_start, best_mid = 0, None, w // 2
    for x in range(w // 4, 3 * w // 4):
        if empty[x]:
            if run_start is None: run_start = x
            if x - run_start > best:
                best, best_mid = x - run_start, (x + run_start) // 2
        else:
            run_start = None
    return im.crop((0, 0, best_mid, h)), im.crop((best_mid, 0, w, h))


def cutout(im):
    """RGBA image of just the creature, cropped tight."""
    im = im.convert("RGB")
    mask = background_mask(im)
    w, h = im.size
    out = Image.new("RGBA", (w, h))
    src, dst = im.load(), out.load()
    for y in range(h):
        for x in range(w):
            if not mask[y][x]:
                dst[x, y] = src[x, y] + (255,)
    return out.crop(out.getbbox())


def shrink(rgba, size):
    w, h = rgba.size
    s = size / max(w, h)
    nw, nh = max(1, round(w * s)), max(1, round(h * s))
    # area-average colours, then hard alpha so edges stay crisp
    small = rgba.resize((nw, nh), Image.BOX)
    px = small.load()
    for y in range(nh):
        for x in range(nw):
            r, g, b, a = px[x, y]
            px[x, y] = (r, g, b, 255) if a >= 110 else (0, 0, 0, 0)
    return small


def place(sprite, canvas=64, raise_px=0):
    """Bottom-centre on a 64x64 canvas."""
    c = Image.new("RGBA", (canvas, canvas))
    x = (canvas - sprite.width) // 2
    y = canvas - sprite.height - raise_px
    c.paste(sprite, (x, max(0, y)), sprite)
    return c


def build_palette(images, ncolors=15):
    strip_w = sum(i.width for i in images)
    strip = Image.new("RGB", (strip_w, 64), (0, 0, 0))
    opaque = []
    x0 = 0
    for im in images:
        px = im.load()
        for y in range(im.height):
            for x in range(im.width):
                if px[x, y][3]:
                    c = px[x, y][:3]
                    h, l, s = colorsys.rgb_to_hls(*(v / 255 for v in c))
                    # small bright details (eyes, ears, mouths, flames) would get lost
                    # among the big dark areas, so they count extra
                    weight = 4 if (s > 0.35 and l > 0.15) else 1
                    opaque.extend([c] * weight)
    side = int(len(opaque) ** 0.5) + 1
    sample = Image.new("RGB", (side, side), opaque[0])
    sp = sample.load()
    for i, c in enumerate(opaque):
        sp[i % side, i // side] = c
    q = sample.quantize(colors=ncolors, method=Image.Quantize.MEDIANCUT, kmeans=4)
    pal = q.getpalette()[: ncolors * 3]
    cols = [tuple(pal[i * 3:i * 3 + 3]) for i in range(ncolors)]
    # snap to GBA 5-bit colour
    cols = [tuple((v >> 3) << 3 for v in c) for c in cols]
    return [TRANSPARENT] + cols


def to_indexed(rgba, palette):
    out = Image.new("P", rgba.size, 0)
    flat = []
    for c in palette: flat += list(c)
    out.putpalette(flat + [0] * (768 - len(flat)))
    src, dst = rgba.load(), out.load()
    cache = {}
    for y in range(rgba.height):
        for x in range(rgba.width):
            r, g, b, a = src[x, y]
            if not a:
                continue
            key = (r, g, b)
            if key not in cache:
                cache[key] = min(range(1, len(palette)),
                                 key=lambda i: (palette[i][0] - r) ** 2 * 3 + (palette[i][1] - g) ** 2 * 4 + (palette[i][2] - b) ** 2 * 2)
            dst[x, y] = cache[key]
    return out


def write_pal(path, palette):
    with open(path, "w", newline="\r\n") as f:
        f.write("JASC-PAL\n0100\n16\n")
        for c in palette + [(0, 0, 0)] * (16 - len(palette)):
            f.write(f"{c[0]} {c[1]} {c[2]}\n")


def shiny_of(palette):
    """Rotate the hue of coloured shades; keep near-greys (black fur, outline, white) as they are,
    but tint dark greys slightly so the shiny is noticeable."""
    out = [palette[0]]
    for r, g, b in palette[1:]:
        h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
        if s > 0.25 and 0.12 < l < 0.92:
            h = (h + 0.45) % 1.0
        elif l < 0.5 and l > 0.06:
            h, s = 0.6, min(1.0, s + 0.25)   # greys get a blue tint
        r2, g2, b2 = colorsys.hls_to_rgb(h, l, s)
        out.append(tuple((int(v * 255) >> 3) << 3 for v in (r2, g2, b2)))
    return out


def read_pal(path):
    lines = open(path).read().split()
    vals = list(map(int, lines[3:3 + 48]))
    return [tuple(vals[i:i + 3]) for i in range(0, 48, 3)]


def make_icon(front_cut, folder):
    best = None
    icon_small = place(shrink(front_cut, 30), canvas=32, raise_px=1)
    for i in range(6):
        pal = read_pal(f"{ROOT}/graphics/pokemon/icon_palettes/pal{i}.pal")
        idx = to_indexed(icon_small, pal)
        err = 0
        a, b = icon_small.load(), idx.load()
        for y in range(32):
            for x in range(32):
                if a[x, y][3]:
                    c, p = a[x, y][:3], pal[b[x, y]]
                    err += sum((c[k] - p[k]) ** 2 for k in range(3))
        if best is None or err < best[0]:
            best = (err, i, idx, pal)
    _, pal_i, frame, pal = best
    icon = Image.new("P", (32, 64), 0)
    icon.putpalette(frame.getpalette())
    icon.paste(frame, (0, 0))
    icon.paste(frame, (0, 33))   # second frame bobs down 1px
    icon.save(f"{folder}/icon.png")
    return pal_i


def make_footprint(folder):
    fp = Image.new("P", (16, 16), 0)
    fp.putpalette([255, 255, 255, 0, 0, 0] + [0] * 762)
    px = fp.load()
    # simple 4-toed paw
    for (cx, cy, r) in ((8, 10, 3), (4, 5, 1.5), (7, 3, 1.5), (10, 3, 1.5), (13, 5, 1.5)):
        for y in range(16):
            for x in range(16):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r + 0.5:
                    px[x, y] = 1
    fp.save(f"{folder}/footprint.png")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    floating = "--float" in sys.argv
    src, name, fsize = args[0], args[1], int(args[2])
    folder = f"{ROOT}/graphics/pokemon/{name}"
    os.makedirs(folder, exist_ok=True)

    im = Image.open(src).convert("RGB")
    left, right = split_views(im)
    front_cut, back_cut = cutout(left), cutout(right)

    raise_px = 6 if floating else 0
    front = place(shrink(front_cut, fsize), raise_px=raise_px)
    back = place(shrink(back_cut, min(64, fsize + 8)))

    pal = build_palette([front, back])
    front_i, back_i = to_indexed(front, pal), to_indexed(back, pal)

    # anim_front: frame 1 on top, frame 2 (1px higher, a small bounce) below
    anim = Image.new("P", (64, 128), 0)
    anim.putpalette(front_i.getpalette())
    anim.paste(front_i, (0, 0))
    up = front_i.crop((0, 1, 64, 64))
    anim.paste(up, (0, 64))
    anim.save(f"{folder}/anim_front.png")
    back_i.save(f"{folder}/back.png")
    write_pal(f"{folder}/normal.pal", pal)
    write_pal(f"{folder}/shiny.pal", shiny_of(pal))
    icon_pal = make_icon(front_cut, folder)
    make_footprint(folder)

    fb, bb = front.getbbox(), back.getbbox()
    meta_path = f"{ROOT}/tools/djurali/sprites.json"
    meta = json.load(open(meta_path)) if os.path.exists(meta_path) else {}
    meta[name] = {
        "frontSize": [fb[2] - fb[0], fb[3] - fb[1]],
        "backSize": [bb[2] - bb[0], bb[3] - bb[1]],
        "iconPal": icon_pal,
        "float": floating,
    }
    json.dump(meta, open(meta_path, "w"), indent=2, sort_keys=True)

    # preview sheet (not used by the game): normal, shiny, back, icon at 4x
    prev = Image.new("RGB", (64 * 4 + 32, 64), (255, 255, 255))
    sh = front_i.copy(); flat = []
    for c in shiny_of(pal): flat += list(c)
    sh.putpalette(flat + [0] * (768 - len(flat)))
    for i, p in enumerate((front_i, sh, back_i)):
        rgba = p.convert("RGBA"); d = rgba.load()
        for y in range(64):
            for x in range(64):
                if p.getpixel((x, y)) == 0: d[x, y] = (255, 255, 255, 255)
        prev.paste(rgba.convert("RGB"), (i * 64 + i * 8, 0))
    prev.resize((prev.width * 3, prev.height * 3), Image.NEAREST).save(f"/tmp/preview_{name}.png")
    print(name, meta[name])


if __name__ == "__main__":
    main()
