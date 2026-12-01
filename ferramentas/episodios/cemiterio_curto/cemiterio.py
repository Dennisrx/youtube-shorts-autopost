# "Os Olhos Vermelhos do Cemitério" — cenários, personagens e render (motor do kit, arte nova)
import sys, os, math, random, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from gfx import W, H, OW, OH, lerp, clamp, ease, vgrad, noise_tex, OUT, fill_grad
from viaduto import TL, TOTAL, wt, key, glow, add, limb, captions, cam_rect, VIG, GRAIN, FPS, FONT, F_N, F_B, F_S, PURPLE

# paleta: noite fria azul-violeta (lua) + vermelho (olhos, lanternas)
SKIN = (150, 104, 78); HAIR = (22, 16, 14); HOOD = (196, 150, 40); HOOD_D = (150, 110, 26)
JEANS = (40, 50, 82); SNEAK = (214, 214, 210)
G_SKIN = (226, 188, 158); G_HAIR = (120, 42, 30)
CAR = (178, 172, 160); CAR_D = (120, 116, 108); GLASS = (24, 30, 48)
PALE = (214, 214, 204); PALE_D = (150, 152, 158)
MOON = (210, 220, 255)
GY = 1720  # chão do terreno do cemitério
GRADE = np.array([0.90, 0.95, 1.12], np.float32)
F_T = ImageFont.truetype(FONT, 50)


def rgba(c, a=255): return tuple(c) + (int(a),)


# ---------------- cenários ----------------
def sky(rng, top=(6, 8, 22), bot=(34, 36, 66)):
    img = vgrad(W, H, top, bot); d = ImageDraw.Draw(img)
    for i in range(160):  # estrelas
        x, y = rng.uniform(0, W), rng.uniform(0, 1100); v = rng.randint(60, 170)
        d.point((x, y), fill=(v, v, v + 20))
    return img


def tomb(d, x, yb, s, kind, col=(70, 76, 94), dark=(34, 36, 48)):
    if kind == 0:  # lápide arredondada
        d.rounded_rectangle([x - 40 * s, yb - 110 * s, x + 40 * s, yb], radius=int(36 * s), fill=col, outline=dark, width=max(1, int(3 * s)))
        d.line([(x - 18 * s, yb - 70 * s), (x + 18 * s, yb - 70 * s)], fill=dark, width=max(1, int(4 * s)))
    elif kind == 1:  # cruz
        d.rectangle([x - 9 * s, yb - 160 * s, x + 9 * s, yb], fill=col, outline=dark)
        d.rectangle([x - 46 * s, yb - 125 * s, x + 46 * s, yb - 108 * s], fill=col, outline=dark)
    elif kind == 2:  # túmulo baixo com cruz
        d.rectangle([x - 70 * s, yb - 50 * s, x + 70 * s, yb], fill=col, outline=dark, width=max(1, int(3 * s)))
        d.rectangle([x - 6 * s, yb - 120 * s, x + 6 * s, yb - 50 * s], fill=col)
        d.rectangle([x - 28 * s, yb - 100 * s, x + 28 * s, yb - 88 * s], fill=col)
    else:  # anjo/obelisco
        d.polygon([(x - 26 * s, yb), (x + 26 * s, yb), (x + 14 * s, yb - 190 * s), (x, yb - 220 * s), (x - 14 * s, yb - 190 * s)], fill=col, outline=dark)


def dead_tree(d, x, yb, s, col=(10, 10, 20), seed=1):
    rng = random.Random(seed)
    def br(px, py, a, L, w, n):
        if n == 0 or L < 8: return
        qx, qy = px + math.cos(a) * L, py - math.sin(a) * L
        d.line([(px, py), (qx, qy)], fill=col, width=max(1, int(w)))
        for k in range(2 if n > 1 else 3):
            br(qx, qy, a + rng.uniform(-0.7, 0.7), L * rng.uniform(0.55, 0.78), w * 0.62, n - 1)
    d.polygon([(x - 26 * s, yb), (x + 26 * s, yb), (x + 10 * s, yb - 300 * s), (x - 10 * s, yb - 300 * s)], fill=col)
    br(x, yb - 290 * s, math.pi / 2, 220 * s, 22 * s, 6)


def bg_lot():
    rng = random.Random(7)
    img = sky(rng); d = ImageDraw.Draw(img)
    em = Image.new("RGB", (W, H)); de = ImageDraw.Draw(em)
    em = add(em, glow(de, 1060, 520, 380, (60, 70, 120))); de = ImageDraw.Draw(em)
    d.ellipse([990, 450, 1130, 590], fill=MOON); d.ellipse([1020, 470, 1050, 500], fill=(180, 190, 225)); d.ellipse([1060, 520, 1100, 555], fill=(186, 196, 230))
    # nuvens finas na frente da lua
    for y, x0, w in ((560, 860, 460), (620, 760, 520), (430, 200, 600)):
        d.rounded_rectangle([x0, y, x0 + w, y + 26], radius=13, fill=(40, 44, 76))
    # colinas e capela distante
    d.polygon([(0, 1360), (300, 1300), (700, 1340), (1000, 1280), (W, 1330), (W, 1500), (0, 1500)], fill=(16, 18, 34))
    d.rectangle([150, 1180, 260, 1330], fill=(14, 15, 30)); d.polygon([(140, 1180), (205, 1100), (270, 1180)], fill=(14, 15, 30))
    d.rectangle([200, 1060, 210, 1100], fill=(14, 15, 30)); d.rectangle([188, 1072, 222, 1080], fill=(14, 15, 30))
    fill_grad(img, [(0, 1440), (W, 1440), (W, H), (0, H)], (30, 32, 46), (14, 14, 20))
    # muro velho ao fundo (quebrado)
    for x in range(0, W, 60):
        if 520 < x < 760: continue
        h = 70 + (x * 37 % 30)
        d.rectangle([x, 1470 - h, x + 58, 1470], fill=(44, 44, 58), outline=(28, 28, 40))
    # fileiras de túmulos
    for row, (yb, s, n, col) in enumerate(((1500, 0.42, 16, (52, 56, 74)), (1580, 0.6, 12, (60, 64, 82)), (1660, 0.8, 9, (68, 72, 90)))):
        for i in range(n):
            x = (i + 0.5) * W / n + rng.uniform(-30, 30)
            tomb(d, x, yb + rng.uniform(-8, 8), s, rng.randint(0, 3), col)
    dead_tree(d, 1210, 1640, 1.6, seed=3); dead_tree(d, 90, 1560, 1.1, seed=8)
    # mato e terra
    for i in range(500):
        x = rng.uniform(0, W); y = rng.uniform(1700, H); h = rng.uniform(6, 26) * (y / 1700)
        d.line([(x, y), (x + rng.uniform(-6, 6), y - h)], fill=(26, 30, 30), width=2)
    img = noise_tex(img, 5, 3)
    return img, em


def fg_lot():
    """túmulos de primeiro plano (na frente dos personagens)"""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    tomb(d, 120, 2240, 1.9, 1, (48, 50, 64, 255), (20, 20, 30, 255))
    tomb(d, 1240, 2300, 2.1, 0, (52, 54, 70, 255), (20, 20, 30, 255))
    d.rectangle([0, 2290, W, H], fill=(12, 12, 18, 255))
    return lay


def bg_road():
    rng = random.Random(17)
    img = sky(rng, (8, 10, 26), (40, 40, 70)); d = ImageDraw.Draw(img)
    em = Image.new("RGB", (W, H)); de = ImageDraw.Draw(em)
    d.ellipse([160, 380, 260, 480], fill=MOON); em = add(em, glow(de, 210, 430, 260, (50, 60, 110))); de = ImageDraw.Draw(em)
    d.polygon([(0, 1450), (400, 1390), (900, 1430), (W, 1380), (W, 1700), (0, 1700)], fill=(16, 20, 32))
    # casinhas da cidade pequena
    for x0 in range(-40, W, 210):
        h = rng.randint(130, 200)
        d.rectangle([x0, 1640 - h, x0 + 170, 1640], fill=(36, 38, 54)); d.polygon([(x0 - 10, 1640 - h), (x0 + 85, 1640 - h - 70), (x0 + 180, 1640 - h)], fill=(50, 34, 36))
        if rng.random() < 0.6: de.rectangle([x0 + 30, 1640 - h + 40, x0 + 70, 1640 - h + 80], fill=(110, 84, 40))
    d.rectangle([0, 1640, W, 1760], fill=(34, 36, 44))
    fill_grad(img, [(0, 1760), (W, 1760), (W, 2060), (0, 2060)], (40, 42, 50), (30, 30, 38))
    for x in range(-20, W, 170): d.rectangle([x, 1902, x + 90, 1912], fill=(170, 160, 120))
    d.rectangle([0, 2060, W, H], fill=(20, 22, 26))
    # placa
    d.rectangle([980, 1300, 996, 1760], fill=(70, 74, 80)); d.rectangle([1100, 1300, 1116, 1760], fill=(70, 74, 80))
    d.rectangle([880, 1250, 1240, 1420], fill=(22, 96, 56), outline=(225, 230, 222), width=6)
    d.text((1060, 1310), "ANGATUBA", font=ImageFont.truetype(FONT, 64), fill=(236, 238, 230), anchor="mm")
    d.text((1060, 1380), "BEM-VINDO", font=ImageFont.truetype(FONT, 34), fill=(210, 220, 210), anchor="mm")
    for x in (300, 760):
        d.rectangle([x - 7, 1250, x + 7, 1760], fill=(50, 52, 58)); de.ellipse([x - 22, 1240, x + 22, 1262], fill=(240, 190, 110))
        em = add(em, glow(de, x, 1400, 260, (100, 72, 34))); de = ImageDraw.Draw(em)
    return noise_tex(img, 5, 5), em


def bg_gate():
    rng = random.Random(27)
    img = sky(rng); d = ImageDraw.Draw(img)
    em = Image.new("RGB", (W, H)); de = ImageDraw.Draw(em)
    d.ellipse([560, 330, 760, 530], fill=MOON); em = add(em, glow(de, 660, 430, 420, (60, 70, 130))); de = ImageDraw.Draw(em)
    for i in range(14):
        x = rng.uniform(0, W); tomb(d, x, 1380 + rng.uniform(-20, 20), rng.uniform(0.5, 0.8), rng.randint(0, 3), (40, 44, 64))
    dead_tree(d, 1100, 1420, 2.0, seed=5); dead_tree(d, 230, 1400, 1.5, seed=9)
    fill_grad(img, [(0, 1400), (W, 1400), (W, H), (0, H)], (30, 32, 44), (12, 12, 18))
    # muro com portão quebrado no centro
    d.rectangle([0, 1180, 470, 1520], fill=(66, 64, 74), outline=(30, 30, 40), width=4)
    d.rectangle([880, 1180, W, 1520], fill=(66, 64, 74), outline=(30, 30, 40), width=4)
    for x in range(0, 470, 80): d.line([(x, 1180), (x + 40, 1520)], fill=(52, 50, 60), width=3)
    for x in (430, 880):
        d.rectangle([x, 1060, x + 50, 1520], fill=(84, 82, 92), outline=(30, 30, 40), width=4)
        d.ellipse([x - 6, 1020, x + 56, 1080], fill=(84, 82, 92), outline=(30, 30, 40), width=4)
    # folha do portão caída/aberta
    for k in range(12):
        x = 480 + k * 16; d.line([(x, 1480 - k * 6), (x + 30, 1200 - k * 6)], fill=(36, 30, 30), width=6)
    d.line([(480, 1480), (680, 1410)], fill=(36, 30, 30), width=8); d.line([(510, 1230), (700, 1150)], fill=(36, 30, 30), width=8)
    d.text((675, 1000), "CEMITÉRIO", font=ImageFont.truetype(FONT, 58), fill=(120, 118, 130), anchor="mm")
    # caminho de terra em perspectiva
    d.polygon([(560, 1520), (790, 1520), (1250, H), (100, H)], fill=(40, 38, 40))
    return noise_tex(img, 5, 8), em


def bg_interior():
    img = vgrad(W, H, (16, 16, 24), (10, 10, 16)); d = ImageDraw.Draw(img)
    em = Image.new("RGB", (W, H)); de = ImageDraw.Draw(em)
    # vidro traseiro (atrás do motorista)
    win = Image.new("RGB", (W, H)); dw = ImageDraw.Draw(win)
    sk = vgrad(700, 380, (10, 12, 30), (40, 40, 66)); win.paste(sk, (325, 700))
    for x in (420, 640, 900):
        de.ellipse([x - 8, 900, x + 8, 916], fill=(230, 170, 90)); em = add(em, glow(de, x, 908, 70, (110, 70, 30))); de = ImageDraw.Draw(em)
    dw.rectangle([325, 990, 1025, 1080], fill=(20, 20, 28))
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rounded_rectangle([325, 700, 1025, 1080], radius=60, fill=255)
    img.paste(win, (0, 0), m)
    d.rounded_rectangle([325, 700, 1025, 1080], radius=60, outline=(40, 40, 52), width=14)
    # bancos traseiros, colunas
    d.rounded_rectangle([140, 1060, 1210, 1500], radius=90, fill=(34, 32, 40))
    d.polygon([(0, 400), (325, 700), (325, 1500), (0, 1700)], fill=(24, 24, 30)); d.polygon([(W, 400), (1025, 700), (1025, 1500), (W, 1700)], fill=(24, 24, 30))
    d.rectangle([0, 1980, W, H], fill=(14, 14, 18))
    return noise_tex(img, 4, 9), em


# ---------------- carro ----------------
def car_side(img, em, cx, gy, s=1.0, head=0.0, tail=0.0, win=0.0, door=0.0, jolt=0.0, people=None, drive=0.0):
    """sedã antigo de perfil, frente à direita. people: lista de funções (d) desenhadas dentro do vidro"""
    d = ImageDraw.Draw(img); de = ImageDraw.Draw(em) if em is not None else None
    gy = gy - jolt * 8 * s
    X = lambda u: cx + u * s; Y = lambda v: gy + v * s
    ow = max(2, int(4 * s))
    # sombra de contato
    d.ellipse([X(-380), Y(-14), X(380), Y(16)], fill=(8, 8, 12))
    # rodas
    for wx in (-225, 235):
        d.ellipse([X(wx - 66), gy - 132 * s + jolt * 8 * s, X(wx + 66), gy + jolt * 8 * s], fill=(18, 18, 22), outline=OUT, width=ow)
        d.ellipse([X(wx - 32), gy - 98 * s + jolt * 8 * s, X(wx + 32), gy - 34 * s + jolt * 8 * s], fill=(90, 92, 98))
        a = drive * 6
        for k in range(4):
            q = a + k * math.pi / 2; c = (X(wx), gy - 66 * s + jolt * 8 * s)
            d.line([c, (c[0] + math.cos(q) * 28 * s, c[1] + math.sin(q) * 28 * s)], fill=(50, 52, 58), width=max(1, int(5 * s)))
    # carroceria
    body = [(X(-370), Y(-80)), (X(-372), Y(-205)), (X(-330), Y(-232)), (X(-235), Y(-236)), (X(-150), Y(-360)), (X(125), Y(-362)),
            (X(235), Y(-240)), (X(352), Y(-222)), (X(372), Y(-180)), (X(370), Y(-80))]
    d.polygon(body, fill=CAR, outline=OUT, width=ow)
    d.polygon([(X(-370), Y(-80)), (X(-372), Y(-150)), (X(370), Y(-150)), (X(370), Y(-80))], fill=CAR_D)
    for wx in (-225, 235):
        d.pieslice([X(wx - 82), Y(-150), X(wx + 82), Y(14)], 180, 360, fill=(14, 14, 18), outline=OUT, width=ow)
        d.ellipse([X(wx - 64), gy - 130 * s + jolt * 8 * s, X(wx + 64), gy + jolt * 8 * s - 2], fill=(18, 18, 22), outline=OUT, width=ow)
        d.ellipse([X(wx - 30), gy - 96 * s + jolt * 8 * s, X(wx + 30), gy - 36 * s + jolt * 8 * s], fill=(96, 98, 104), outline=OUT)
    d.line([(X(-372), Y(-160)), (X(372), Y(-160))], fill=(90, 88, 84), width=max(1, int(6 * s)))
    # janelas
    rw = [(X(-212), Y(-242)), (X(-140), Y(-342)), (X(-14), Y(-342)), (X(-14), Y(-242))]
    fw = [(X(6), Y(-242)), (X(6), Y(-342)), (X(115), Y(-342)), (X(210), Y(-242))]
    d.polygon(rw, fill=GLASS); d.polygon(fw, fill=GLASS)
    if people:
        pl = Image.new("RGBA", img.size, (0, 0, 0, 0)); dp_ = ImageDraw.Draw(pl)
        for fn in people: fn(dp_)
        m = Image.new("L", img.size, 0); dm = ImageDraw.Draw(m); dm.polygon(fw, fill=255); dm.polygon(rw, fill=255)
        if win > 0: dm.rectangle([X(6), Y(-470), X(260), Y(-300)], fill=255)
        pl.putalpha(Image.fromarray(np.minimum(np.asarray(pl.split()[3]), np.asarray(m))))
        img.paste(pl, (0, 0), pl); d = ImageDraw.Draw(img)
    if win < 1:  # vidro do motorista (abaixa de cima para baixo)
        top = -342 + win * 100
        gl = Image.new("RGBA", img.size, (0, 0, 0, 0)); dg = ImageDraw.Draw(gl)
        dg.polygon([(X(6), Y(-242)), (X(6), Y(top)), (X(115 + (top + 342) * 0.95), Y(top)), (X(210), Y(-242))], fill=(70, 90, 140, 70))
        dg.line([(X(30), Y(top + 10)), (X(80), Y(-250))], fill=(200, 210, 255, 60), width=max(1, int(8 * s)))
        img.paste(gl, (0, 0), gl); d = ImageDraw.Draw(img)
    d.polygon(rw, outline=OUT, width=ow); d.polygon(fw, outline=OUT, width=ow)
    d.line([(X(-4), Y(-345)), (X(-4), Y(-80))], fill=OUT, width=ow)
    d.line([(X(220), Y(-235)), (X(220), Y(-80))], fill=OUT, width=max(1, ow - 1))
    d.rectangle([X(150), Y(-200), X(180), Y(-190)], fill=(60, 60, 64))
    # para-choques
    d.rounded_rectangle([X(-384), Y(-118), X(-350), Y(-86)], radius=int(6 * s), fill=(60, 60, 66), outline=OUT)
    d.rounded_rectangle([X(350), Y(-118), X(384), Y(-86)], radius=int(6 * s), fill=(60, 60, 66), outline=OUT)
    # lanternas e faróis
    d.rectangle([X(-374), Y(-206), X(-352), Y(-160)], fill=(120, 20, 24) if tail < 0.2 else (255, 60, 60), outline=OUT)
    d.rectangle([X(352), Y(-206), X(374), Y(-176)], fill=(200, 196, 170) if head > 0.2 else (90, 92, 96), outline=OUT)
    if de is not None:
        if tail > 0:
            em2 = glow(None, X(-366), Y(-184), 120 * s, (200, 20, 20), tail); em.paste(add(em, em2))
        if head > 0:
            beam = Image.new("RGB", img.size); db = ImageDraw.Draw(beam)
            db.polygon([(X(370), Y(-200)), (X(1400), Y(-330)), (X(1400), Y(80)), (X(370), Y(-170))], fill=tuple(int(v * head) for v in (110, 106, 80)))
            em.paste(add(em, beam.filter(ImageFilter.GaussianBlur(30 * s))))
            em.paste(add(em, glow(None, X(366), Y(-190), 90 * s, (240, 230, 190), head)))
    if door > 0:  # porta do motorista aberta, vindo na nossa direção
        d.rectangle([X(4), Y(-238), X(214), Y(-86)], fill=(26, 24, 30))
        k = door
        dp = [(X(214), Y(-245)), (X(214 + 160 * k), Y(-270 - 30 * k)), (X(214 + 160 * k), Y(-40 + 30 * k)), (X(214), Y(-80))]
        d.polygon(dp, fill=CAR, outline=OUT, width=ow)
        d.polygon([(X(214), Y(-245)), (X(214 + 160 * k), Y(-270 - 30 * k)), (X(214 + 160 * k), Y(-170)), (X(214), Y(-160))], fill=(60, 70, 96), outline=OUT)
    return dict(rear=(X(-372), Y(-180)), trunk=Y(-232), win=(X(80), Y(-290)), door=(X(214), Y(-160)))


# ---------------- personagens ----------------
def curls(d, cx, cy, r, s, seed=2, col=HAIR, top_only=True, arc=None):
    rng = random.Random(seed)
    for i in range(26):
        a = rng.uniform(*arc) if arc else (rng.uniform(math.pi * 1.05, math.pi * 1.95) if top_only else rng.uniform(0, 2 * math.pi))
        rr = rng.uniform(0.75, 1.05) * r
        x = cx + math.cos(a) * rr; y = cy + math.sin(a) * rr * 0.95
        q = rng.uniform(0.22, 0.34) * r
        d.ellipse([x - q, y - q, x + q, y + q], fill=col)


def alex_side(d, x, yf, s=1.0, f=1, phase=0.0, walk=0.0, stop=0.0, arms_up=0.0, shadow=True):
    ow = max(2, int(3 * s)); A = 0.42 * walk * (1 - stop); ph = phase * 2 * math.pi
    hip = (x, yf - 270 * s - abs(math.sin(ph)) * 9 * s * walk)
    if shadow: d.ellipse([x - 70 * s, yf - 10 * s, x + 70 * s, yf + 10 * s], fill=(8, 8, 12))

    def leg(sg, col):
        a = math.sin(ph + (0 if sg > 0 else math.pi)) * A
        knee = (hip[0] + math.sin(a) * 135 * s * f, hip[1] + math.cos(a) * 135 * s)
        b = a - (0.15 + max(0, -math.sin(ph + (0 if sg > 0 else math.pi))) * 0.9 * walk)
        foot = (knee[0] + math.sin(b) * 135 * s * f, min(yf - 10 * s, knee[1] + math.cos(b) * 135 * s))
        limb(d, hip, knee, 40 * s, col, ow); limb(d, knee, foot, 36 * s, col, ow)
        x0, x1 = (foot[0] - 16 * s, foot[0] + 34 * s) if f > 0 else (foot[0] - 34 * s, foot[0] + 16 * s)
        d.rounded_rectangle([x0, foot[1] - 8 * s, x1, foot[1] + 12 * s], radius=int(6 * s), fill=SNEAK, outline=OUT, width=ow)
    leg(-1, (32, 40, 66))
    lean = -0.12 * stop * f
    sh = (hip[0] + math.sin(lean) * 230 * s, hip[1] - math.cos(lean) * 230 * s)

    def arm(sg, col):
        a = -math.sin(ph + (0 if sg > 0 else math.pi)) * A * 1.1 + 0.4 * stop + arms_up * 1.6
        el = (sh[0] + math.sin(a) * 110 * s * f, sh[1] + math.cos(a) * 110 * s)
        b = a + 0.3 + 1.0 * stop + arms_up * 0.3
        hd = (el[0] + math.sin(b) * 100 * s * f, el[1] + math.cos(b) * 100 * s)
        limb(d, sh, el, 36 * s, col, ow); limb(d, el, hd, 32 * s, col, ow)
        d.ellipse([hd[0] - 15 * s, hd[1] - 15 * s, hd[0] + 15 * s, hd[1] + 15 * s], fill=SKIN, outline=OUT, width=ow)
    arm(-1, HOOD_D)
    tp = [(sh[0] - 50 * s, sh[1] - 6 * s), (sh[0] + 50 * s, sh[1] - 6 * s), (hip[0] + 48 * s, hip[1] + 24 * s), (hip[0] - 48 * s, hip[1] + 24 * s)]
    d.polygon(tp, fill=HOOD, outline=OUT, width=ow)
    d.rectangle([hip[0] - 48 * s, hip[1] + 4 * s, hip[0] + 48 * s, hip[1] + 24 * s], fill=HOOD_D)
    # capuz caído nas costas
    d.ellipse([sh[0] - 70 * s * f - 30 * s, sh[1] - 20 * s, sh[0] - 70 * s * f + 30 * s, sh[1] + 50 * s], fill=HOOD_D, outline=OUT, width=ow)
    leg(1, JEANS); arm(1, HOOD)
    hc = (sh[0] + 8 * s * f, sh[1] - 60 * s); r = 44 * s
    d.rectangle([hc[0] - 12 * s, hc[1] + 20 * s, hc[0] + 12 * s, sh[1]], fill=SKIN)
    d.ellipse([hc[0] - r, hc[1] - r, hc[0] + r, hc[1] + r], fill=SKIN, outline=OUT, width=ow)
    curls(d, hc[0] - 6 * s * f, hc[1] - 6 * s, r * 1.02, s, arc=(math.pi * 0.85, math.pi * 1.72) if f > 0 else (math.pi * 1.28, math.pi * 2.15))
    d.ellipse([hc[0] - r * 0.9 * f - 22 * s, hc[1] - 30 * s, hc[0] - r * 0.9 * f + 22 * s, hc[1] + 20 * s], fill=HAIR)
    nx = hc[0] + r * 0.95 * f
    d.polygon([(nx, hc[1] - 4 * s), (nx + 12 * s * f, hc[1] + 12 * s), (nx, hc[1] + 16 * s)], fill=SKIN, outline=OUT)
    ex = hc[0] + r * 0.45 * f
    if stop > 0.3:
        d.ellipse([ex - 8 * s, hc[1] - 9 * s, ex + 8 * s, hc[1] + 9 * s], fill=(240, 240, 236), outline=OUT, width=max(1, ow - 1))
        d.ellipse([ex - 3 * s + 3 * s * f, hc[1] - 3 * s, ex + 3 * s + 3 * s * f, hc[1] + 3 * s], fill=OUT)
    else:
        d.ellipse([ex - 4 * s, hc[1] - 6 * s, ex + 4 * s, hc[1] + 6 * s], fill=OUT)
    return dict(head=hc, mouth=(hc[0] + r * 0.8 * f, hc[1] + 24 * s))


def alex_front(d, x, yb, s=1.0, look=(0, 0), eyes="wide", mouth="flat", breath=0.0, older=False, back=False):
    ow = max(2, int(3 * s)); jk = (44, 52, 70) if older else HOOD
    d.rounded_rectangle([x - 200 * s, yb - 330 * s, x + 200 * s, yb + 60 * s], radius=int(90 * s), fill=jk, outline=OUT, width=ow)
    if not older and not back:
        d.ellipse([x - 120 * s, yb - 360 * s, x + 120 * s, yb - 270 * s], fill=HOOD_D, outline=OUT, width=ow)
        for sg in (-1, 1): d.line([(x + sg * 40 * s, yb - 280 * s), (x + sg * 46 * s, yb - 160 * s)], fill=(230, 226, 214), width=int(8 * s))
    hy = yb - 330 * s - 120 * s + breath * 6 * s; r = 116 * s
    d.rectangle([x - 40 * s, hy + 60 * s, x + 40 * s, yb - 320 * s], fill=SKIN, outline=OUT, width=ow)
    d.ellipse([x - r * 0.95, hy - r, x + r * 0.95, hy + r * 1.05], fill=SKIN, outline=OUT, width=ow)
    if back:
        curls(d, x, hy - 10 * s, r * 1.0, s, top_only=False); d.ellipse([x - r * 0.9, hy - r * 0.95, x + r * 0.9, hy + r * 0.8], fill=HAIR)
        return dict(head=(x, hy))
    curls(d, x, hy - 14 * s, r * 1.05, s, seed=5)
    d.chord([x - r * 0.97, hy - r * 1.08, x + r * 0.97, hy + r * 0.05], 180, 360, fill=HAIR)
    for sg in (-1, 1):
        d.ellipse([x + sg * r * 0.95 - 16 * s, hy - 10 * s, x + sg * r * 0.95 + 16 * s, hy + 40 * s], fill=SKIN, outline=OUT, width=ow)
    lx, ly = look
    for sg in (-1, 1):
        ex = x + sg * 44 * s; ey = hy + 14 * s
        if eyes == "wide":
            d.ellipse([ex - 22 * s, ey - 21 * s, ex + 22 * s, ey + 21 * s], fill=(242, 240, 232), outline=OUT, width=ow)
            d.ellipse([ex - 7 * s + lx * 10 * s, ey - 7 * s + ly * 9 * s, ex + 7 * s + lx * 10 * s, ey + 7 * s + ly * 9 * s], fill=OUT)
            d.line([(ex - sg * 26 * s, ey - 44 * s), (ex + sg * 16 * s, ey - 34 * s)], fill=HAIR, width=int(9 * s))
        elif eyes == "closed":
            d.arc([ex - 16 * s, ey - 10 * s, ex + 16 * s, ey + 10 * s], 0, 180, fill=OUT, width=int(5 * s))
            d.line([(ex - 18 * s, ey - 32 * s), (ex + 18 * s, ey - 32 * s)], fill=HAIR, width=int(8 * s))
        else:
            d.ellipse([ex - 8 * s + lx * 6 * s, ey - 11 * s, ex + 8 * s + lx * 6 * s, ey + 11 * s], fill=OUT)
            d.line([(ex - 20 * s, ey - 34 * s), (ex + 20 * s, ey - 34 * s)], fill=HAIR, width=int(8 * s))
    d.line([(x, hy + 22 * s), (x - 10 * s, hy + 52 * s), (x + 6 * s, hy + 54 * s)], fill=(108, 70, 52), width=int(5 * s))
    my = hy + 80 * s
    if mouth == "o":
        d.ellipse([x - 14 * s, my - 12 * s, x + 14 * s, my + 18 * s], fill=(50, 22, 26), outline=OUT, width=ow)
    elif mouth == "grit":
        d.rounded_rectangle([x - 30 * s, my - 8 * s, x + 30 * s, my + 10 * s], radius=int(4 * s), fill=(230, 226, 214), outline=OUT, width=ow)
    else:
        d.line([(x - 22 * s, my), (x + 22 * s, my + 2 * s)], fill=OUT, width=int(5 * s))
    if older:
        d.arc([x - r * 0.8, hy - r * 0.2, x + r * 0.8, hy + r * 1.05], 20, 160, fill=(40, 28, 24), width=int(12 * s))
    return dict(head=(x, hy), mouth=(x, my))


def alex_head_side(d, x, y, s=1.0, f=1):
    ow = max(2, int(3 * s)); r = 40 * s
    d.ellipse([x - r, y - r, x + r, y + r], fill=SKIN, outline=OUT, width=ow)
    curls(d, x - 4 * s * f, y - 4 * s, r * 1.02, s, arc=(math.pi * 0.85, math.pi * 1.72) if f > 0 else (math.pi * 1.28, math.pi * 2.15))
    d.ellipse([x - r * 0.9 * f - 20 * s, y - 26 * s, x - r * 0.9 * f + 20 * s, y + 18 * s], fill=HAIR)
    nx = x + r * 0.95 * f
    d.polygon([(nx, y - 4 * s), (nx + 11 * s * f, y + 10 * s), (nx, y + 14 * s)], fill=SKIN, outline=OUT)
    ex = x + r * 0.45 * f; d.ellipse([ex - 4 * s, y - 6 * s, ex + 4 * s, y + 6 * s], fill=OUT)


def girl_head(d, x, y, s=1.0, f=-1, mouth="flat", kiss=False):
    ow = max(2, int(3 * s)); r = 40 * s
    d.ellipse([x - r * 1.05, y - r * 1.05, x + r * 1.05, y + r * 1.9], fill=G_HAIR)  # cabelo longo
    d.ellipse([x - r, y - r, x + r, y + r], fill=G_SKIN, outline=OUT, width=ow)
    d.chord([x - r * 1.05, y - r * 1.1, x + r * 1.05, y + r * 0.3], 180, 360, fill=G_HAIR)
    d.ellipse([x - r * 0.75 * f - r * 0.5, y - r * 0.7, x - r * 0.75 * f + r * 0.5, y + r * 1.7], fill=G_HAIR)
    ex = x + r * 0.5 * f
    if kiss: d.arc([ex - 7 * s, y - 4 * s, ex + 7 * s, y + 6 * s], 200, 340, fill=OUT, width=max(1, int(3 * s)))
    else: d.ellipse([ex - 4 * s, y - 6 * s, ex + 4 * s, y + 6 * s], fill=OUT)
    d.polygon([(x + r * 0.95 * f, y), (x + (r * 0.95 + 10 * s) * f, y + 12 * s), (x + r * 0.95 * f, y + 16 * s)], fill=G_SKIN)
    mx = x + r * 0.7 * f
    if mouth == "o": d.ellipse([mx - 9 * s, y + 20 * s, mx + 9 * s, y + 38 * s], fill=(60, 20, 24), outline=OUT)
    else: d.line([(mx - 8 * s, y + 26 * s), (mx + 6 * s, y + 26 * s)], fill=(150, 60, 60), width=max(1, int(4 * s)))


def creature(img, x, yf, s=1.0, t=0.0, eyes=1.0, mouth=0.0, turn=0.0, hop=0.0, leap=0.0, alpha=1.0, sink=0.0, peek=None):
    """criatura pequena, pálida, careca, orelhas pontudas, olhos vermelhos. Agachada, de frente.
    mouth 0..1 (abre e mostra dentinhos); turn -1..1 (gira a cabeça); hop 0..1 (salto); leap 0..1 (bote, corpo esticado)
    sink 0..1 afunda na terra; peek = y acima do qual aparece (só a cabeça por trás de algo)"""
    cw, ch = int(700 * s), int(800 * s)
    lay = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    cx = cw / 2; fy = ch - 60 * s
    ow = max(2, int(4 * s)); A = int(255 * alpha)
    breath = math.sin(t * 5) * 4 * s
    up = hop * 120 * s
    bx, by = cx, fy - 170 * s - up + breath * 0.5
    st = leap
    # pernas dobradas (joelhos altos)
    for sg in (-1, 1):
        hip = (bx + sg * 50 * s, by + 40 * s)
        knee = (bx + sg * (130 + 40 * st) * s, by - (40 - 120 * st) * s - hop * 30 * s)
        foot = (bx + sg * (110 + 60 * st) * s, fy - up * 0.4 + st * 60 * s)
        for p0, p1, w in ((hip, knee, 30 * s), (knee, foot, 24 * s)):
            d.line([p0, p1], fill=OUT + (A,), width=int(w + 2 * ow)); d.line([p0, p1], fill=PALE_D + (A,), width=int(w))
            for p in (p0, p1): d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=PALE_D + (A,))
        for k in range(3):
            d.line([foot, (foot[0] + sg * (10 + k * 16) * s, foot[1] + 10 * s)], fill=OUT + (A,), width=max(2, int(6 * s)))
    # tronco curvado, costelas
    d.polygon([(bx - 70 * s, by - 150 * s), (bx + 70 * s, by - 150 * s), (bx + 52 * s, by + 60 * s), (bx - 52 * s, by + 60 * s)], fill=PALE + (A,), outline=OUT + (A,))
    d.ellipse([bx - 52 * s, by + 20 * s, bx + 52 * s, by + 80 * s], fill=PALE_D + (A,), outline=OUT + (A,))
    for k in range(4):
        yy = by - 80 * s + k * 26 * s
        d.arc([bx - 58 * s, yy - 14 * s, bx + 58 * s, yy + 24 * s], 200, 340, fill=PALE_D + (A,), width=max(1, int(4 * s)))
    # braços longos até o chão (ou para frente no bote)
    for sg in (-1, 1):
        sh = (bx + sg * 80 * s, by - 110 * s)
        if st > 0: hand = (bx + sg * (150 + 80 * st) * s, by - (130 + 210 * st) * s)
        else: hand = (bx + sg * 150 * s, fy - 10 * s - up * 0.6)
        el = ((sh[0] + hand[0]) / 2 + sg * 40 * s, (sh[1] + hand[1]) / 2 - 20 * s * (1 - st))
        for p0, p1, w in ((sh, el, 22 * s), (el, hand, 18 * s)):
            d.line([p0, p1], fill=OUT + (A,), width=int(w + 2 * ow)); d.line([p0, p1], fill=PALE + (A,), width=int(w))
        for k in range(4):  # dedos compridos
            a = (-0.9 + k * 0.5) if st == 0 else (-2.3 + k * 0.35 + (0 if sg > 0 else 0))
            L = 46 * s
            d.line([hand, (hand[0] + math.cos(a) * L * sg + sg * 6 * s, hand[1] + math.sin(a) * L * (1 if st == 0 else 1))], fill=OUT + (A,), width=max(2, int(7 * s)))
    # cabeça grande
    hx = bx + turn * 30 * s; hy = by - 210 * s; r = 92 * s
    for sg in (-1, 1):  # orelhas pontudas
        ex0 = hx + sg * r * 0.85
        d.polygon([(ex0, hy - 20 * s), (ex0 + sg * 90 * s, hy - 90 * s + turn * sg * 10 * s), (ex0 - sg * 6 * s, hy + 30 * s)], fill=PALE + (A,), outline=OUT + (A,))
    d.ellipse([hx - r, hy - r * 1.05, hx + r, hy + r * 0.95], fill=PALE + (A,), outline=OUT + (A,), width=ow)
    d.chord([hx - r, hy - r * 1.05, hx + r, hy + r * 0.95], 300, 60, fill=PALE_D + (A,))
    d.ellipse([hx - r, hy - r * 1.05, hx + r, hy + r * 0.95], outline=OUT + (A,), width=ow)
    # sobrancelhas fundas
    fx = hx + turn * 40 * s
    for sg in (-1, 1):
        d.line([(fx + sg * 70 * s, hy - 40 * s), (fx + sg * 14 * s, hy - 8 * s)], fill=(110, 110, 116, A), width=max(2, int(10 * s)))
        d.ellipse([fx + sg * 38 * s - 26 * s, hy - 26 * s, fx + sg * 38 * s + 26 * s, hy + 18 * s], fill=(40, 20, 24, A))
    # boca larga
    my = hy + 50 * s; mw = 54 * s; mo = mouth * 46 * s
    if mouth > 0.05:
        d.ellipse([fx - mw, my - 6 * s, fx + mw, my + mo], fill=(30, 6, 10, A), outline=OUT + (A,))
        for k in range(7):
            tx = fx - mw * 0.8 + k * mw * 1.6 / 6
            d.polygon([(tx - 6 * s, my - 2 * s), (tx + 6 * s, my - 2 * s), (tx, my + 16 * s)], fill=(236, 230, 200, A))
            d.polygon([(tx - 6 * s, my + mo - 2 * s), (tx + 6 * s, my + mo - 2 * s), (tx, my + mo - 16 * s)], fill=(236, 230, 200, A))
    else:
        d.arc([fx - mw, my - 30 * s, fx + mw, my + 14 * s], 20, 160, fill=OUT + (A,), width=max(2, int(5 * s)))
    # sombreado: escurece de cima para baixo + tom azulado (luz da lua)
    g = np.linspace(1.0, 0.42, ch)[:, None, None].astype(np.float32)
    arr = np.asarray(lay).astype(np.float32); arr[..., :3] *= g * np.array([0.86, 0.88, 1.0], np.float32)
    lay = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(lay)
    if peek is not None:
        m = Image.new("L", lay.size, 0); ImageDraw.Draw(m).rectangle([0, 0, cw, peek - (yf - ch + 60 * s)], fill=255)
        lay.putalpha(Image.fromarray(np.minimum(np.asarray(lay.split()[3]), np.asarray(m))))
    if sink > 0:
        cut = fy - sink * 700 * s
        a = np.asarray(lay.split()[3]).copy(); a[int(max(0, cut)):, :] = 0; lay.putalpha(Image.fromarray(a))
        lay = lay.transform(lay.size, Image.AFFINE, (1, 0, 0, 0, 1, -sink * 700 * s))
    # olhos vermelhos (brilho)
    if eyes > 0:
        gl = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); dg = ImageDraw.Draw(gl)
        ey = hy - 4 * s + (sink * 700 * s if sink > 0 else 0)
        if not (sink > 0 and ey > fy - 10 * s):
            for sg in (-1, 1):
                ex = fx + sg * 38 * s
                dg.ellipse([ex - 34 * s, ey - 26 * s, ex + 34 * s, ey + 26 * s], fill=(255, 20, 20, int(200 * eyes * alpha)))
            gl = gl.filter(ImageFilter.GaussianBlur(10 * s))
            lay = Image.alpha_composite(lay, gl); dl = ImageDraw.Draw(lay)
            for sg in (-1, 1):
                ex = fx + sg * 38 * s
                dl.ellipse([ex - 15 * s, ey - 11 * s, ex + 15 * s, ey + 11 * s], fill=(255, 50, 36, int(255 * eyes * alpha)))
                dl.ellipse([ex - 3 * s, ey - 9 * s, ex + 3 * s, ey + 9 * s], fill=(30, 0, 0, int(255 * eyes * alpha)))
                dl.ellipse([ex - 9 * s, ey - 7 * s, ex - 5 * s, ey - 3 * s], fill=(255, 220, 200, int(220 * eyes * alpha)))
    ox, oy = x - cw / 2, yf - ch + 60 * s
    if leap > 0:
        lay = lay.rotate(-28 * leap, resample=Image.BICUBIC, center=(cx, fy - 200 * s))
    img.paste(lay, (int(ox), int(oy)), lay)
    return dict(head=(ox + hx, oy + hy), eyes=(ox + fx, oy + hy - 4 * s))


def breath_puff(img, x, y, k, s=1.0, f=1):
    """vapor da respiração no frio; k 0..1 ciclo"""
    if k <= 0 or k >= 1: return
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for j in range(5):
        u = k - j * 0.08
        if u <= 0: continue
        px = x + f * u * 160 * s + j * 6 * s; py = y - u * 50 * s; r = (14 + u * 50) * s
        d.ellipse([px - r, py - r * 0.7, px + r, py + r * 0.7], fill=(200, 210, 235, int(120 * (1 - u))))
    lay = lay.filter(ImageFilter.GaussianBlur(8 * s)); img.paste(lay, (0, 0), lay)


def fog(img, t, seed, y0, y1, n=12, a=55, col=(120, 124, 170), speed=1.0):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    rng = random.Random(seed)
    for i in range(n):
        sp = rng.uniform(15, 45) * speed; x = (rng.uniform(0, W) + t * sp) % (W + 600) - 300
        y = rng.uniform(y0, y1) + math.sin(t * 0.6 + i) * 20; r = rng.uniform(100, 240)
        d.ellipse([x - r * 2, y - r * 0.45, x + r * 2, y + r * 0.45], fill=col + (int(a * rng.uniform(0.5, 1)),))
    lay = lay.filter(ImageFilter.GaussianBlur(36)); img.paste(lay, (0, 0), lay)


# ---------------- quadro ----------------
BG = {}


def getbg(name):
    if name not in BG:
        f = dict(lot=bg_lot, road=bg_road, gate=bg_gate, inter=bg_interior)[name]
        b, e = f(); BG[name] = (b, e)
        BG[name + "_blur"] = add(b, e.point(lambda v: int(v * 0.6))).filter(ImageFilter.GaussianBlur(10))
        if name == "lot": BG["fg"] = fg_lot()
    return BG[name]


CARX = 700
TRUNK = GY - 232


def scene_frame(sc, lt, fi):
    sid = sc["id"]; dur = sc["dur"]; T = sc["t0"] + lt
    shake = (0, 0); flash = 0.0; red = 0.0; capy = 1500; overlay = []; top = None
    bgname = {"s02": "road", "s15": "road", "s03": "gate", "s16": "inter"}.get(sid, "lot")
    close = sid in ("s00", "s10", "s12")
    if sid == "s01" and (lt >= wt(sc, "ALEXANDRE") - 0.15 or lt < 1.4): close = True
    if sid == "s07" and wt(sc, "OLHOU") - 0.2 <= lt < wt(sc, "NADA.") - 0.1: close = True
    if sid == "s08" and lt >= wt(sc, "VIU.") - 0.05: close = True
    if sid == "s13" and lt >= wt(sc, "PULOU") - 0.05: close = True
    if sid == "s15" and lt >= wt(sc, "NAMORADA") - 0.2: bgname = "lot"
    b, e = getbg(bgname)
    if close: img = BG[bgname + "_blur"].copy(); em = None
    else: img = b.copy(); em = e.copy()
    d = ImageDraw.Draw(img)
    fogy = (1500, 1900)
    if sid == "s00":
        cam = key(lt, [(0, (675, 1050, 1.25)), (dur, (675, 1020, 1.45))])
        creature(img, 675, 1900, s=2.9, t=T, eyes=1.0, mouth=0.35 + 0.2 * math.sin(lt * 20))
        shake = (math.sin(lt * 70) * 14, math.cos(lt * 55) * 10); flash = max(0, 0.7 - lt * 3); red = 0.3
        top = "OLHOS VERMELHOS…"; capy = 1600
    elif sid == "s01" and lt < 1.4:
        # gancho: a criatura já na tela desde o 1º quadro, com a voz
        cam = key(lt, [(0, (675, 1080, 1.45)), (1.4, (675, 1040, 1.25))])
        creature(img, 675, 1900, s=2.9, t=T, eyes=1.0, mouth=0.35 + 0.25 * abs(math.sin(lt * 9)))
        k = max(0, 1 - lt / 0.7); shake = (math.sin(lt * 70) * 16 * k, math.cos(lt * 55) * 12 * k)
        flash = 0.6 if lt < 0.05 else 0; red = 0.3; capy = 1640
    elif sid == "s01":
        ta = wt(sc, "ALEXANDRE")
        if lt < ta - 0.15:
            creature(img, 300, GY + 10, s=0.55, t=T, eyes=1.0, peek=TRUNK + 30)
            car_side(img, em, CARX, GY)
            cam = key(lt, [(1.4, (680, 1450, 1.05)), (ta - 0.15, (300, 1480, 2.6))])
        else:
            k = lt - ta
            alex_front(d, 675, 1750, s=1.6, eyes="wide", mouth="o", look=(-0.8, 0))
            cam = key(k, [(0, (675, 1250, 1.5)), (dur - ta, (675, 1220, 1.75))]); red = 0.12
            flash = 0.25 if k < 0.08 else 0
        capy = 1560
    elif sid == "s02":
        x = lerp(100, 1150, lt / dur)
        cs = 0.75
        def ppl(dd, x=x):
            alex_head = (x + 60 * cs, GY + 120 - 300 * cs)
            dd.ellipse([alex_head[0] - 30, alex_head[1] - 30, alex_head[0] + 30, alex_head[1] + 30], fill=(10, 10, 16))
            dd.ellipse([x - 40 * cs - 28, GY + 120 - 296 * cs - 28, x - 40 * cs + 28, GY + 120 - 296 * cs + 28], fill=(14, 10, 14))
        car_side(img, em, x, 1930, s=cs, head=1.0, tail=0.6, drive=lt * 3, people=None)
        cam = (x + 60, 1640, lerp(1.2, 1.5, lt / dur))
        overlay.append(("ANGATUBA • INTERIOR DE SP", 260)); capy = 1560
    elif sid == "s03":
        k = ease(lt / dur)
        cam = (675, lerp(1300, 1250, k), lerp(1.05, 1.35, k))
        hx = 675; hy = lerp(1500, 1900, k); sp = lerp(40, 230, k)
        for sg in (-1, 1):
            em.paste(add(em, glow(None, hx + sg * sp, hy, lerp(40, 160, k), (255, 240, 200), 1.0)))
        beam = Image.new("RGB", (W, H)); ImageDraw.Draw(beam).polygon([(hx - sp, hy), (hx + sp, hy), (hx + sp * 3, H), (hx - sp * 3, H)], fill=(60, 58, 44))
        em.paste(add(em, beam.filter(ImageFilter.GaussianBlur(30))))
        capy = 1560; fogy = (1350, 1700)
    elif sid == "s04":
        tf = wt(sc, "FARÓIS")
        cxp = lerp(-200, CARX, ease(min(1, lt / (tf - 0.3)))) if lt < tf else CARX
        hd = 1.0 if lt < tf + 0.1 else 0.0
        car_side(img, em, cxp, GY, head=hd, tail=hd * 0.6, drive=cxp / 120)
        cam = key(lt, [(0, (560, 1450, 1.25)), (dur, (700, 1420, 1.45))])
        if lt > tf + 0.1: overlay.append(("", 0))
        capy = 1560
    elif sid in ("s05", "s06"):
        if sid == "s05":
            tb = wt(sc, "BATIDAS"); knocks = [tb, tb + 0.32]; whip = tb - 0.25
            sep = 0.0
        else:
            knocks = [wt(sc, "TOC,"), wt(sc, "TOC.")]; whip = wt(sc, "TOC,") - 0.35
            sep = 1.0
        def ppl(dd, sep=sep, lt=lt):
            g = CARX + 118 - 18 * sep; a = CARX + 42 - 10 * sep
            alex_head_side(dd, a + 8 * (1 - sep), GY - 288, 0.85, f=1 if sep < 0.5 else -1)
            girl_head(dd, g, GY - 286, s=0.85, f=-1 if sep < 0.5 else -1, kiss=sep < 0.5)
        jolt = 0.0
        for kt in knocks:
            if kt <= lt < kt + 0.18: jolt = 1 - (lt - kt) / 0.18
        car_side(img, em, CARX, GY, people=[ppl], jolt=jolt)
        if lt < whip: cam = key(lt, [(0, (CARX + 70, 1420, 2.7)), (whip, (CARX + 60, 1430, 3.0))])
        else: cam = key(lt - whip, [(0, (CARX - 200, 1520, 2.6)), (0.25, (360, 1560, 2.5)), (dur, (360, 1560, 2.75))])
        for kt in knocks:
            if kt <= lt < kt + 0.25: k = 1 - (lt - kt) / 0.25; shake = (math.sin(lt * 90) * 16 * k, math.cos(lt * 77) * 12 * k)
        capy = 1600
    elif sid == "s07":
        to = wt(sc, "OLHOU"); tn = wt(sc, "NADA.")
        if lt < to - 0.2:
            k = clamp(lt / 1.0); dr = ease(k)
            ax = lerp(CARX + 160, CARX + 470, ease(clamp((lt - 0.6) / 1.8)))
            car_side(img, em, CARX, GY, door=dr * (1 - ease(clamp((lt - 2.6) / 0.4))))
            r = alex_side(d, ax, GY, s=0.82, f=1, phase=lt * 1.1, walk=1.0 if 0.6 < lt < 2.4 else 0.0)
            breath_puff(img, r["mouth"][0], r["mouth"][1], (lt % 1.4) / 1.0, 0.8)
            cam = key(lt, [(0, (CARX + 250, 1420, 1.7)), (to - 0.2, (CARX + 420, 1400, 1.9))])
        elif lt < tn - 0.1:
            k = lt - to
            lx = math.sin(k * 2.2) * 1.0
            r = alex_front(d, 675, 1780, s=1.5, eyes="dot", look=(lx, 0), breath=math.sin(k * 3))
            breath_puff(img, r["mouth"][0], r["mouth"][1], (k % 1.3) / 1.0, 1.5, f=1 if lx > 0 else -1)
            cam = key(k, [(0, (675, 1300, 1.45)), (tn - to, (675, 1280, 1.6))])
        else:
            k = lt - tn
            car_side(img, em, CARX, GY)
            cam = key(k, [(0, (330, 1500, 2.2)), (dur - tn, (300, 1520, 2.4))])
        capy = 1600
    elif sid == "s08":
        tv = wt(sc, "VIU.")
        if lt < tv - 0.05:
            # vira devagar e volta para a traseira — silêncio crescente
            car_side(img, em, CARX, GY)
            ax = CARX + 470 - 120 * ease(clamp((lt - 0.5) / (tv - 0.5)))
            f = 1 if lt < 0.9 else -1
            alex_side(d, ax, GY, s=0.82, f=f, phase=lt * 0.8, walk=1.0 if lt > 0.9 else 0.0)
            cam = key(lt, [(0, (CARX + 420, 1400, 1.9)), (tv, (CARX + 300, 1400, 2.3))])
        else:
            k = lt - tv
            creature(img, 675, 1980, s=3.1, t=T, eyes=1.0, mouth=0.15 + 0.1 * math.sin(k * 30))
            cam = key(k, [(0, (675, 1060, 1.65)), (0.25, (675, 1060, 1.3)), (dur - tv, (675, 1060, 1.42))])
            if k < 0.8: kk = 1 - k / 0.8; shake = (math.sin(k * 95) * 30 * kk, math.cos(k * 81) * 24 * kk)
            flash = 0.9 if k < 0.06 else (0.4 if k < 0.14 else 0); red = 0.45 * max(0, 1 - k / 1.2)
            capy = 1640
    elif sid == "s09":
        tp = wt(sc, "PULINHOS"); hop = 0.0
        for h0 in (tp - 0.2, tp + 0.35, 0.6):
            u = (lt - h0) / 0.38
            if 0 <= u <= 1: hop = math.sin(u * math.pi)
        car_side(img, em, CARX, GY)
        creature(img, 215, GY + 10, s=0.62, t=T, eyes=1.0, hop=hop)
        alex_side(d, 1130, GY, s=0.82, f=-1, stop=1.0)
        cam = key(lt, [(0, (700, 1450, 1.2)), (wt(sc, "UMA"), (420, 1500, 1.9)), (dur, (300, 1520, 2.5))])
        capy = 1620
    elif sid == "s10":
        alex_front(d, 675, 1760, s=1.55, eyes="wide", mouth="grit", look=(-0.9, 0.1))
        cam = key(lt, [(0, (675, 1280, 1.45)), (dur, (675, 1220, 1.95))])
        shake = (math.sin(lt * 50) * 3, 0); capy = 1620
    elif sid == "s11":
        w = ease(clamp(lt / 1.2))
        tg = wt(sc, "GRITOU")
        def ppl(dd, w=w, lt=lt):
            girl_head(dd, CARX + 100 + 40 * w, GY - 300 - 20 * w, s=0.95, f=1, mouth="o" if lt > tg else "flat")
        car_side(img, em, CARX, GY, people=[ppl], win=w)
        creature(img, 215, GY + 10, s=0.62, t=T, eyes=1.0, turn=0.6 * ease(clamp((lt - tg) / 0.4)))
        cam = key(lt, [(0, (CARX + 100, 1420, 2.4)), (tg, (CARX + 120, 1400, 2.6)), (tg + 0.4, (500, 1450, 1.5)), (dur, (480, 1460, 1.6))])
        capy = 1620
    elif sid == "s12":
        tv = wt(sc, "VIROU"); tc = wt(sc, "CHIOU"); tm = wt(sc, "MORDEU")
        turn = lerp(-0.9, 0.0, ease(clamp((lt - tv) / 0.35)))
        mouth = 0.0
        if lt > tc: mouth = 1.0 if lt < tm - 0.1 else 0.0
        if lt > tm: mouth = abs(math.sin((lt - tm) * 9)) if lt < tm + 1.2 else 0.25
        creature(img, 675, 1900, s=2.6, t=T, eyes=1.0, mouth=mouth, turn=turn)
        cam = key(lt, [(0, (675, 1100, 1.25)), (tc, (675, 1100, 1.4)), (tc + 0.2, (675, 1150, 1.7)), (dur, (675, 1150, 1.85))])
        if tc <= lt < tc + 0.5: k = 1 - (lt - tc) / 0.5; shake = (math.sin(lt * 80) * 18 * k, math.cos(lt * 66) * 12 * k)
        if tc <= lt < tc + 0.08: flash = 0.35
        red = 0.15 if lt > tc else 0; capy = 1660
    elif sid == "s13":
        tp = wt(sc, "PULOU"); tj = wt(sc, "ALEXANDRE")
        if lt < tp - 0.05:
            push = ease(clamp((lt - 0.4) / 1.2))
            def ppl(dd, push=push):
                if push < 0.8: girl_head(dd, CARX + 140 - 60 * push, GY - 300 + 30 * push, s=0.95, f=1, mouth="o")
            car_side(img, em, CARX, GY, people=[ppl], win=1.0, door=1.0 - ease(clamp((lt - 1.8) / 0.4)))
            alex_side(d, CARX + 330, GY, s=0.82, f=-1, arms_up=0.6 * push * (1 - push) * 4 if push < 1 else 0, stop=0.3)
            crouch = 1 - ease(clamp((lt - (tp - 0.6)) / 0.5))
            creature(img, 215 + 20 * (1 - crouch), GY + 10, s=0.62, t=T, eyes=1.0, mouth=0.3)
            cam = key(lt, [(0, (CARX + 150, 1440, 1.5)), (tp - 0.6, (CARX - 50, 1460, 1.5))])
        else:
            k = lt - tp
            sc_ = lerp(2.0, 4.6, ease(clamp(k / 0.6)))
            creature(img, 675, 1700 + 600 * ease(clamp(k / 0.6)), s=sc_, t=T, eyes=1.0, mouth=1.0, leap=0.4)
            cam = (675, 1150, 1.3)
            kk = max(0, 1 - k / 0.9); shake = (math.sin(k * 95) * 34 * kk, math.cos(k * 77) * 26 * kk)
            flash = 0.85 if k < 0.06 else (0.3 if k < 0.16 else 0); red = 0.4 * kk
        capy = 1640
    elif sid == "s14":
        tb = sc["words"][0][1] - sc["t0"]; ta = wt(sc, "ATRAVESSOU"); tc = wt(sc, "CAIU"); tf = wt(sc, "AFUNDOU")
        car_side(img, em, CARX, GY, win=1.0)
        ax = CARX + 330
        # trajeto: sai da traseira, atravessa o Alexandre, cai do outro lado
        u = ease(clamp((lt - (ta - 0.3)) / max(0.4, tc - ta + 0.5)))
        cx_ = lerp(215, 1180, u); cy_ = GY + 10 - math.sin(u * math.pi) * 260
        ghost = 0.45 if 0.55 < u < 0.82 else 1.0
        sink = ease(clamp((lt - tf) / 1.0))
        r = alex_side(d, ax, GY, s=0.82, f=-1, stop=1.0)
        if u < 0.7: creature(img, cx_, cy_, s=0.62, t=T, eyes=1.0, mouth=0.8 * (u > 0), leap=0.8 * math.sin(u * math.pi) if 0 < u < 1 else 0, alpha=ghost)
        else:
            img2 = img; creature(img2, cx_, cy_, s=0.62, t=T, eyes=1.0, leap=0.8 * math.sin(u * math.pi) if u < 1 else 0, alpha=ghost, sink=sink)
            if sink > 0:
                dd = ImageDraw.Draw(img); dd.ellipse([cx_ - 90, GY - 4, cx_ + 90, GY + 22], fill=(14, 12, 14))
        cam = key(lt, [(0, (CARX + 250, 1440, 1.6)), (ta, (CARX + 250, 1440, 1.6)), (tc, (900, 1460, 1.5)), (tf, (1100, 1560, 2.1)), (dur, (1150, 1600, 2.5))])
        if ta - 0.1 <= lt < ta + 0.25: flash = 0.25
        capy = 1600; fogy = (1600, 1800)
    elif sid == "s15":
        tA = wt(sc, "NAMORADA")
        if lt < tA - 0.2:
            x = lerp(400, 1700, ease(lt / (tA - 0.2)) ** 1.3)
            car_side(img, em, x, 1930, s=0.75, head=1.0, tail=1.0, drive=lt * 8)
            cam = key(lt, [(0, (600, 1650, 1.3)), (tA - 0.2, (1000, 1650, 1.3))])
        else:
            k = lt - tA
            # terreno vazio, só marcas de pneu e a terra mexida
            d.line([(300, GY + 10), (1350, GY - 4)], fill=(22, 20, 24), width=10)
            d.ellipse([1090, GY - 4, 1270, GY + 22], fill=(14, 12, 14))
            cam = key(k, [(0, (900, 1480, 1.3)), (dur - tA, (1100, 1560, 1.9))])
        capy = 1600
    elif sid == "s16":
        tb = wt(sc, "BATE"); tt = wt(sc, "ALEXANDRE", nth=0)
        knocks = [tb + 0.3, tb + 0.6]
        r = alex_front(d, 675, 1980, s=1.55, eyes="closed" if lt > tt else "dot", mouth="flat", older=True, look=(0, 0), breath=math.sin(lt * 2))
        if lt > tt - 0.3:
            a = ease(clamp((lt - tt + 0.3) / 1.0))
            creature(img, 900, 1240, s=0.5, t=T, eyes=a, peek=1080)
        # volante e painel
        d.ellipse([340, 1560, 1010, 2160], outline=(16, 16, 20), width=50)
        d.rectangle([0, 2100, W, H], fill=(12, 12, 16))
        cam = key(lt, [(0, (675, 1300, 1.3)), (tb, (675, 1300, 1.45)), (tt, (700, 1250, 1.5)), (dur, (760, 1150, 1.9))])
        for kt in knocks:
            if kt <= lt < kt + 0.22: k = 1 - (lt - kt) / 0.22; shake = (math.sin(lt * 90) * 18 * k, math.cos(lt * 70) * 12 * k)
        if lt < 2.5: overlay.append(("5 ANOS DEPOIS", 300))
        capy = 1620; fogy = None
    elif sid == "s17":
        creature(img, 300, GY + 10, s=0.55, t=T, eyes=1.0, peek=TRUNK + 30)
        car_side(img, em, CARX, GY)
        cam = key(lt, [(0, (600, 1470, 1.4)), (dur, (300, 1480, 2.6))])
        capy = 1600
    if bgname == "lot" and not close:
        fog(img, T, 4, *fogy, a=50)
        if sid not in ("s00",): img.paste(BG["fg"], (0, 0), BG["fg"])
    elif bgname == "gate":
        fog(img, T, 6, 1350, 1800, a=45)
    cx, cy, z = cam
    x0, y0, cw, ch = cam_rect(cx + shake[0], cy + shake[1], z)
    box = (int(x0), int(y0), int(x0 + cw), int(y0 + ch))
    out = np.asarray(img.crop(box).resize((OW, OH), Image.BILINEAR), np.float32)
    if em is not None:
        out = out + np.asarray(em.crop(box).resize((OW, OH), Image.BILINEAR), np.float32) * 0.65
    out = out * GRADE * VIG + GRAIN[fi % 6]
    if red: out[..., 0] += 50 * red; out[..., 1:] *= (1 - red * 0.5)
    out = out * (1 + flash) + flash * 130
    if sc.get("_dip") and lt < 0.2: out *= lerp(0.15, 1, ease(lt / 0.2))
    frame = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    dd = ImageDraw.Draw(frame)
    for txt, y in overlay:
        if txt: dd.text((OW / 2, y), txt, font=F_T, fill=(230, 232, 245), anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0))
    if top:
        dd.text((OW / 2, 1600), top, font=F_N, fill=(255, 255, 255), anchor="mm", stroke_width=7, stroke_fill=(0, 0, 0))
    captions(frame, sc, lt, capy)
    return frame


def prep(i):
    sc = TL[i]; sc["_dip"] = sc["id"] in ("s16",)


def render_scene(i):
    sc = TL[i]; prep(i)
    f0 = round(sc["t0"] * FPS); f1 = round((sc["t0"] + sc["dur"]) * FPS)
    os.makedirs("out", exist_ok=True); tmp = f"out/{sc['id']}.tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        p.stdin.write(scene_frame(sc, fi / FPS - sc["t0"], fi).tobytes())
    p.stdin.close(); p.wait()
    if p.returncode == 0: os.replace(tmp, f"out/{sc['id']}.mp4")
    return sc["id"], f1 - f0


if __name__ == "__main__":
    if sys.argv[1] == "still":
        os.makedirs("test", exist_ok=True)
        for a in sys.argv[2:]:
            sid, lt = a.split("@"); i = [s["id"] for s in TL].index(sid); prep(i)
            scene_frame(TL[i], float(lt), 0).save(f"test/{sid}_{lt}.jpg", quality=80)
    elif sys.argv[1] == "tl":
        for s in TL: print(s["id"], round(s["t0"], 2), round(s["dur"], 2))
        print("TOTAL", round(TOTAL, 2))
    elif sys.argv[1] == "all":
        from multiprocessing import Pool
        idx = sorted(range(len(TL)), key=lambda i: -TL[i]["dur"])
        with Pool(int(sys.argv[2]) if len(sys.argv) > 2 else 2) as pool:
            for r_ in pool.imap_unordered(render_scene, idx): print(r_, flush=True)
