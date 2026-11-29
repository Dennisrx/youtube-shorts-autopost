"""Capa estilo "câmera de segurança" (referência aprovada pelo Dennis: A PISADEIRA 03:17).
Uso:
  python3 capa_template.py --cena quadro.jpg --hora 03:17 --titulo "A PISADEIRA" \
      --sub "PARALISIA DO SONO —|O PESADELO QUE TE IMOBILIZA" --data 2024/10/28 \
      --rodape "SLEEP PARALYSIS" --saida capa.jpg
--cena: quadro 1080x1920 do vídeo (sem legendas), com o personagem e a ameaça visíveis.
"""
import argparse, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

W, H = 1080, 1920
ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
POPPINS = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
RED = (235, 40, 40); RED_GLOW = (255, 60, 50); BLUE = (110, 170, 235)

# ---------- 7 segmentos ----------
SEG = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd",
       "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}


def seg_digit(d, x, y, w, h, t, ch, fill):
    """desenha um dígito de 7 segmentos com cantos chanfrados"""
    def hseg(xx, yy):
        d.polygon([(xx + t * .5, yy), (xx + w - t * .5, yy), (xx + w, yy + t * .5), (xx + w - t * .5, yy + t),
                   (xx + t * .5, yy + t), (xx, yy + t * .5)], fill=fill)

    def vseg(xx, yy, hh):
        d.polygon([(xx + t * .5, yy), (xx + t, yy + t * .5), (xx + t, yy + hh - t * .5), (xx + t * .5, yy + hh),
                   (xx, yy + hh - t * .5), (xx, yy + t * .5)], fill=fill)
    g = t * 0.25; half = (h - t) / 2
    s = SEG[ch]
    if "a" in s: hseg(x + g, y)
    if "g" in s: hseg(x + g, y + half)
    if "d" in s: hseg(x + g, y + 2 * half)
    if "f" in s: vseg(x - t * .5, y + t * .5 + g, half - g * 2)
    if "b" in s: vseg(x + w - t * .5, y + t * .5 + g, half - g * 2)
    if "e" in s: vseg(x - t * .5, y + half + t * .5 + g, half - g * 2)
    if "c" in s: vseg(x + w - t * .5, y + half + t * .5 + g, half - g * 2)


def clock(img, text, cx, cy, dh=230):
    dw = dh * 0.52; t = dh * 0.12; gap = dh * 0.20; colon = dh * 0.22
    total = sum(dw + gap for c in text if c != ":") + sum(colon + gap for c in text if c == ":") - gap
    lay = Image.new("L", img.size, 0); d = ImageDraw.Draw(lay)
    ghost = Image.new("L", img.size, 0); dg = ImageDraw.Draw(ghost)
    x = cx - total / 2; y = cy - dh / 2
    for c in text:
        if c == ":":
            r = t * 0.55
            for yy in (y + dh * 0.3, y + dh * 0.7):
                d.ellipse([x + colon / 2 - r, yy - r, x + colon / 2 + r, yy + r], fill=255)
            x += colon + gap
        else:
            seg_digit(dg, x, y, dw, dh, t, "8", 40)   # segmentos apagados ao fundo
            seg_digit(d, x, y, dw, dh, t, c, 255)
            x += dw + gap
    a = np.asarray(img).astype(float)
    m = np.asarray(lay, float)[..., None] / 255; mg = np.asarray(ghost, float)[..., None] / 255
    glow = np.asarray(lay.filter(ImageFilter.GaussianBlur(dh * 0.12)), float)[..., None] / 255
    glow2 = np.asarray(lay.filter(ImageFilter.GaussianBlur(dh * 0.35)), float)[..., None] / 255
    a = a * (1 - 0.6 * mg) + np.array([90, 15, 15]) * 0.6 * mg
    a = a + glow2 * np.array(RED_GLOW) * 0.55 + glow * np.array(RED_GLOW) * 0.9
    core = np.array([255, 90, 80]); a = a * (1 - m) + core * m
    # linhas de scan no relógio
    a[::4] *= 0.93
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def grade(scene):
    """grade azul-noite parecida com a referência"""
    s = scene.convert("RGB").resize((W, H), Image.LANCZOS)
    a = np.asarray(s).astype(float) / 255
    lum = a @ np.array([0.3, 0.59, 0.11])
    lum = np.clip((lum - 0.03) * 1.25, 0, 1) ** 0.9
    shadow = np.array([10, 18, 40]) / 255; mid = np.array([45, 70, 120]) / 255; hi = np.array([190, 210, 235]) / 255
    l = lum[..., None]
    col = np.where(l < 0.5, shadow + (mid - shadow) * (l / 0.5), mid + (hi - mid) * ((l - 0.5) / 0.5))
    col = col * 0.55 + a * 0.45 * np.array([0.7, 0.8, 1.05])  # mantém um pouco da cor original
    # olhos/brilhos vermelhos preservados
    red = (a[..., 0] > 0.55) & (a[..., 1] < 0.35)
    col[red] = a[red]
    out = Image.fromarray(np.clip(col * 255, 0, 255).astype(np.uint8))
    return ImageEnhance.Contrast(out).enhance(1.12)


def hud(d, data, rodape):
    f = ImageFont.truetype(MONO, 30); fs = ImageFont.truetype(MONO, 26)
    L = 70; m = 40; w = 5
    for (x, y, sx, sy) in [(m, m, 1, 1), (W - m, m, -1, 1), (m, H - m, 1, -1), (W - m, H - m, -1, -1)]:
        d.line([(x, y), (x + sx * L, y)], fill=RED, width=w); d.line([(x, y), (x, y + sy * L)], fill=RED, width=w)
    d.text((m + 30, m + 28), "REC • CAM 01", font=f, fill=RED)
    d.text((m + 30, m + 66), data, font=f, fill=RED)
    # sinal + bateria topo
    bx = W - m - 190
    for i in range(4):
        d.rectangle([bx + i * 14, m + 54 - i * 8, bx + i * 14 + 8, m + 62], fill=RED)
    d.rounded_rectangle([W - m - 110, m + 36, W - m - 40, m + 64], radius=4, outline=RED, width=3)
    d.rectangle([W - m - 104, m + 42, W - m - 62, m + 58], fill=RED); d.rectangle([W - m - 38, m + 44, W - m - 33, m + 56], fill=RED)
    # rodapé
    y = H - m - 70
    d.rounded_rectangle([m + 30, y, m + 90, y + 26], radius=4, outline=RED, width=3); d.rectangle([m + 36, y + 6, m + 70, y + 20], fill=RED)
    for i in range(4):
        d.rectangle([m + 110 + i * 12, y + 22 - i * 6, m + 116 + i * 12, y + 26], fill=RED)
    txt = f"MOTION DETECTED • SUSPENSE LEVEL: HIGH • {rodape}"
    while d.textlength(txt, font=fs) > W - 2 * m - 40 and fs.size > 16:
        fs = ImageFont.truetype(MONO, fs.size - 1)
    d.text((W / 2, H - m - 22), txt, font=fs, fill=RED, anchor="mm")


def make(cena, hora, titulo, sub, data, rodape, saida):
    img = grade(Image.open(cena))
    # escurece o topo para o texto respirar
    a = np.asarray(img).astype(float); yy = np.arange(H)[:, None, None]
    a *= np.clip(0.35 + (yy - 120) / 900, 0.35, 1.0)
    # vinheta
    xx = np.arange(W)[None, :, None]; r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H * .55) / (H / 1.6)) ** 2)
    a *= np.clip(1.15 - 0.45 * r ** 2, 0.45, 1)
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    img = clock(img, hora, W / 2, 300, dh=220)
    d = ImageDraw.Draw(img)
    # título vermelho enorme
    size = 210; f = ImageFont.truetype(ANTON, size)
    while d.textlength(titulo, font=f) > W - 110: size -= 4; f = ImageFont.truetype(ANTON, size)
    tl = Image.new("L", img.size); ImageDraw.Draw(tl).text((W / 2, 545), titulo, font=f, anchor="mm", fill=255)
    glow = np.asarray(tl.filter(ImageFilter.GaussianBlur(14)), float)[..., None] / 255
    a = np.asarray(img).astype(float) + glow * np.array([150, 10, 10]) * 0.8
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img)
    d.text((W / 2, 545), titulo, font=f, anchor="mm", fill=RED, stroke_width=3, stroke_fill=(120, 0, 0))
    # subtítulo azul (2 linhas, separadas por |)
    fsub = ImageFont.truetype(POPPINS, 44); y = 545 + size * 0.55 + 20
    for line in sub.split("|"):
        line = line.strip()
        fs = fsub
        while d.textlength(line, font=fs) > W - 120: fs = ImageFont.truetype(POPPINS, fs.size - 2)
        d.text((60, y), line, font=fs, fill=BLUE, stroke_width=2, stroke_fill=(5, 10, 25)); y += fs.size * 1.25
    hud(d, data, rodape)
    # leve granulado/scanlines de câmera
    a = np.asarray(img).astype(float)
    a += np.random.default_rng(3).normal(0, 5, a.shape[:2])[..., None]
    a[::3] *= 0.97
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(saida, quality=92)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--cena", required=True); p.add_argument("--hora", default="03:17")
    p.add_argument("--titulo", required=True); p.add_argument("--sub", default="")
    p.add_argument("--data", default="2024/10/28"); p.add_argument("--rodape", default="PARANORMAL")
    p.add_argument("--saida", default="capa.jpg")
    a = p.parse_args()
    make(a.cena, a.hora, a.titulo.upper(), a.sub.upper(), a.data, a.rodape.upper(), a.saida)
