import numpy as np
from PIL import Image, ImageDraw
import cemiterio as V
b, e = V.getbg("lot")
img = b.copy(); em = e.copy()
cam = (560, 1350, 1.25)
x0, y0, cw, ch = V.cam_rect(*cam)
k = 1080 / cw
def wy(yout): return y0 + yout / k
def wx(xout): return x0 + xout / k
V.car_side(img, em, 900, V.GY)
s = 1.4
# cabeça da criatura com olhos em y≈1060 do quadro final; hy = yf - 60s - (170+210)s ... ajuste empírico
yf = wy(1150) + (170 + 210 + 4) * s
info = V.creature(img, wx(500), yf, s=s, t=1.0, eyes=1.0, mouth=0.75)
V.fog(img, 2.0, 4, 1500, 1900, a=40)
d = ImageDraw.Draw(img)
V.alex_front(d, wx(790), wy(1920) + 30, s=0.95, back=True)
box = (int(x0), int(y0), int(x0 + cw), int(y0 + ch))
out = np.asarray(img.crop(box).resize((1080, 1920), Image.BILINEAR), np.float32)
out += np.asarray(em.crop(box).resize((1080, 1920)), np.float32) * 0.6
out = out * V.GRADE * V.VIG
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save("test/capa_cena.jpg", quality=92)
print(info)
