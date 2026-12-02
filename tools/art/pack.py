# tools/art/render.py が描き出した PNG を assets/art/ に置き、README の見出し(docs/hero.png)とアイコン(assets/art/icon.png)を組む。
# 使い方: python tools/art/pack.py <render.py の出力フォルダ>
#   land-1・land-2 → 4×4 の型(1 区画 48 px)。横は 左の縁・中・右の縁・両方の縁、縦は 上・中・下・上下(board.gd が外に出た辺で選ぶ)
#   head-1・head-2 → そのまま
#   deep.png → RGB にして(縦横に繰り返す背景の奥の街区)
#   見出しとアイコンは promo-hero・promo-icon(透明の背景に影)へ、卓の色と奥の街区と題字を敷く。題字は Lilita One(assets/fonts/)、日本語は tools/font_src/ の Noto Sans JP
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
SRC = Path(sys.argv[1])
OUT = ROOT / "assets" / "art"
OUT.mkdir(parents=True, exist_ok=True)
BG = (18, 26, 42)
PAPER = (243, 234, 216)
DIM = (154, 166, 191)
TRAIL = [(79, 209, 197), (255, 165, 82)]


def load(name):
    return Image.open(SRC / f"{name}.png").convert("RGBA")


def save(im, name):
    im.save(OUT / f"{name}.png", optimize=True)
    print(name, im.size, (OUT / f"{name}.png").stat().st_size)


def main():
    cell = 48
    for p in (1, 2):
        atlas = Image.new("RGBA", (cell * 4, cell * 4))
        atlas.paste(load(f"land-{p}-33"), (0, 0))
        atlas.paste(load(f"land-{p}-13"), (cell * 3, 0))
        atlas.paste(load(f"land-{p}-31"), (0, cell * 3))
        atlas.paste(load(f"land-{p}-11"), (cell * 3, cell * 3))
        save(atlas, f"land-{p}")
    for n in ("head-1", "head-2"):
        save(load(n), n)
    save(load("deep").convert("RGB"), "deep")
    if (SRC / "promo-hero.png").exists():
        promo()
    return 0


def font(path, size, weight=None):
    f = ImageFont.truetype(str(path), size)
    if weight:
        try:
            f.set_variation_by_axes([weight])
        except OSError:
            pass
    return f


def plate(w, h, center):
    deep = Image.open(OUT / "deep.png").convert("RGB")
    tile = Image.new("RGB", (w, h))
    for y in range(0, h, deep.height):
        for x in range(0, w, deep.width):
            tile.paste(deep, (x, y))
    base = Image.blend(Image.new("RGB", (w, h), BG), tile, 0.3)
    glow = Image.new("L", (w, h), 0)
    r = int(min(w, h) * 0.45)
    cx, cy = int(w * center[0]), int(h * center[1])
    ImageDraw.Draw(glow).ellipse((cx - r, cy - r, cx + r, cy + r), fill=55)
    glow = glow.filter(ImageFilter.GaussianBlur(r * 0.5))
    return Image.composite(Image.new("RGB", (w, h), TRAIL[0]), base, glow).convert("RGBA")


def promo():
    w, h = 1280, 640
    bg = plate(w, h, (0.68, 0.55))
    shade = Image.linear_gradient("L").rotate(90).resize((w, h)).point(lambda v: int(max(0, v - 70) * 0.8))
    bg = Image.composite(Image.new("RGBA", (w, h), (*BG, 255)), bg, shade)
    bg.alpha_composite(load("promo-hero"))
    d = ImageDraw.Draw(bg)
    big = font(ROOT / "assets" / "fonts" / "LilitaOne-Regular.ttf", 140)
    edge = (11, 17, 32)
    d.text((70, 120), "Key", font=big, fill=TRAIL[0], stroke_width=8, stroke_fill=edge)
    d.text((70 + d.textlength("Key ", font=big), 120), "Turf", font=big, fill=TRAIL[1], stroke_width=8, stroke_fill=edge)
    jp = ROOT / "tools" / "font_src" / "NotoSansJP.ttf"
    d.text((76, 320), "外に線を引いて戻ると、", font=font(jp, 40, 700), fill=PAPER)
    d.text((76, 374), "囲んだ所が自分の色", font=font(jp, 40, 700), fill=PAPER)
    d.text((78, 446), "1 つのキーボードを 2 人で分ける陣取り", font=font(jp, 26, 500), fill=DIM)
    (ROOT / "docs").mkdir(exist_ok=True)
    bg.convert("RGB").save(ROOT / "docs" / "hero.png", optimize=True)
    print("hero", (ROOT / "docs" / "hero.png").stat().st_size)
    n = 1024
    ic = plate(n, n, (0.5, 0.5))
    ic.alpha_composite(load("promo-icon").resize((n, n), Image.LANCZOS))
    mask = Image.new("L", (n, n), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, n - 1, n - 1), radius=int(n * 0.19), fill=255)
    icon = Image.new("RGBA", (n, n))
    icon.paste(ic, (0, 0), mask)
    icon.resize((256, 256), Image.LANCZOS).save(OUT / "icon.png", optimize=True)
    print("icon", (OUT / "icon.png").stat().st_size)


if __name__ == "__main__":
    sys.exit(main())
