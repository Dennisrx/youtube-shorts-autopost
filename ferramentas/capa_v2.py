"""Capa v2 (aprovada pelo Dennis em 29/11): estilo câmera de segurança, com o PROTAGONISTA visível
embaixo e a AMEAÇA no meio, versão mais assustadora. Gera 2 arquivos a partir de UMA cena 1080x1920:
  - capa_tiktok (1080x1440, 3:4 — o TikTok não corta)  = recorte y 480..1920 da cena
  - capa_youtube (1080x1920, 9:16)
Composição da cena (sem legendas): ameaça com a cabeça/olhos por volta de y≈1000-1150,
protagonista (de costas ou assustado) entre y≈1380 e 1920, topo (y<480) livre para texto.
Uso:
  python3 capa_v2.py --cena cena.jpg --hora 03:17 --titulo "A PISADEIRA" \
     --sub "PARALISIA DO SONO —|O PESADELO QUE TE IMOBILIZA" --data 2026/11/30 \
     --rodape "SLEEP PARALYSIS" --yt capa.jpg --tt capa_tiktok.jpg
"""
import argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import capa_template as ct

RED = ct.RED


def scary(img, seed=7):
    """efeitos extras de terror: brilho nos olhos vermelhos, aberração cromática, glitch, vinheta vermelha"""
    rng = np.random.default_rng(seed)
    a = np.asarray(img).astype(float)
    H, W = a.shape[:2]
    # brilho em pixels vermelhos (olhos)
    red = ((a[..., 0] > 170) & (a[..., 1] < 90) & (a[..., 2] < 90)).astype(np.uint8) * 255
    gl = Image.fromarray(red).filter(ImageFilter.GaussianBlur(18))
    gl2 = Image.fromarray(red).filter(ImageFilter.GaussianBlur(50))
    a += np.asarray(gl, float)[..., None] / 255 * np.array([255, 30, 20]) * 1.6
    a += np.asarray(gl2, float)[..., None] / 255 * np.array([200, 0, 0]) * 1.2
    # aberração cromática leve
    a[..., 0] = np.roll(a[..., 0], 4, axis=1); a[..., 2] = np.roll(a[..., 2], -4, axis=1)
    # faixas de glitch
    for _ in range(3):
        y = int(rng.uniform(0.35, 0.9) * H); h = int(rng.uniform(4, 14)); dx = int(rng.uniform(-28, 28))
        a[y:y + h] = np.roll(a[y:y + h], dx, axis=1)
        a[y:y + h, :, 0] *= 1.25
    # vinheta escura com borda vermelha
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H * .6) / (H / 1.5)) ** 2)
    v = np.clip((r - 0.55) / 0.6, 0, 1)[..., None]
    a = a * (1 - 0.6 * v) + np.array([90, 0, 8]) * 0.5 * v
    a[::3] *= 0.96
    a += rng.normal(0, 6, a.shape[:2])[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def overlay(img, hora, titulo, sub, data, rodape, top=0, clock_y=175, dh=135, title_y=330, tsize=118):
    W, H = img.size
    a = np.asarray(img).astype(float); yy = np.arange(H)[:, None, None]
    a *= np.clip(0.38 + (yy - top - 60) / 560, 0.38, 1.0)
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    img = ct.clock(img, hora, W / 2, top + clock_y, dh=dh)
    d = ImageDraw.Draw(img)
    size = tsize; f = ImageFont.truetype(ct.ANTON, size)
    while d.textlength(titulo, font=f) > W - 150: size -= 4; f = ImageFont.truetype(ct.ANTON, size)
    tl = Image.new("L", img.size); ImageDraw.Draw(tl).text((W / 2, top + title_y), titulo, font=f, anchor="mm", fill=255)
    glow = np.asarray(tl.filter(ImageFilter.GaussianBlur(12)), float)[..., None] / 255
    a = np.asarray(img).astype(float) + glow * np.array([170, 10, 10]) * 0.9
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img)
    d.text((W / 2, top + title_y), titulo, font=f, anchor="mm", fill=RED, stroke_width=3, stroke_fill=(110, 0, 0))
    fs0 = 32; y = top + title_y + size * 0.55 + 12
    for line in sub.split("|"):
        line = line.strip(); fs = ImageFont.truetype(ct.POPPINS, fs0)
        while d.textlength(line, font=fs) > W - 160: fs = ImageFont.truetype(ct.POPPINS, fs.size - 2)
        d.text((W / 2, y), line, font=fs, fill=ct.BLUE, anchor="ma", stroke_width=2, stroke_fill=(5, 10, 25)); y += fs.size * 1.25
    m = 40; L = 55; fh = ImageFont.truetype(ct.MONO, 24)
    for (x, y0, sx, sy) in [(m, top + m, 1, 1), (W - m, top + m, -1, 1), (m, H - m, 1, -1), (W - m, H - m, -1, -1)]:
        d.line([(x, y0), (x + sx * L, y0)], fill=RED, width=5); d.line([(x, y0), (x, y0 + sy * L)], fill=RED, width=5)
    d.ellipse([m + 20, top + m + 20, m + 38, top + m + 38], fill=(255, 30, 30))  # ponto REC
    d.text((m + 46, top + m + 16), "REC • CAM 01", font=fh, fill=RED); d.text((m + 22, top + m + 46), data, font=fh, fill=RED)
    d.rounded_rectangle([W - m - 90, top + m + 20, W - m - 34, top + m + 42], radius=4, outline=RED, width=3)
    d.rectangle([W - m - 85, top + m + 25, W - m - 70, top + m + 37], fill=RED)  # bateria fraca
    d.text((W / 2, H - m - 18), f"MOTION DETECTED • {rodape}", font=ImageFont.truetype(ct.MONO, 22), fill=RED, anchor="mm")
    return img


def make(cena, hora, titulo, sub, data, rodape, yt, tt):
    full = ct.grade(Image.open(cena).convert("RGB").resize((1080, 1920)))
    full = scary(full)
    overlay(full.crop((0, 480, 1080, 1920)), hora, titulo, sub, data, rodape).save(tt, quality=88)
    overlay(full, hora, titulo, sub, data, rodape, top=0, clock_y=330, dh=190, title_y=560, tsize=150).save(yt, quality=88)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--cena", required=True); p.add_argument("--hora", default="03:17")
    p.add_argument("--titulo", required=True); p.add_argument("--sub", default="")
    p.add_argument("--data", default="2026/11/29"); p.add_argument("--rodape", default="PARANORMAL")
    p.add_argument("--yt", default="capa.jpg"); p.add_argument("--tt", default="capa_tiktok.jpg")
    a = p.parse_args()
    make(a.cena, a.hora, a.titulo.upper(), a.sub.upper(), a.data, a.rodape.upper(), a.yt, a.tt)
