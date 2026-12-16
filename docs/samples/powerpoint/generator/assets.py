"""Generate brand assets (dark backgrounds + geometric logo mark) for the
SecMatrix sample PPTX template. Pillow only. Output: /work/out/assets/."""
import math, os, random
from PIL import Image, ImageDraw, ImageFilter

random.seed(2026)
OUT = "/work/out/assets"
os.makedirs(OUT, exist_ok=True)

W, H = 2000, 1125  # 16:9

# Palette
INK_TOP = (7, 15, 33)      # 070F21
INK_BOT = (14, 31, 58)     # 0E1F3A
TEAL = (23, 195, 178)      # 17C3B2
TEAL_DIM = (23, 195, 178)
AMBER = (242, 184, 75)
WHITE = (255, 255, 255)


def hexpanel(cx, cy, r):
    return [(cx + r * math.cos(math.radians(60 * k - 30)),
             cy + r * math.sin(math.radians(60 * k - 30))) for k in range(6)]


def vgrad(top, bot):
    img = Image.new("RGB", (W, H), top)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        # ease
        t = t * t * (3 - 2 * t)
        c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    return img


def glow(img, cx, cy, radius, color, strength):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse([cx - radius, cy - radius, cx + radius, cy + radius],
              fill=color + (strength,))
    layer = layer.filter(ImageFilter.GaussianBlur(radius // 2))
    img.paste(Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB"), (0, 0))
    return img


def node_mesh(img, alpha=22, nodes=26):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    pts = [(random.uniform(0, W), random.uniform(0, H)) for _ in range(nodes)]
    for i, p in enumerate(pts):
        for q in pts[i + 1:]:
            dist = math.hypot(p[0] - q[0], p[1] - q[1])
            if dist < 360:
                a = int(alpha * (1 - dist / 360))
                d.line([p, q], fill=TEAL + (a,), width=1)
    for p in pts:
        d.ellipse([p[0] - 3, p[1] - 3, p[0] + 3, p[1] + 3], fill=TEAL + (alpha + 24,))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def big_hex(img, cx, cy, r, color, alpha=30, width=3):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.polygon(hexpanel(cx, cy, r), outline=color + (alpha,), width=width)
    d.polygon(hexpanel(cx, cy, r * 0.62), outline=color + (alpha - 8,), width=width)
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def reticle(img, color=TEAL, alpha=150, pad=70, arm=120, width=5):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    c = color + (alpha,)
    corners = [(pad, pad, 1, 1), (W - pad, pad, -1, 1),
               (pad, H - pad, 1, -1), (W - pad, H - pad, -1, -1)]
    for x, y, sx, sy in corners:
        d.line([(x, y), (x + sx * arm, y)], fill=c, width=width)
        d.line([(x, y), (x, y + sy * arm)], fill=c, width=width)
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def make_cover():
    img = vgrad(INK_TOP, INK_BOT)
    img = glow(img, int(W * 0.82), int(H * 0.80), 560, TEAL, 46)
    img = glow(img, int(W * 0.10), int(H * 0.08), 420, (40, 90, 160), 40)
    img = node_mesh(img, alpha=20, nodes=28)
    img = big_hex(img, int(W * 0.86), int(H * 0.30), 430, TEAL, alpha=34, width=3)
    img = reticle(img, alpha=130)
    img.save(f"{OUT}/bg_cover.png")


def make_divider():
    img = vgrad((9, 19, 40), (16, 37, 68))
    img = glow(img, int(W * 0.18), int(H * 0.78), 520, TEAL, 40)
    img = node_mesh(img, alpha=16, nodes=20)
    img = big_hex(img, int(W * 0.14), int(H * 0.30), 360, TEAL, alpha=28, width=3)
    img = reticle(img, alpha=90, arm=90)
    img.save(f"{OUT}/bg_divider.png")


def make_end():
    img = vgrad(INK_TOP, (12, 26, 50))
    img = glow(img, int(W * 0.5), int(H * 0.95), 700, TEAL, 36)
    img = node_mesh(img, alpha=16, nodes=22)
    img = big_hex(img, int(W * 0.5), int(H * 0.42), 400, TEAL, alpha=22, width=3)
    img = reticle(img, alpha=80)
    img.save(f"{OUT}/bg_end.png")


def make_logo(color, fname, dot=AMBER):
    S = 600
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = cy = S / 2
    r = S * 0.40
    d.polygon(hexpanel(cx, cy, r), outline=color, width=22)
    d.polygon(hexpanel(cx, cy, r * 0.60), outline=color, width=14)
    # central node + spokes
    d.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=dot)
    for k in range(6):
        ang = math.radians(60 * k - 30)
        x2 = cx + r * 0.60 * math.cos(ang)
        y2 = cy + r * 0.60 * math.sin(ang)
        d.line([(cx, cy), (x2, y2)], fill=color + (120,), width=6)
        d.ellipse([x2 - 12, y2 - 12, x2 + 12, y2 + 12], fill=color)
    img.save(f"{OUT}/{fname}")


make_cover()
make_divider()
make_end()
make_logo(TEAL, "logo_teal.png")
make_logo((255, 255, 255), "logo_white.png")
print("assets written to", OUT, os.listdir(OUT))
