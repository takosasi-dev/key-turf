# KeyTurf の立体の絵を Blender で描き出す。共通の部品は同じフォルダの blendkit.py。
# 使い方: blender --background --factory-startup --python tools/art/render.py -- <出力フォルダ> [game|promo|all|名前,名前]
# 出る物(PNG・背景は透明)。このあと python tools/art/pack.py <出力フォルダ> が assets/art/ と docs/hero.png に置く。
#   land-<p>-33/13/31/11.png  陣地の板(外に出た辺だけ縁と丸み。1 マス = 24 px を 2 倍の 48 px)。pack.py が 4×4 の型 land-<p>.png にする。点・斜線の模様と光はコードが重ねる
#   head-1.png・head-2.png  頭の駒(P1 は丸い駒、P2 は四角い駒。白っぽく描き、色はコードが掛ける)。頭の 20 px の 1.6 倍を 2 倍の 64 px
#   deep.png      背景の奥の街区(高さの違う四角い区画。縦横に繰り返す。480 px = 20 マス)
#   promo-hero.png・promo-icon.png  README の見出しとアイコンの題材(blendkit の hero_scene)
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import blendkit as K  # noqa: E402

OUT = K.ARGS[0] if K.ARGS else "."
WHAT = K.ARGS[1] if len(K.ARGS) > 1 else "all"
os.makedirs(OUT, exist_ok=True)

# ui/kit.gd の色
C_LAND = ["#1f6f78", "#8a4b1f"]
C_TRAIL = ["#4fd1c5", "#ffa552"]
C_HEAD = ["#e6fffb", "#fff1e0"]
# 駒の材質の色: 描いた後の平均(盤の地の上)が C_LAND に近くなるよう、明るさを測って決めた値
C_TILE = ["#198792", "#aa5812"]


def lands():
    """陣地の板(tako-tower の壁と同じ作り)。3×3・1×3・3×1・1×1 の 4 枚を描き、pack.py が 4×4 の型に並べる。
    地は平らで模様が無いので、並べても継ぎ目が出ない。縁の照りと丸みは外に出た辺・角にだけ付く(1 マス = 48 px)。"""
    for p in (1, 2):
        for cols, rows in ((3, 3), (1, 3), (3, 1), (1, 1)):
            sc = K.reset(96)
            K.world(sc, "#b4b4b4", "#141414", 0.45)
            K.sun_light(3.0)
            K.sun_light(3.2, (-12, 0, 0), "#e8f4ff")  # 真上から: 上の縁を明るく
            m = K.material("tile", C_TILE[p - 1], rough=0.45, coat=0.4)
            K.rbox("slab", cols, rows, 1.0, 0.2, (cols / 2.0, 0, -rows / 2.0), m, seg=6)
            K.ortho_cam(sc, cols, (cols * 48, rows * 48), (cols / 2.0, -rows / 2.0))
            K.render(sc, f"{OUT}/land-{p}-{cols}{rows}.png")


def heads():
    for p in (1, 2):
        sc = K.reset(96)
        K.world(sc, "#dfe6ef", "#1a2230", 0.7)
        K.studio(0.6)
        m = K.material("head", "#f2f4f6", rough=0.25, coat=0.9)
        if p == 1:
            K.cyl("disc", 0.5, 0.35, (0, 0, 0), (90, 0, 0), m, verts=48, bevel=0.12)
        else:
            K.rbox("block", 1.0, 1.0, 0.5, 0.14, (0, 0, 0), m, seg=5)
        K.ortho_cam(sc, 1.6, (64, 64), (0, 0))
        K.render(sc, f"{OUT}/head-{p}.png")


# ---- 背景の奥の街区: 20×20 マス(1 マス = 0.24 単位)に高さの違う区画。区画は 1 周の中で決め、端は 9 か所に写す ----
def deep():
    n, c = 20, 0.24
    T = n * c
    sc = K.reset(64)
    K.world(sc, "#8a9ab8", "#0b1120", 0.5)
    K.sun_light(2.6, (35, 0, -25))
    K.rbox("ground", T * 1.6, T * 1.6, 0.2, 0.0, (T / 2.0, 0.3, -T / 2.0), K.material("ground", "#141c2c", rough=0.9))
    looks = [K.material(f"blk{i}", col, rough=0.6) for i, col in enumerate(("#2c3a56", "#34445f", "#263350"))]
    rnd = random.Random(17)
    blocks = []
    for _ in range(34):
        w, h = rnd.randint(1, 4), rnd.randint(1, 4)
        blocks.append((rnd.randrange(n), rnd.randrange(n), w, h, rnd.choice((0.06, 0.1, 0.16, 0.24)), rnd.randrange(3)))
    protos = {}
    for ox in (-T, 0.0, T):
        for oz in (-T, 0.0, T):
            for i, (x, z, w, h, d, look) in enumerate(blocks):
                key = (w, h, d, look)
                loc = (ox + (x + w / 2.0) * c, -d / 2.0, oz - (z + h / 2.0) * c)
                if key not in protos:
                    protos[key] = K.rbox(f"b{i}", w * c - 0.03, h * c - 0.03, d, 0.02, loc, looks[look], seg=2)
                    continue
                o = bpy.data.objects.new(f"b{i}_{ox}_{oz}", protos[key].data)
                o.location = loc
                bpy.context.collection.objects.link(o)
    K.ortho_cam(sc, T, (480, 480), (T / 2.0, -T / 2.0))
    K.render(sc, f"{OUT}/deep.png")


# ---- README の見出しとアイコン: 斜めから見た盤に、2 陣の駒の陣地と線と頭 ----
def promo():
    for kind in ("hero", "icon"):
        sc = K.hero_scene(kind, accent=C_TRAIL[0], tilt=34.0)
        board = K.material("board", "#18223a", rough=0.6)
        K.rbox("board", 3.4, 0.12, 2.4, 0.06, (0, 0, 0.06), board)
        lands = [K.material(f"l{p}", C_TILE[p], rough=0.45, coat=0.4) for p in (0, 1)]
        trails = [K.material(f"t{p}", C_TRAIL[p], emit=1.5) for p in (0, 1)]
        heads = [K.material(f"h{p}", C_HEAD[p], rough=0.25, coat=0.9) for p in (0, 1)]
        s = 0.2
        # 陣地は継ぎ目の無い板(ゲームと同じ)。[x0, y0, 幅, 高さ](マス)を重ねて形を作る
        for p, rects in enumerate((((-8, -5, 6, 6), (-5, -1, 4, 5)), ((2, 0, 6, 5), (4, -4, 4, 5)))):  # 重ねて継ぎ目を出さない
            for k, (x0, y0, w, h) in enumerate(rects):
                K.rbox(f"land{p}_{k}", w * s, 0.08, h * s, 0.03, ((x0 + w / 2.0) * s, (y0 + h / 2.0) * s, 0.16 + 0.002 * k), lands[p], seg=3)
        # P1 の線(陣地から出て回り込む)と頭、P2 の線と頭
        def trail(name, pts, mat):  # 2 点ずつのまっすぐな管(盤のマスに沿って折れる)
            for k in range(len(pts) - 1):
                K.tube(f"{name}_{k}", pts[k:k + 2], [0.035, 0.035], mat, res=2)
                K.ball(f"{name}_j{k}", 0.035, pts[k + 1], (1, 1, 1), mat, seg=12)
        trail("t0", [(-0.5, -0.3, 0.17), (-0.1, -0.3, 0.17), (-0.1, -1.0, 0.17), (-0.9, -1.0, 0.17)], trails[0])
        K.cyl("h0", 0.12, 0.08, (-0.9, -1.0, 0.22), (0, 0, 0), heads[0], verts=32, bevel=0.03)
        trail("t1", [(0.5, 0.1, 0.17), (0.3, 0.1, 0.17), (0.3, 0.7, 0.17)], trails[1])
        K.rbox("h1", 0.22, 0.22, 0.1, 0.03, (0.3, 0.75, 0.24), heads[1], seg=3)
        root = bpy.data.objects.new("root", None)  # 決まった構図の大きさ(幅 3 単位ほど)に縮める
        bpy.context.collection.objects.link(root)
        for o in bpy.data.objects:
            if o.type in ("MESH", "CURVE") and o.name != "catcher":
                o.parent = root
        root.scale = (0.78,) * 3 if kind == "hero" else (1.0,) * 3
        root.location = (0.35, 0, 0) if kind == "hero" else (0, 0, 0)
        for li in bpy.data.lights:
            li.energy *= 0.6
        K.render(sc, f"{OUT}/promo-{kind}.png")


JOBS = {"lands": lands, "heads": heads, "deep": deep, "promo": promo}
GROUPS = {"game": ["lands", "heads", "deep"], "promo": ["promo"], "all": list(JOBS)}
for job in GROUPS.get(WHAT, WHAT.split(",")):  # 1 つだけ描き直す時は lands・heads のように名前を並べる
    JOBS[job]()
