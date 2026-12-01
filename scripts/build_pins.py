"""Render Pinterest pins (1000x1500 PNG) for jamienicolebooks.com.

Usage: python3 build_pins.py [--art-dir art] [--out pins] [--only s01,r02]
Reads pins.json from the repo root. Art images are looked up as
<art-dir>/<art key>.jpg (downloaded by scripts/fetch_art.py). Art is scaled
to fit and never cropped or altered.
"""
import argparse, json, os, random, textwrap
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1000, 1500
FONTS = os.path.join(ROOT, "fonts")

THEMES = {
    "solen": dict(bg=(248, 242, 230), ink=(22, 41, 66), accent=(24, 120, 128), gold=(214, 160, 60),
                  dark_bg=(18, 32, 58), dark_ink=(246, 236, 214)),
    "memoir": dict(bg=(250, 244, 240), ink=(58, 42, 52), accent=(150, 84, 96), gold=(196, 148, 120),
                   dark_bg=(64, 44, 56), dark_ink=(250, 240, 232)),
}


def font(name, size, weight=None):
    f = ImageFont.truetype(os.path.join(FONTS, name), size)
    if weight is not None:
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
    return f


def serif(size, weight=700): return font("PlayfairDisplay.ttf", size, weight)
def serif_i(size, weight=500): return font("PlayfairDisplay-Italic.ttf", size, weight)
def sans(size, weight=600): return font("SourceSans3.ttf", size, weight)


def wrap(d, text, f, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit_text(d, text, maker, max_w, max_h, start, minimum, spacing=1.18):
    size = start
    while size >= minimum:
        f = maker(size)
        lines = wrap(d, text, f, max_w)
        h = len(lines) * size * spacing
        if h <= max_h:
            return f, lines, size
        size -= 4
    f = maker(minimum)
    return f, wrap(d, text, f, max_w), minimum


def draw_lines(d, lines, f, size, y, fill, spacing=1.18, x_center=W / 2):
    for ln in lines:
        w = d.textlength(ln, font=f)
        d.text((x_center - w / 2, y), ln, font=f, fill=fill)
        y += size * spacing
    return y


def pill(d, text, y, fill, ink=(255, 255, 255)):
    f = sans(26, 700)
    w = d.textlength(text, font=f) + 60
    x = (W - w) / 2
    d.rounded_rectangle([x, y, x + w, y + 54], radius=27, fill=fill)
    d.text((W / 2 - d.textlength(text, font=f) / 2, y + 11), text, font=f, fill=ink)
    return y + 54


def footer(d, t, dark=False):
    f = sans(30, 600)
    txt = "jamienicolebooks.com"
    col = t["dark_ink"] if dark else t["accent"]
    d.text((W / 2 - d.textlength(txt, font=f) / 2, H - 78), txt, font=f, fill=col)


def stars(d, t, n=60, seed=7, area=(0, 0, W, H)):
    rnd = random.Random(seed)
    for _ in range(n):
        x, y = rnd.randint(area[0], area[2]), rnd.randint(area[1], area[3])
        r = rnd.choice([1, 1, 2, 2, 3])
        c = t["gold"] if rnd.random() < 0.35 else t["dark_ink"]
        d.ellipse([x - r, y - r, x + r, y + r], fill=c)


def place_art(canvas, img, box):
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    s = min(bw / img.width, bh / img.height)
    im = img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.LANCZOS)
    x = x0 + (bw - im.width) // 2
    y = y0 + (bh - im.height) // 2
    r = 22
    sh = Image.new("RGBA", (im.width + r * 4, im.height + r * 4), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle([r * 2, r * 2, r * 2 + im.width, r * 2 + im.height], fill=(20, 25, 40, 80))
    sh = sh.filter(ImageFilter.GaussianBlur(r))
    canvas.alpha_composite(sh, (x - r * 2, y - r * 2 + 12))
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, im.width, im.height], radius=18, fill=255)
    canvas.paste(im.convert("RGBA"), (x, y), mask)
    return y + im.height


def load_art(art_dir, key):
    for ext in (".jpg", ".png", ".webp"):
        p = os.path.join(art_dir, key + ext)
        if os.path.exists(p):
            return Image.open(p).convert("RGB")
    raise FileNotFoundError(f"missing art: {key}")


def render_art(p, t, art_dir):
    c = Image.new("RGBA", (W, H), t["bg"] + (255,))
    d = ImageDraw.Draw(c)
    d.rectangle([0, 0, W, 12], fill=t["gold"])
    y = pill(d, p["pill"], 56, t["accent"]) + 34
    f, lines, size = fit_text(d, p["headline"], lambda s: serif(s, 800), W - 130, 270, 86, 54)
    y = draw_lines(d, lines, f, size, y, t["ink"], 1.14)
    art_bottom = H - 210
    place_art(c, load_art(art_dir, p["art"]), (70, int(y) + 30, W - 70, art_bottom))
    sf = sans(32, 600)
    sub = wrap(d, p.get("sub", ""), sf, W - 140)
    draw_lines(d, sub[:2], sf, 32, art_bottom + 32, t["ink"], 1.25)
    footer(d, t)
    return c


def render_quote(p, t, art_dir):
    c = Image.new("RGBA", (W, H), t["dark_bg"] + (255,))
    d = ImageDraw.Draw(c)
    stars(d, t, 70, seed=sum(map(ord, p["id"])))
    d.text((W / 2 - 40, 250), "“", font=serif(200, 700), fill=t["gold"])
    f, lines, size = fit_text(d, p["quote"], lambda s: serif_i(s, 500), W - 160, 620, 92, 52, 1.22)
    block = len(lines) * size * 1.22
    y = 520 + (620 - block) / 2 - 40
    y = draw_lines(d, lines, f, size, y, t["dark_ink"], 1.22)
    d.line([W / 2 - 50, y + 40, W / 2 + 50, y + 40], fill=t["gold"], width=3)
    af = sans(34, 600)
    a = p.get("attribution", "")
    d.text((W / 2 - d.textlength(a, font=af) / 2, y + 70), a, font=af, fill=t["gold"])
    footer(d, t, dark=True)
    return c


def render_prompt(p, t, art_dir):
    c = Image.new("RGBA", (W, H), t["bg"] + (255,))
    d = ImageDraw.Draw(c)
    d.rounded_rectangle([60, 120, W - 60, H - 170], radius=36, fill=(255, 255, 255), outline=t["gold"], width=3)
    pill(d, "JOURNAL PROMPT", 180, t["accent"])
    f, lines, size = fit_text(d, p["prompt"], lambda s: serif(s, 600), W - 220, 760, 78, 46, 1.24)
    block = len(lines) * size * 1.24
    y = 300 + (820 - block) / 2
    draw_lines(d, lines, f, size, y, t["ink"], 1.24)
    nf = sans(30, 600)
    note = "5 free prompts · no signup · Reflection Room"
    d.text((W / 2 - d.textlength(note, font=nf) / 2, H - 260), note, font=nf, fill=t["accent"])
    footer(d, t)
    return c


def render_list(p, t, art_dir):
    c = Image.new("RGBA", (W, H), t["bg"] + (255,))
    d = ImageDraw.Draw(c)
    d.rectangle([0, 0, W, 12], fill=t["gold"])
    has_art = bool(p.get("art"))
    hf, hlines, hsize = fit_text(d, p["headline"], lambda s: serif(s, 800), W - 130, 300, 92 if not has_art else 84, 54)
    itf = sans(40 if has_art else 50, 600)
    gap = 26 if has_art else 40
    item_lines = [wrap(d, it, itf, W - 260) for it in p["items"]]
    items_h = sum(max(62, len(wl) * itf.size * 1.2) + gap for wl in item_lines)
    head_h = len(hlines) * hsize * 1.14
    if has_art:
        y = 90
    else:
        y = max(110, (H - 150 - (head_h + 70 + items_h)) / 2)
    y = draw_lines(d, hlines, hf, hsize, y, t["ink"], 1.14) + 36
    if not has_art:
        d.line([W / 2 - 60, y + 10, W / 2 + 60, y + 10], fill=t["gold"], width=4)
        y += 50
    else:
        y += 20
    for i, wl in enumerate(item_lines, 1):
        d.ellipse([90, y + 2, 146, y + 58], fill=t["accent"])
        n = str(i)
        nf = sans(32, 700)
        d.text((118 - d.textlength(n, font=nf) / 2, y + 9), n, font=nf, fill=(255, 255, 255))
        yy = y + 4
        for ln in wl:
            d.text((176, yy), ln, font=itf, fill=t["ink"])
            yy += itf.size * 1.2
        y = max(y + 62, yy) + gap
    if has_art:
        place_art(c, load_art(art_dir, p["art"]), (110, int(y) + 20, W - 110, H - 150))
    footer(d, t)
    return c


RENDER = {"art": render_art, "quote": render_quote, "prompt": render_prompt, "list": render_list}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--art-dir", default=os.path.join(ROOT, "art"))
    ap.add_argument("--out", default=os.path.join(ROOT, "pins"))
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    data = json.load(open(os.path.join(ROOT, "pins.json"), encoding="utf-8"))
    only = set(filter(None, a.only.split(",")))
    os.makedirs(a.out, exist_ok=True)
    for p in data["pins"]:
        if only and p["id"] not in only:
            continue
        t = THEMES[p["theme"]]
        img = RENDER[p["template"]](p, t, a.art_dir).convert("RGB")
        img.save(os.path.join(a.out, p["id"] + ".png"), optimize=True)
        print("built", p["id"])


if __name__ == "__main__":
    main()
