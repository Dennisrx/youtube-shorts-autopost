import numpy as np
from PIL import Image, ImageDraw
import viaduto as V
b, e = V.getbg("side")
img = b.copy()
# vulto grande, cabeça/olhos em y≈1080 no quadro final; Augusto de costas embaixo
cam = (675, 1250, 1.25)
x0, y0, cw, ch = V.cam_rect(*cam)
k = 1080 / cw
def wy(yout): return y0 + yout / k
def wx(xout): return x0 + xout / k
s = 1.45
hy_out = 1060
yf = wy(hy_out) + 1030 * s
img.paste(V.BG["rail"], (0, 0), V.BG["rail"])
info = V.vulto(img, wx(470), yf, s=s, t=2.0, eyes=1.0, red=1.0, smoke=1.4)
dv = ImageDraw.Draw(img); ex, ey = info["eyes"]
for sg in (-1, 1):
    dv.ellipse([ex + sg * 24 * s - 11 * s, ey - 7 * s, ex + sg * 24 * s + 11 * s, ey + 7 * s], fill=(255, 40, 28))
    dv.ellipse([ex + sg * 24 * s - 4 * s, ey - 3 * s, ex + sg * 24 * s + 4 * s, ey + 3 * s], fill=(255, 200, 160))
d = ImageDraw.Draw(img)
V.augusto_front(d, wx(800), wy(1920) + 40, s=0.95, back=True)
box = (int(x0), int(y0), int(x0 + cw), int(y0 + ch))
out = np.asarray(img.crop(box).resize((1080, 1920), Image.BILINEAR), np.float32)
out += np.asarray(e.crop(box).resize((1080, 1920)), np.float32) * 0.6
out += np.asarray(V.BG["side_glow"].crop(box).resize((1080, 1920)), np.float32) * 0.45
out = out * V.GRADE * V.VIG
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save("test/capa_cena.jpg", quality=92)
