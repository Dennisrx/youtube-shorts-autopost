# "O Vulto do Viaduto" — cenários, personagens e render (motor do kit, arte nova)
import sys, os, math, random, subprocess, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from gfx import W, H, OW, OH, lerp, clamp, ease, vgrad, noise_tex, OUT
from story import SCENES, FLASH, TAIL

FPS = 30
FONT = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
F_N = ImageFont.truetype(FONT, 62); F_B = ImageFont.truetype(FONT, 96); F_S = ImageFont.truetype(FONT, 40)
PURPLE = (128, 56, 240)

# paleta: noite verde-doentia + sódio âmbar
SKIN = (146, 98, 70); HAIR = (20, 16, 16); JACK = (112, 44, 52); JACK_D = (84, 30, 38)
JEANS = (46, 58, 88); SHOE = (26, 26, 30); BAG = (36, 42, 38); STRIPE = (190, 196, 170)
CAPE = (12, 16, 14); SMOKE = (44, 54, 48)
LAMP = (255, 176, 80)


# ---------------- timeline ----------------
def build_timeline():
    al = json.load(open("align.json")); byid = {a["id"]: a for a in al["scenes"]}
    out = [dict(id="s00", text="", big=set(), t0=0.0, dur=FLASH, words=[])]
    t = FLASH
    for i, s in enumerate(SCENES):
        a = byid[s["id"]]
        if i + 1 < len(SCENES):
            end = (a["end"] + byid[SCENES[i + 1]["id"]]["start"]) / 2 + 0.1
        else:
            end = a["end"] + TAIL
        out.append(dict(s, t0=t, dur=end - t, words=[tuple(w) for w in a["words"]]))
        t = end
    return out, t


TL, TOTAL = build_timeline()


def wt(sc, key, which="start", nth=0):
    k = key.strip(".,:…?")
    hits = [w for w in sc["words"] if w[0].strip(".,:…?").startswith(k)]
    w = hits[nth]
    return (w[1] if which == "start" else w[2]) - sc["t0"]


def key(lt, pts):
    if lt <= pts[0][0]: return pts[0][1]
    for (ta, a), (tb, b) in zip(pts, pts[1:]):
        if lt <= tb:
            u = ease((lt - ta) / max(1e-6, tb - ta))
            return tuple(lerp(p, q, u) for p, q in zip(a, b))
    return pts[-1][1]


# ---------------- cenários ----------------
RAIL_Y = 1372; WALK_Y = 1545


def glow(de, x, y, r, col, k=1.0):
    lay = Image.new("RGB", (W, H)); d = ImageDraw.Draw(lay)
    d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(int(c * k) for c in col))
    return lay.filter(ImageFilter.GaussianBlur(r * 0.45))


def add(a, b):
    return Image.fromarray(np.clip(np.asarray(a, np.int16) + np.asarray(b, np.int16), 0, 255).astype(np.uint8))


def skyline(d, de, rng, ybase, hmin, hmax, col, win_p=0.12, wcol=((200, 170, 100), (150, 190, 140))):
    x = -40
    while x < W + 40:
        w = rng.randint(70, 170); h = rng.randint(hmin, hmax)
        d.rectangle([x, ybase - h, x + w, ybase], fill=col)
        for wy in range(ybase - h + 16, ybase - 10, 26):
            for wx in range(x + 10, x + w - 12, 22):
                if rng.random() < win_p:
                    c = rng.choice(wcol); de.rectangle([wx, wy, wx + 9, wy + 12], fill=tuple(int(v * rng.uniform(0.35, 0.8)) for v in c))
        if h > hmax * 0.85 and rng.random() < 0.6:
            de.ellipse([x + w / 2 - 6, ybase - h - 14, x + w / 2 + 6, ybase - h - 2], fill=(230, 40, 40))
        x += w + rng.randint(-10, 20)


def bg_side():
    rng = random.Random(11)
    img = vgrad(W, H, (5, 12, 12), (30, 46, 38)); d = ImageDraw.Draw(img)
    em = Image.new("RGB", (W, H)); de = ImageDraw.Draw(em)
    em = add(em, glow(de, 675, 1180, 900, (40, 60, 34)))  # céu poluído
    de = ImageDraw.Draw(em)
    skyline(d, de, rng, 1200, 180, 520, (20, 28, 26))
    skyline(d, de, rng, 1260, 80, 260, (14, 20, 18), win_p=0.18)
    # avenida lá embaixo (vazia)
    d.rectangle([0, 1700, W, H], fill=(14, 17, 16))
    for i, y in enumerate((1880, 2040, 2210)):
        for x in range(-40, W, 150):
            d.rectangle([x, y, x + 80, y + 9], fill=(120, 116, 90))
    d.rectangle([0, 2330, W, H], fill=(36, 38, 34))
    # placa verde da avenida
    d.rectangle([860, 1800, 875, 2330], fill=(50, 54, 50))
    d.rectangle([700, 1790, 1250, 1900], fill=(20, 92, 52), outline=(220, 225, 215), width=5)
    d.text((975, 1845), "AV. ÁGUAS ESPRAIADAS", font=ImageFont.truetype(FONT, 38), fill=(232, 236, 226), anchor="mm")
    for x in (150, 1180):  # pilares
        d.rectangle([x - 45, 1700, x + 45, 2330], fill=(48, 52, 46))
        d.rectangle([x - 45, 1700, x - 25, 2330], fill=(62, 66, 58))
    # postes da avenida (poças de luz)
    for x in (480, 1000):
        em = add(em, glow(de, x, 2150, 260, (110, 70, 30)))
    de = ImageDraw.Draw(em)
    # tabuleiro do viaduto
    from gfx import fill_grad
    fill_grad(img, [(0, WALK_Y), (W, WALK_Y), (W, 1720), (0, 1720)], (92, 96, 84), (44, 46, 40))
    d.rectangle([0, WALK_Y - 14, W, WALK_Y + 4], fill=(110, 112, 100))
    d.rectangle([0, 1720, W, 1760], fill=(26, 28, 26))
    d.text((675, 1640), "VD. VER. JOSÉ DINIZ", font=ImageFont.truetype(FONT, 46), fill=(150, 152, 138), anchor="mm")
    for x in range(30, W, 120):
        d.line([(x, 1680), (x + 6, 1718)], fill=(58, 62, 54), width=3)  # escorrido
    # postes do viaduto
    for x, fl in ((230, 1), (1130, 1)):
        d.rectangle([x - 9, 900, x + 9, WALK_Y - 10], fill=(52, 56, 52))
        d.line([(x, 905), (x + 70 * (1 if x < 600 else -1), 890)], fill=(52, 56, 52), width=12)
        hx = x + 80 * (1 if x < 600 else -1)
        d.rounded_rectangle([hx - 40, 878, hx + 40, 904], radius=8, fill=(60, 62, 58))
        de.ellipse([hx - 30, 896, hx + 30, 914], fill=LAMP)
    img = noise_tex(img, 5, 3)
    return img, em


def lamp_glow_side():
    lay = Image.new("RGB", (W, H))
    for hx in (310, 1050):
        lay = add(lay, glow(None, hx, 1000, 420, (150, 96, 40)))
        lay = add(lay, glow(None, hx, WALK_Y - 40, 300, (90, 60, 26)))
    return lay


def railing_layer():
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for x in range(10, W, 64):
        d.rectangle([x, RAIL_Y + 10, x + 10, WALK_Y], fill=(70, 76, 68, 255))
    d.rectangle([0, RAIL_Y, W, RAIL_Y + 20], fill=(96, 102, 92, 255))
    d.rectangle([0, RAIL_Y, W, RAIL_Y + 5], fill=(140, 146, 130, 255))
    d.rectangle([0, 1470, W, 1478], fill=(80, 86, 76, 255))
    return lay


VP = (675, 1180)


def bg_persp():
    rng = random.Random(5)
    img = vgrad(W, H, (5, 12, 12), (30, 46, 38)); d = ImageDraw.Draw(img)
    em = Image.new("RGB", (W, H)); de = ImageDraw.Draw(em)
    em = add(em, glow(de, 675, 1160, 800, (40, 60, 34))); de = ImageDraw.Draw(em)
    skyline(d, de, rng, VP[1], 150, 560, (20, 28, 26))
    # pista à esquerda (vazia), calçada ao centro, mureta à direita
    d.polygon([(-900, H), (380, H), (VP[0] - 10, VP[1]), (VP[0] - 30, VP[1])], fill=(20, 22, 22))
    for k in range(14):
        u0 = (k / 14) ** 2; u1 = ((k + 0.5) / 14) ** 2
        def lp(u): return (lerp(VP[0] - 22, -250, u), lerp(VP[1], H, u))
        a, b = lp(u0), lp(u1); d.line([a, b], fill=(130, 124, 96), width=max(2, int(16 * u1)))
    from gfx import fill_grad
    fill_grad(img, [(380, H), (1350, H), (VP[0] + 40, VP[1]), (VP[0] - 10, VP[1])], (88, 92, 80), (50, 54, 48))
    d.line([(380, H), (VP[0] - 10, VP[1])], fill=(120, 122, 108), width=10)
    for k in range(1, 18):  # juntas da calçada
        u = (k / 18) ** 2; y = lerp(VP[1], H, u)
        xl = lerp(VP[0] - 10, 380, u); xr = lerp(VP[0] + 40, 1350, u)
        d.line([(xl, y), (xr, y)], fill=(62, 66, 58), width=max(1, int(4 * u)))
    # parapeito/grade à direita, em perspectiva
    def rp(u, h):  # u profundidade (0 longe, 1 perto); h altura 0..1
        x = lerp(VP[0] + 40, 1500, u); y = lerp(VP[1], H + 260, u)
        return (x, y - h * lerp(10, 900, u))
    for k in range(40):
        u = (k / 40) ** 1.8
        a, b = rp(u, 0), rp(u, 1); d.line([a, b], fill=(70, 76, 68), width=max(1, int(18 * u)))
    pts = [rp((k / 40) ** 1.8, 1) for k in range(41)]
    d.line(pts, fill=(120, 126, 112), width=24); d.line(pts, fill=(150, 156, 138), width=8)
    # postes recuando
    for u in (0.08, 0.2, 0.42, 0.8):
        bx, by = rp(u, 0); tx, ty = rp(u, 2.8)
        wpx = max(3, int(22 * u)); d.line([(bx - 30 * u, by), (tx - 30 * u, ty)], fill=(52, 56, 52), width=wpx)
        hx, hy = tx - 140 * u - 30 * u, ty + 10 * u
        d.line([(tx - 30 * u, ty), (hx, hy)], fill=(52, 56, 52), width=max(2, int(14 * u)))
        de.ellipse([hx - 40 * u, hy - 4, hx + 40 * u, hy + 22 * u], fill=LAMP)
        em = add(em, glow(de, hx, hy + 60 * u, 120 + 420 * u, (140, 90, 40), 0.9)); de = ImageDraw.Draw(em)
        em = add(em, glow(de, hx - 60 * u, by - 20, 80 + 300 * u, (70, 48, 22), 0.9)); de = ImageDraw.Draw(em)
    return noise_tex(img, 5, 4), em


def persp_pos(u):
    """posição dos pés de quem anda pelo centro da calçada, u 0 longe → 1 perto; escala"""
    y = lerp(VP[1], H, u ** 1); x = lerp(VP[0] + 15, 860, u)
    return x, y, lerp(0.04, 1.6, u)


def bg_city():
    rng = random.Random(21)
    img = vgrad(W, H, (4, 10, 12), (26, 42, 36)); d = ImageDraw.Draw(img)
    em = Image.new("RGB", (W, H)); de = ImageDraw.Draw(em)
    em = add(em, glow(de, 675, 1500, 1000, (50, 70, 36))); de = ImageDraw.Draw(em)
    skyline(d, de, rng, 1500, 300, 1100, (18, 26, 24), win_p=0.16)
    skyline(d, de, rng, 1650, 150, 500, (12, 18, 16), win_p=0.2)
    # viaduto cruzando
    d.polygon([(0, 1720), (W, 1600), (W, 1660), (0, 1790)], fill=(54, 58, 52))
    for x in range(0, W, 26):
        y = lerp(1720, 1600, x / W); d.line([(x, y - 40), (x, y)], fill=(60, 66, 58), width=3)
    for x in range(80, W, 260):
        y = lerp(1720, 1600, x / W)
        de.ellipse([x - 8, y - 120, x + 8, y - 108], fill=LAMP); d.line([(x, y - 112), (x, y)], fill=(44, 48, 44), width=4)
        em = add(em, glow(de, x, y - 100, 90, (120, 80, 30))); de = ImageDraw.Draw(em)
    for x in range(100, W, 300):
        y = lerp(1720, 1600, x / W); d.rectangle([x - 20, y + 50, x + 20, H], fill=(30, 34, 30))
    d.rectangle([0, 2050, W, H], fill=(12, 14, 14))
    return noise_tex(img, 5, 6), em


def bg_street():
    rng = random.Random(31)
    img = vgrad(W, H, (6, 12, 14), (28, 42, 36)); d = ImageDraw.Draw(img)
    em = Image.new("RGB", (W, H)); de = ImageDraw.Draw(em)
    em = add(em, glow(de, 675, 1000, 700, (40, 56, 32))); de = ImageDraw.Draw(em)
    skyline(d, de, rng, 1000, 120, 420, (18, 26, 24))
    # viaduto distante
    d.rectangle([0, 900, W, 960], fill=(50, 54, 48)); d.rectangle([0, 880, W, 886], fill=(90, 96, 84))
    for x in range(0, W, 18): d.line([(x, 886), (x, 900)], fill=(70, 76, 68), width=2)
    for x in range(140, W, 300):
        d.rectangle([x - 14, 960, x + 14, 1300], fill=(40, 44, 40))
        de.ellipse([x - 6, 812, x + 6, 822], fill=LAMP); d.line([(x, 820), (x, 880)], fill=(44, 48, 44), width=3)
    # muros e casas
    d.rectangle([0, 1250, W, 1820], fill=(60, 58, 54))
    for x0 in range(-50, W, 330):
        d.polygon([(x0, 1250), (x0 + 150, 1130), (x0 + 300, 1250)], fill=(52, 40, 38))
        d.rectangle([x0 + 20, 1250, x0 + 280, 1700], fill=(78, 82, 72))
        d.rectangle([x0 + 70, 1340, x0 + 150, 1440], fill=(26, 30, 30))
        if rng.random() < 0.5: de.rectangle([x0 + 74, 1344, x0 + 146, 1436], fill=(70, 56, 26))
        d.rectangle([x0 + 180, 1460, x0 + 250, 1700], fill=(44, 36, 32))
    d.rectangle([0, 1640, W, 1700], fill=(70, 70, 64))
    for x in range(0, W, 46): d.rectangle([x, 1580, x + 8, 1640], fill=(50, 50, 46))
    d.rectangle([0, 1800, W, H], fill=(70, 72, 66)); d.rectangle([0, 1800, W, 1820], fill=(110, 110, 100))
    d.rectangle([0, 2150, W, H], fill=(22, 24, 24))
    d.rectangle([1150, 1100, 1166, 1810], fill=(48, 50, 48)); d.line([(1158, 1110), (1060, 1100)], fill=(48, 50, 48), width=10)
    de.ellipse([1030, 1094, 1090, 1112], fill=LAMP)
    em = add(em, glow(de, 1060, 1300, 420, (130, 86, 36))); em = add(em, glow(de, 1060, 1800, 300, (90, 60, 26)))
    return noise_tex(img, 5, 7), em


# ---------------- personagens ----------------
def limb(d, p0, p1, w, fill, ow=3):
    d.line([p0, p1], fill=OUT, width=int(w + 2 * ow))
    for p in (p0, p1):
        r = (w + 2 * ow) / 2; d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=OUT)
    d.line([p0, p1], fill=fill, width=int(w))
    for p in (p0, p1):
        r = w / 2; d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=fill)


def augusto_side(d, x, yf, s=1.0, f=1, phase=0.0, run=0.0, stop=0.0, shadow=True):
    """Augusto de perfil (f=1 olha à direita). phase em ciclos; run 0..1; stop 0..1 = recuo assustado"""
    ow = max(2, int(3 * s))
    A = lerp(0.42, 0.95, run) * (1 - stop)
    lean = lerp(0.04, 0.22, run) * f - 0.12 * stop * f
    hip = (x, yf - 270 * s - abs(math.sin(phase * 2 * math.pi)) * 10 * s * (1 + run))
    if shadow: d.ellipse([x - 70 * s, yf - 10 * s, x + 70 * s, yf + 10 * s], fill=(10, 12, 12))
    ph = phase * 2 * math.pi

    def leg(sg, col):
        a = math.sin(ph + (0 if sg > 0 else math.pi)) * A
        knee = (hip[0] + math.sin(a) * 135 * s * f, hip[1] + math.cos(a) * 135 * s)
        b = a - (0.2 + max(0, -math.sin(ph + (0 if sg > 0 else math.pi))) * (0.9 + run * 0.6))
        foot = (knee[0] + math.sin(b) * 135 * s * f, min(yf - 8 * s, knee[1] + math.cos(b) * 135 * s))
        limb(d, hip, knee, 40 * s, col, ow); limb(d, knee, foot, 36 * s, col, ow)
        d.rounded_rectangle([foot[0] - 18 * s + 8 * s * f, foot[1] - 8 * s, foot[0] + 30 * s * f if f > 0 else foot[0] + 18 * s, foot[1] + 14 * s] if f > 0 else
                            [foot[0] - 30 * s, foot[1] - 8 * s, foot[0] + 10 * s, foot[1] + 14 * s], radius=int(6 * s), fill=SHOE, outline=OUT, width=ow)
    leg(-1, (36, 46, 72));
    sh = (hip[0] + math.sin(lean) * 230 * s, hip[1] - math.cos(lean) * 230 * s)

    def arm(sg, col):
        a = -math.sin(ph + (0 if sg > 0 else math.pi)) * A * 1.1 + (0.5 * stop)
        el = (sh[0] + math.sin(a) * 110 * s * f, sh[1] + math.cos(a) * 110 * s)
        b = a + (0.3 + run * 1.2) + 1.2 * stop
        hd = (el[0] + math.sin(b) * 100 * s * f, el[1] + math.cos(b) * 100 * s * (1 - 2.2 * stop))
        limb(d, sh, el, 34 * s, col, ow); limb(d, el, hd, 30 * s, col, ow)
        d.ellipse([hd[0] - 15 * s, hd[1] - 15 * s, hd[0] + 15 * s, hd[1] + 15 * s], fill=SKIN, outline=OUT, width=ow)
    arm(-1, JACK_D)
    # mochila
    bx = sh[0] - 70 * s * f
    d.rounded_rectangle([min(bx, bx + 60 * s * f) - 10 * s, sh[1] + 10 * s, max(bx, bx + 60 * s * f) + 10 * s, sh[1] + 170 * s], radius=int(18 * s), fill=BAG, outline=OUT, width=ow)
    # tronco
    tp = [(sh[0] - 46 * s, sh[1] - 6 * s), (sh[0] + 46 * s, sh[1] - 6 * s), (hip[0] + 44 * s, hip[1] + 20 * s), (hip[0] - 44 * s, hip[1] + 20 * s)]
    d.polygon(tp, fill=JACK, outline=OUT, width=ow)
    d.line([(sh[0] + 10 * s * f, sh[1] + 40 * s), (hip[0] + 10 * s * f, hip[1])], fill=STRIPE, width=max(2, int(7 * s)))
    leg(1, JEANS); arm(1, JACK)
    # cabeça
    hc = (sh[0] + 10 * s * f, sh[1] - 62 * s)
    d.rectangle([hc[0] - 12 * s, hc[1] + 20 * s, hc[0] + 12 * s, sh[1]], fill=SKIN)
    r = 44 * s
    d.ellipse([hc[0] - r, hc[1] - r, hc[0] + r, hc[1] + r], fill=SKIN, outline=OUT, width=ow)
    d.pieslice([hc[0] - r, hc[1] - r - 4 * s, hc[0] + r, hc[1] + r * 0.6], 180 if f > 0 else 180, 360, fill=HAIR)
    d.ellipse([hc[0] - r * 1.0 - (10 * s if f > 0 else -r * 1.2), hc[1] - r * 0.6, hc[0] - r * 0.2 + (0 if f > 0 else r * 1.4), hc[1] + r * 0.3], fill=HAIR) if False else None
    nx = hc[0] + r * 0.95 * f
    d.polygon([(nx, hc[1] - 4 * s), (nx + 12 * s * f, hc[1] + 12 * s), (nx, hc[1] + 16 * s)], fill=SKIN, outline=OUT)
    ex = hc[0] + r * 0.45 * f
    if stop > 0.3:
        d.ellipse([ex - 8 * s, hc[1] - 9 * s, ex + 8 * s, hc[1] + 9 * s], fill=(240, 240, 236), outline=OUT, width=max(1, ow - 1))
        d.ellipse([ex - 3 * s + 3 * s * f, hc[1] - 3 * s, ex + 3 * s + 3 * s * f, hc[1] + 3 * s], fill=OUT)
    else:
        d.ellipse([ex - 4 * s, hc[1] - 6 * s, ex + 4 * s, hc[1] + 6 * s], fill=OUT)
    d.line([(ex - 8 * s, hc[1] - 16 * s), (ex + 10 * s * f, hc[1] - 18 * s)], fill=HAIR, width=max(2, int(4 * s)))
    return dict(head=hc)


def augusto_front(d, x, yb, s=1.0, look=(0, 0), eyes="wide", mouth="flat", breath=0.0, back=False):
    """busto de frente (ou costas) para closes. yb = base do busto"""
    ow = max(2, int(3 * s))
    d.rounded_rectangle([x - 190 * s, yb - 330 * s, x + 190 * s, yb + 60 * s], radius=int(80 * s), fill=JACK, outline=OUT, width=ow)
    if not back:
        d.polygon([(x - 60 * s, yb - 330 * s), (x + 60 * s, yb - 330 * s), (x, yb - 220 * s)], fill=(200, 196, 180), outline=OUT)
        d.line([(x, yb - 220 * s), (x, yb + 60 * s)], fill=OUT, width=ow)
        for sg in (-1, 1): d.rectangle([x + sg * 120 * s - 12 * s, yb - 300 * s, x + sg * 120 * s + 12 * s, yb + 60 * s], fill=STRIPE)
    else:
        for sg in (-1, 1): d.rounded_rectangle([x + sg * 120 * s - 22 * s, yb - 330 * s, x + sg * 120 * s + 22 * s, yb + 60 * s], radius=int(10 * s), fill=BAG)
    hy = yb - 330 * s - 120 * s + breath * 6 * s; r = 118 * s
    d.rectangle([x - 40 * s, hy + 60 * s, x + 40 * s, yb - 320 * s], fill=SKIN, outline=OUT, width=ow)
    d.ellipse([x - r * 0.95, hy - r, x + r * 0.95, hy + r * 1.05], fill=SKIN, outline=OUT, width=ow)
    if back:
        d.ellipse([x - r * 0.97, hy - r * 1.04, x + r * 0.97, hy + r * 0.85], fill=HAIR)
        return dict(head=(x, hy))
    d.chord([x - r * 0.97, hy - r * 1.06, x + r * 0.97, hy + r * 0.2], 180, 360, fill=HAIR)
    for sg in (-1, 1):
        d.ellipse([x + sg * r * 0.95 - 16 * s, hy - 10 * s, x + sg * r * 0.95 + 16 * s, hy + 40 * s], fill=SKIN, outline=OUT, width=ow)
    lx, ly = look
    for sg in (-1, 1):
        ex = x + sg * 44 * s; ey = hy + 10 * s
        if eyes == "wide":
            d.ellipse([ex - 22 * s, ey - 20 * s, ex + 22 * s, ey + 20 * s], fill=(242, 240, 232), outline=OUT, width=ow)
            d.ellipse([ex - 7 * s + lx * 9 * s, ey - 7 * s + ly * 8 * s, ex + 7 * s + lx * 9 * s, ey + 7 * s + ly * 8 * s], fill=OUT)
            d.line([(ex - sg * 26 * s, ey - 40 * s), (ex + sg * 16 * s, ey - 30 * s)], fill=HAIR, width=int(8 * s))
        elif eyes == "squint":
            d.line([(ex - 16 * s, ey), (ex + 16 * s, ey + 3 * s)], fill=OUT, width=int(6 * s))
            d.line([(ex - sg * 24 * s, ey - 18 * s), (ex + sg * 14 * s, ey - 30 * s)], fill=HAIR, width=int(8 * s))
        else:
            d.ellipse([ex - 8 * s, ey - 11 * s, ex + 8 * s, ey + 11 * s], fill=OUT)
            d.line([(ex - 20 * s, ey - 32 * s), (ex + 20 * s, ey - 32 * s)], fill=HAIR, width=int(8 * s))
    d.line([(x, hy + 20 * s), (x - 10 * s, hy + 50 * s), (x + 6 * s, hy + 52 * s)], fill=(110, 70, 50), width=int(5 * s))
    my = hy + 78 * s
    if mouth == "o":
        d.ellipse([x - 14 * s, my - 12 * s, x + 14 * s, my + 16 * s], fill=(50, 22, 26), outline=OUT, width=ow)
    elif mouth == "grit":
        d.rounded_rectangle([x - 30 * s, my - 8 * s, x + 30 * s, my + 10 * s], radius=int(4 * s), fill=(230, 226, 214), outline=OUT, width=ow)
    else:
        d.line([(x - 22 * s, my), (x + 22 * s, my + 2 * s)], fill=OUT, width=int(5 * s))
    # barba curta
    d.arc([x - r * 0.8, hy - r * 0.2, x + r * 0.8, hy + r * 1.05], 20, 160, fill=(60, 40, 32), width=int(10 * s))
    return dict(head=(x, hy))


def vulto(img, x, yf, s=1.0, t=0.0, eyes=0.6, tilt=0.0, alpha=1.0, run=None, smoke=1.0, red=0.0):
    """vulto alto enrolado numa capa de fumaça, sem rosto. desenha em camada local"""
    cw, ch = int(760 * s), int(1400 * s)
    ox, oy = x - cw / 2, yf - ch + 60 * s
    lay = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    cx = cw / 2; fy = ch - 60 * s
    hx = cx - tilt * 40 * s + (math.sin(t * 9) * 6 * s if tilt > 0 else 0); hy = fy - 1030 * s - tilt * 25 * s
    sway = math.sin(t * 1.3) * 10 * s
    bob = 0
    if run is not None:
        bob = abs(math.sin(run * 2 * math.pi)) * 18 * s
    # capa principal
    body = [(hx - 85 * s, hy + 40 * s), (hx + 85 * s, hy + 40 * s), (cx + 150 * s + sway, fy - 260 * s), (cx + 190 * s + sway, fy),
            (cx - 180 * s + sway, fy), (cx - 150 * s + sway, fy - 260 * s)]
    body = [(px, py - bob) for px, py in body]
    # fumaça (puffs que sobem/escapam da capa)
    sm = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); ds = ImageDraw.Draw(sm)
    rng = random.Random(4)
    n = int(70 * smoke)
    for i in range(n):
        ph = rng.random(); sp = rng.uniform(0.25, 0.6)
        u = (ph + t * sp) % 1.0
        side = rng.choice((-1, 1)); h = rng.uniform(0.0, 1.0)
        bx = cx + side * lerp(80, 185, h) * s + side * u * rng.uniform(40, 140) * s + math.sin(t * 2 + i) * 14 * s
        by = lerp(hy + 60 * s, fy, h) - u * rng.uniform(120, 320) * s - bob
        rr = lerp(26, 70, u) * s * rng.uniform(0.7, 1.2)
        a = int(170 * (1 - u) * alpha)
        ds.ellipse([bx - rr, by - rr, bx + rr, by + rr], fill=SMOKE + (a,))
    for i in range(9):  # franjas no chão
        bx = cx - 170 * s + i * 42 * s + sway + math.sin(t * 3 + i) * 12 * s
        ds.ellipse([bx - 30 * s, fy - 30 * s - bob, bx + 30 * s, fy + 24 * s - bob], fill=SMOKE + (int(200 * alpha),))
    sm = sm.filter(ImageFilter.GaussianBlur(10 * s))
    core = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); dc = ImageDraw.Draw(core)
    dc.polygon(body, fill=CAPE + (int(255 * alpha),))
    for i in range(7):
        bx = cx - 170 * s + i * 56 * s + sway + math.sin(t * 4 + i * 1.7) * 10 * s
        dc.ellipse([bx - 34 * s, fy - 40 * s - bob, bx + 34 * s, fy + 20 * s - bob], fill=CAPE + (int(255 * alpha),))
    # capuz
    hr = 92 * s
    dc.ellipse([hx - hr, hy - hr * 1.25 - bob, hx + hr, hy + hr * 0.9 - bob], fill=(18, 22, 20, int(255 * alpha)))
    # vazio do rosto
    fr = 58 * s
    dc.ellipse([hx - fr, hy - fr * 0.95 - tilt * 14 * s - bob, hx + fr, hy + fr * 1.05 - bob], fill=(1, 1, 2, int(255 * alpha)))
    core = core.filter(ImageFilter.GaussianBlur(1.6 * s))
    lay = Image.alpha_composite(sm, core)
    if eyes > 0:
        ey = hy - 4 * s - tilt * 12 * s - bob
        gl = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); dg = ImageDraw.Draw(gl)
        for sg in (-1, 1):
            ex = hx + sg * 24 * s
            rc = (int(lerp(120, 255, red)), int(lerp(20, 30, red)), 20, int(220 * eyes * alpha))
            dg.ellipse([ex - 20 * s, ey - 13 * s, ex + 20 * s, ey + 13 * s], fill=rc)
        gl = gl.filter(ImageFilter.GaussianBlur(6 * s))
        lay = Image.alpha_composite(lay, gl); dl = ImageDraw.Draw(lay)
        for sg in (-1, 1):
            ex = hx + sg * 24 * s
            dl.ellipse([ex - 12 * s, ey - 8 * s, ex + 12 * s, ey + 8 * s], fill=(0, 0, 0, int(255 * eyes * alpha)))
            if red > 0.5:
                dl.ellipse([ex - 4 * s, ey - 3 * s, ex + 4 * s, ey + 3 * s], fill=(255, 60, 40, int(255 * eyes)))
    img.paste(lay, (int(ox), int(oy)), lay)
    return dict(head=(ox + hx, oy + hy), eyes=(ox + hx, oy + hy - 4 * s))


# ---------------- pós ----------------
yy, xx = np.mgrid[0:OH, 0:OW]
rr_ = np.sqrt(((xx - OW / 2) / (OW / 2)) ** 2 + ((yy - OH / 2) / (OH / 2)) ** 2)
VIG = np.clip(1.08 - 0.5 * rr_ ** 2, 0.28, 1.0).astype(np.float32)[..., None]
del yy, xx, rr_
_rng = np.random.default_rng(9)
GRAIN = [_rng.normal(0, 7, (OH, OW, 1)).astype(np.float32) for _ in range(6)]
GRADE = np.array([0.80, 0.90, 0.78], np.float32)


def captions(img, sc, lt, ybase=1480):
    if not sc["words"]: return
    t = sc["t0"] + lt
    chunks, cur = [], []
    for w in sc["words"]:
        cur.append(w)
        if w[0].endswith((".", ":", "…", ",", "?")) and len(cur) >= 2 or len(cur) >= 5:
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    ch = None
    for c in chunks:
        if c[0][1] <= t: ch = c
    if ch is None: return
    shown = [w for w in ch if w[1] <= t]
    if not shown: return
    if t > ch[-1][2] + 0.6 and ch is chunks[-1]: pass
    d = ImageDraw.Draw(img)
    items = []
    for i, (wd, a, b) in enumerate(shown):
        big = wd in sc["big"]
        items.append((wd, F_B if big else F_N, i == len(shown) - 1))
    lines, line, lw = [], [], 0
    for it in items:
        ww = d.textlength(it[0], font=it[1]); sp = 18
        if line and lw + sp + ww > 940:
            lines.append(line); line, lw = [], 0
        line.append((it, ww)); lw += (sp if len(line) > 1 else 0) + ww
    if line: lines.append(line)
    y = ybase - sum(max(i[0][1].size for i in L) * 1.15 for L in lines) / 2
    for L in lines:
        lh = max(i[0][1].size for i in L) * 1.15
        tw = sum(i[1] for i in L) + 18 * (len(L) - 1)
        x = OW / 2 - tw / 2
        for (wd, f, cur_), ww in L:
            yb = y + (lh - f.size * 1.15)
            if cur_:
                d.rounded_rectangle([x - 12, yb + f.size * 0.12, x + ww + 12, yb + f.size * 1.2], radius=10, fill=PURPLE)
            d.text((x, yb), wd, font=f, fill=(255, 255, 255), stroke_width=7 if not cur_ else 0, stroke_fill=(0, 0, 0))
            x += ww + 18
        y += lh


BG = {}


def getbg(name):
    if name not in BG:
        f = dict(side=bg_side, persp=bg_persp, city=bg_city, street=bg_street)[name]
        b, e = f()
        BG[name] = (b, e)
        if name == "side":
            BG["side_glow"] = lamp_glow_side(); BG["rail"] = railing_layer()
            BG["side_blur"] = add(b, e.point(lambda v: int(v * 0.55))).filter(ImageFilter.GaussianBlur(9))
        if name == "persp":
            BG["persp_blur"] = add(b, e.point(lambda v: int(v * 0.55))).filter(ImageFilter.GaussianBlur(9))
    return BG[name]


def cam_rect(cx, cy, z):
    cw, ch = W / z, H / z
    return (clamp(cx - cw / 2, 0, W - cw), clamp(cy - ch / 2, 0, H - ch), cw, ch)


def haze(img, t, seed, x0, x1, y0, y1, n=14, a=60, col=(110, 160, 80)):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    rng = random.Random(seed)
    for i in range(n):
        sp = rng.uniform(20, 60); x = (rng.uniform(x0, x1) + t * sp * rng.choice((-1, 1))) % (x1 - x0) + x0
        y = rng.uniform(y0, y1) + math.sin(t * 0.7 + i) * 30; r = rng.uniform(90, 220)
        d.ellipse([x - r * 1.6, y - r * 0.6, x + r * 1.6, y + r * 0.6], fill=col + (int(a * rng.uniform(0.5, 1)),))
    lay = lay.filter(ImageFilter.GaussianBlur(40))
    img.paste(lay, (0, 0), lay)


def scene_frame(sc, lt, fi):
    sid = sc["id"]; dur = sc["dur"]
    shake = (0, 0); flash = 0.0; gk = 1.0; capy = 1480; red = 0.0; dark = 1.0; overlay = []
    T = sc["t0"] + lt
    if sid in ("s00", "s08", "s10", "s11", "s15") or sid in ("s01", "s07", "s13", "s03", "s04", "s12"):
        pass
    if sid in ("s01", "s03", "s04", "s07", "s12", "s13", "s15", "s00", "s08", "s10", "s11"):
        bgname = "side"
    elif sid in ("s05", "s06", "s09"):
        bgname = "persp"
    elif sid == "s02":
        bgname = "city"
    else:
        bgname = "street"
    b, e = getbg(bgname)
    close = sid in ("s00", "s08", "s10", "s11", "s06", "s09")
    if close:
        img = BG["side_blur" if bgname == "side" else "persp_blur"].copy(); emi = None
    else:
        img = b.copy(); emi = e
    d = ImageDraw.Draw(img)
    flick = 1.0
    if sid == "s00":
        cam = key(lt, [(0, (675, 640, 1.9)), (dur, (675, 560, 2.3))])
        vulto(img, 675, 1700, s=1.25, t=T, eyes=1.0, red=0.6)
        shake = (math.sin(lt * 70) * 12, math.cos(lt * 55) * 9)
        flash = max(0, 0.6 - lt * 2.5); red = 0.25; capy = 1500
    elif sid == "s01":
        ta = wt(sc, "AUGUSTO")
        cam = key(lt, [(0, (675, 1250, 1.0)), (ta - 0.6, (820, 1080, 1.55)), (ta + 0.4, (450, 1250, 1.5)), (dur, (430, 1270, 1.6))])
        vulto(img, 820, RAIL_Y + 4, s=0.62, t=T, eyes=0.8)
        augusto_side(d, 330, WALK_Y, s=0.78, f=1, phase=0.25, stop=ease((lt - ta + 0.5) / 0.6))
        img.paste(BG["rail"], (0, 0), BG["rail"]); capy = 1560
    elif sid == "s02":
        cam = key(lt, [(0, (500, 1300, 1.25)), (dur, (850, 1250, 1.4))])
        overlay.append(("SÃO PAULO • CAMPO BELO", 300))
    elif sid == "s03":
        x = lerp(-60, 1250, lt / dur)
        cam = key(lt, [(0, (300, 1250, 1.45)), (dur, (1050, 1250, 1.45))])
        cam = (x + 100, 1230, 1.45)
        augusto_side(d, x, WALK_Y, s=0.78, f=1, phase=lt * 1.0)
        img.paste(BG["rail"], (0, 0), BG["rail"])
        if lt >= wt(sc, "TRÊS") - 0.2: overlay.append(("03:34", 260))
        capy = 1560
    elif sid == "s04":
        cam = key(lt, [(0, (1050, 950, 2.4)), (wt(sc, "SÓ") - 0.2, (1000, 1500, 1.5)), (dur, (1020, 1020, 2.3))])
        flick = 1.0 if (lt * 7.3) % 1 > 0.12 else 0.35
        if lt > wt(sc, "ZUMBIDO") and (lt * 11) % 1 < 0.15: flick = 0.2
        img.paste(BG["rail"], (0, 0), BG["rail"])
    elif sid == "s05":
        tc = wt(sc, "CORRER") - 0.3
        if lt < tc: u = lerp(0.06, 0.14, lt / tc); rp = lt * 0.9
        else: k = lt - tc; u = 0.14 + 0.62 * ease(k / (dur - tc)) ; rp = 1.2 + k * 2.4
        vx, vy, vs = persp_pos(u)
        vulto(img, vx, vy, s=vs * 0.95, t=T, eyes=0.5, run=rp)
        augusto_front(d, 520, H + 40, s=1.25, back=True)
        cam = key(lt, [(0, (675, 1500, 1.05)), (tc, (700, 1350, 1.25)), (dur, (700, 1500, 1.15))])
        if lt > tc: shake = (math.sin(lt * 40) * 3 * min(1, (lt - tc)), 0)
        capy = 1560
    elif sid == "s06":
        cam = key(lt, [(0, (675, 1500, 1.1)), (0.25, (675, 1350, 1.7)), (dur, (675, 1330, 1.85))])
        augusto_front(d, 675, 1950, s=1.55, eyes="wide", mouth="o", look=(0.1, -0.1))
        shake = (math.sin(lt * 60) * 6, math.cos(lt * 47) * 4); flash = 0.2 if lt < 0.1 else 0
        capy = 1600
    elif sid == "s07":
        tp = wt(sc, "PULOU"); tl_ = wt(sc, "CORRIMÃO", "end")
        # corre da direita, salta e pousa no corrimão
        if lt < tp: vx = lerp(1300, 900, lt / tp); vy = WALK_Y; rp = lt * 2.4; on = False
        else:
            k = clamp((lt - tp) / 0.55); vx = lerp(900, 830, k); vy = lerp(WALK_Y, RAIL_Y + 4, ease(k)) - math.sin(k * math.pi) * 160; rp = None; on = True
        augusto_side(d, 330, WALK_Y, s=0.78, f=1, phase=0.25, stop=1.0)
        if lt < tp: vulto(img, vx, vy, s=0.62, t=T, eyes=0.6, run=rp)
        img.paste(BG["rail"], (0, 0), BG["rail"])
        if lt >= tp: vulto(img, vx, vy, s=0.62, t=T, eyes=0.9)
        cam = key(lt, [(0, (800, 1250, 1.3)), (tp, (800, 1250, 1.3)), (tp + 0.5, (780, 1100, 1.7)), (dur, (700, 1150, 1.9))])
        if tp + 0.4 <= lt <= tp + 1.2:
            k = 1 - (lt - tp - 0.4) / 0.8; shake = (math.sin(lt * 90) * 22 * k, math.cos(lt * 70) * 16 * k)
        if tp + 0.4 <= lt <= tp + 0.55: flash = 0.45
        capy = 1600
    elif sid == "s08":
        cam = key(lt, [(0, (560, 1150, 1.6)), (dur, (760, 1050, 1.9))])
        vulto(img, 675, 1750, s=1.0, t=T * 1.2, eyes=0.35, smoke=1.6)
        capy = 1560
    elif sid == "s09":
        to = wt(sc, "OSSOS"); tr = wt(sc, "RESPIRAÇÃO")
        cam = key(lt, [(0, (675, 1400, 1.5)), (tr, (700, 1350, 1.7)), (dur, (760, 1300, 1.85))])
        if lt > tr - 0.3:
            k = ease((lt - tr + 0.3) / 1.0)
            vulto(img, lerp(1200, 1000, k), 2050, s=1.4, t=T, eyes=0.5 * k, alpha=k)
        augusto_front(d, 560, 1950, s=1.45, eyes="squint" if lt < to else "wide", mouth="grit" if lt < to else "o",
                      look=(0.6, 0) if lt > tr else (0, 0))
        haze(img, T, 3, 0, W, 900, 1900, a=70)
        if to <= lt <= to + 0.5: k = 1 - (lt - to) / 0.5; shake = (math.sin(lt * 80) * 14 * k, math.cos(lt * 66) * 10 * k)
        capy = 1640
    elif sid == "s10":
        to = wt(sc, "OLHOS")
        cam = key(lt, [(0, (675, 1100, 1.5)), (dur, (675, 730, 3.2))])
        vulto(img, 675, 1750, s=1.0, t=T, eyes=ease((lt - to + 0.3) / 0.8) if lt > to - 0.3 else 0.0, smoke=1.2)
        if to - 0.3 <= lt <= to - 0.15: flash = 0.25
        capy = 1520
    elif sid == "s11":
        tg = wt(sc, "GARGALHOU")
        tilt = ease((lt - tg + 0.2) / 0.4) if lt > tg - 0.2 else 0
        cam = key(lt, [(0, (675, 850, 2.6)), (tg + 1.2, (675, 900, 2.4)), (dur, (675, 1350, 1.05))])
        vulto(img, 675, 1750, s=1.0, t=T, eyes=0.9, tilt=tilt * (0.8 + 0.2 * math.sin(lt * 20)))
        if lt > tg:
            k = lt - tg
            for j in range(4):
                rr = ((k * 420 + j * 260) % 1100)
                d.ellipse([675 - rr, 780 - rr * 0.55, 675 + rr, 780 + rr * 0.55], outline=(150, 190, 120), width=4)
            shake = (math.sin(lt * 60) * 7, math.cos(lt * 52) * 5)
        if tg <= lt <= tg + 0.12: flash = 0.35
        red = 0.18 if lt > tg else 0
        capy = 1560
    elif sid == "s12":
        tv = wt(sc, "VIROU")
        if lt < tv:
            x = lerp(1000, -100, lt / tv)
            cam = (x - 120, 1230, 1.5)
            augusto_side(d, x, WALK_Y, s=0.78, f=-1, phase=lt * 2.2, run=1.0)
            img.paste(BG["rail"], (0, 0), BG["rail"])
        else:
            k = lt - tv
            img.paste(BG["rail"], (0, 0), BG["rail"])
            if k < 0.9: vulto(img, 830, RAIL_Y + 4, s=0.62, t=T, eyes=0, alpha=1 - k / 0.9, smoke=1.4)
            cam = key(k, [(0, (820, 1150, 2.0)), (dur - tv, (820, 1200, 1.6))])
        capy = 1600
    elif sid == "s13":
        cam = key(lt, [(0, (760, 1300, 1.3)), (dur, (820, 1250, 1.6))])
        img.paste(BG["rail"], (0, 0), BG["rail"])
        haze(img, T, 8, 300, 1300, 1150, 1600, n=18, a=90)
        capy = 1600
    elif sid == "s14":
        tc = wt(sc, "CIMA")
        x = lerp(200, 1150, lt / dur)
        augusto_side(d, x, 2000, s=1.05, f=1, phase=lt * 0.95)
        if lt > tc - 0.6:
            a = ease((lt - tc + 0.6) / 0.6)
            vulto(img, 700, 884, s=0.11, t=T, eyes=a, red=1.0)
        cam = key(lt, [(0, (500, 1550, 1.35)), (tc - 0.6, (900, 1500, 1.35)), (tc + 0.4, (700, 880, 3.4)), (dur, (700, 870, 3.6))])
        capy = 1560
    elif sid == "s15":
        cam = key(lt, [(0, (820, 1050, 1.9)), (dur, (820, 1000, 2.2))])
        vulto(img, 820, RAIL_Y + 4, s=0.62, t=T, eyes=1.0, red=0.5)
        img.paste(BG["rail"], (0, 0), BG["rail"])
        capy = 1560
    cx, cy, z = cam
    x0, y0, cw, ch = cam_rect(cx + shake[0], cy + shake[1], z)
    box = (int(x0), int(y0), int(x0 + cw), int(y0 + ch))
    out = np.asarray(img.crop(box).resize((OW, OH), Image.BILINEAR), np.float32)
    if emi is not None:
        out = out + np.asarray(emi.crop(box).resize((OW, OH), Image.BILINEAR), np.float32) * 0.6
    if bgname == "side" and not close:
        out = out + np.asarray(BG["side_glow"].crop(box).resize((OW, OH), Image.BILINEAR), np.float32) * flick * 0.38
    out = out * GRADE * VIG + GRAIN[fi % 6]
    if red: out[..., 0] += 40 * red; out[..., 1:] *= (1 - red * 0.5)
    out = out * (1 + flash) + flash * 120
    if sc.get("_dip") and lt < 0.2: out *= lerp(0.2, 1, ease(lt / 0.2))
    frame = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    dd = ImageDraw.Draw(frame)
    for txt, y in overlay:
        dd.text((OW / 2, y), txt, font=F_S if len(txt) > 6 else F_B, fill=(230, 236, 220), anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0))
    if sid == "s00":
        dd.text((OW / 2, 1480), "ELE NÃO TINHA ROSTO…", font=F_N, fill=(255, 255, 255), anchor="mm", stroke_width=7, stroke_fill=(0, 0, 0))
    if False:
        a = ease((lt - wt(sc, "COMENTE") - 0.5) / 0.4)
        dd.rounded_rectangle([290, 1700, 790, 1820], radius=20, fill=tuple(int(v * a) for v in PURPLE))
        dd.text((OW / 2, 1760), "COMENTE!", font=F_N, fill=(int(255 * a),) * 3, anchor="mm")
    captions(frame, sc, lt, capy)
    return frame


def prep(i):
    sc = TL[i]
    sc["_dip"] = i > 0 and sc["id"] in ("s02", "s05", "s14")


def render_scene(i):
    sc = TL[i]; prep(i)
    f0 = round(sc["t0"] * FPS); f1 = round((sc["t0"] + sc["dur"]) * FPS)
    os.makedirs("out", exist_ok=True)
    tmp = f"out/{sc['id']}.tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        p.stdin.write(scene_frame(sc, fi / FPS - sc["t0"], fi).tobytes())
    p.stdin.close(); p.wait()
    if p.returncode == 0: os.replace(tmp, f"out/{sc['id']}.mp4")
    return sc["id"], f1 - f0


if __name__ == "__main__":
    if sys.argv[1] == "still":
        for a in sys.argv[2:]:
            sid, lt = a.split("@"); i = [s["id"] for s in TL].index(sid); prep(i)
            scene_frame(TL[i], float(lt), 0).save(f"test/{sid}_{lt}.jpg", quality=85)
    elif sys.argv[1] == "tl":
        for s in TL: print(s["id"], round(s["t0"], 2), round(s["dur"], 2))
        print("TOTAL", round(TOTAL, 2))
    elif sys.argv[1] == "all":
        from multiprocessing import Pool
        idx = sorted(range(len(TL)), key=lambda i: -TL[i]["dur"])
        with Pool(int(sys.argv[2]) if len(sys.argv) > 2 else 2) as pool:
            for r_ in pool.imap_unordered(render_scene, idx): print(r_, flush=True)
