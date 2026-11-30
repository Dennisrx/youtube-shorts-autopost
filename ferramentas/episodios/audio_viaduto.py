"""Mixagem "O Vulto do Viaduto": gravações reais do kit (sfx/) + narração com ducking ~50%."""
import sys, os, subprocess, wave
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, resample
import viaduto as V

SR = 44100
TL, TOTAL = V.TL, V.TOTAL
N = int((TOTAL + 0.3) * SR)
mix = np.zeros((N, 2), np.float32)
rng = np.random.default_rng(3)


def load(name):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f"sfx/{name}.mp3", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32).reshape(-1, 2).copy(); return x / (np.abs(x).max() + 1e-9)


S = {n[:-4]: load(n[:-4]) for n in os.listdir("sfx") if n.endswith(".mp3")}
def sc(i): return [s for s in TL if s["id"] == i][0]
def wt(s, k): return s["t0"] + V.wt(s, k)
def filt(x, kind, f, o=2): return sosfilt(butter(o, f, kind, fs=SR, output="sos"), x, axis=0).astype(np.float32)
def pitch(x, f): return resample(x, int(len(x) / f), axis=0).astype(np.float32)


def fade(x, fi=0.5, fo=1.0):
    n = len(x); e = np.ones(n, np.float32); a = min(n, int(fi * SR)); b = min(n, int(fo * SR))
    e[:a] *= np.linspace(0, 1, a); e[n - b:] *= np.linspace(1, 0, b); return x * e[:, None]


def loop(x, d): n = int(d * SR); return np.tile(x, (n // len(x) + 1, 1))[:n]


def put(t, x, g=1.0, pan=0.0):
    i = int(t * SR)
    if i >= N: return
    if i < 0: x = x[-i:]; i = 0
    x = x[: N - i]; l = min(1, 1 - pan); r = min(1, 1 + pan)
    mix[i:i + len(x), 0] += x[:, 0] * g * l; mix[i:i + len(x), 1] += x[:, 1] * g * r


def bed(name, t0, t1, g, fi=1.0, fo=1.5, lpf=None, hpf=None):
    x = loop(S[name], t1 - t0)
    if lpf: x = filt(x, "low", lpf)
    if hpf: x = filt(x, "high", hpf)
    put(t0, fade(x, fi, fo), g)


def cut(x, a, b):
    y = x[int(a * SR):int(b * SR)].copy(); n = len(y); e = np.ones(n, np.float32)
    e[:200] = np.linspace(0, 1, 200); e[-2000:] = np.linspace(1, 0, 2000); return y * e[:, None]


STEP_T = [1.5, 2.47, 3.42, 4.37, 6.3, 7.76]
STEPS = [cut(S["steps"], t - 0.04, t + 0.38) for t in STEP_T]
END = TOTAL
# camas: vento de rua aberta, zumbido elétrico dos postes, ambiência de horror crescendo
bed("wind_int", 0, END, 0.22, 0.3, 1.5, hpf=120)
bed("deep_hum", 0, END, 0.16, 0.5, 1.5)
bed("horroramb", sc("s05")["t0"], END, 0.20, 3, 1.5)
s = sc("s04"); bed("deep_hum", s["t0"], s["t0"] + s["dur"], 0.35, 0.3, 0.4, hpf=200)  # zumbido dos postes
# flash-forward
put(0.0, S["impact"], 0.9); put(0.02, S["hit_drum"], 0.6); put(0.05, fade(S["ghost_whoosh"], 0, 0.6), 0.5)
# passos do Augusto
for sid, pace in (("s03", 1.0),):
    s = sc(sid)
    for k, tt in enumerate(np.arange(s["t0"] + 0.2, s["t0"] + s["dur"], 0.5 / pace)):
        put(tt, STEPS[k % 6], 0.22, 0.1)
s = sc("s05"); tc = wt(s, "CORRER")
for k, tt in enumerate(np.arange(tc, s["t0"] + s["dur"], 0.28)):
    u = (tt - tc) / max(0.1, s["t0"] + s["dur"] - tc)
    put(tt, filt(STEPS[k % 6], "low", 600 + 4000 * u), 0.15 + 0.45 * u)
put(tc - 0.2, fade(S["swell"], 0.1, 0.6), 0.4)
s = sc("s06"); put(s["t0"], S["hb_impact"], 0.75); put(s["t0"] + 0.1, fade(loop(S["hb_fast"], s["dur"] + 0.6), 0.1, 0.4), 0.45)
# susto (~40%): pulo no corrimão
s = sc("s07"); tp = wt(s, "PULOU")
for k, tt in enumerate(np.arange(s["t0"] + 0.1, tp, 0.28)): put(tt, STEPS[k % 6], 0.45, 0.5)
put(tp - 0.1, S["swish"], 0.6, 0.2); put(tp + 0.4, S["impact"], 1.0); put(tp + 0.4, S["hit_drum"], 0.8); put(tp + 0.42, S["big_impact"][: int(2.5 * SR)], 0.5)
put(tp + 0.9, fade(loop(S["hb_med"], s["t0"] + s["dur"] - tp - 0.9), 0.3, 0.5), 0.45)
s = sc("s08"); put(s["t0"], fade(pitch(S["ghost_whoosh"], 0.7), 0.2, 0.8), 0.45, -0.3); put(s["t0"] + 3, fade(pitch(S["sweep"], 0.8), 0.3, 0.8), 0.25, 0.3)
s = sc("s09"); to = wt(s, "OSSOS"); tr = wt(s, "RESPIRAÇÃO")
[put(to + j * 0.17, filt(pitch(cut(S["hit_drum"], 0.0, 0.12), 1.9), "high", 900), 0.55, 0.4) for j in range(4)]
put(tr - 0.3, fade(pitch(S["blow"], 0.65), 0.2, 0.4), 0.8, 0.6); put(tr + 0.6, fade(pitch(S["blow"], 0.6), 0.2, 0.4), 0.7, 0.6)
s = sc("s10"); to = wt(s, "OLHOS"); put(to - 0.3, S["impact"], 0.7); put(s["t0"], fade(S["swell"], 1.0, 0.5), 0.35)
s = sc("s11"); tg = wt(s, "GARGALHOU")
put(tg, S["hit_drum"], 0.8); put(tg, fade(pitch(S["sweep"], 1.3), 0.0, 1.0), 0.5)
for j in range(4): put(tg + 0.35 + j * 0.45, fade(pitch(S["sweep"], 1.5 - j * 0.1), 0.0, 0.6), 0.32 / (j + 1))
s = sc("s12"); tv = wt(s, "VIROU")
for k, tt in enumerate(np.arange(s["t0"] + 0.05, tv, 0.24)): put(tt, STEPS[k % 6], 0.5, -0.2 - 0.05 * k)
put(s["t0"], fade(loop(S["hb_fast"], tv - s["t0"]), 0.1, 0.3), 0.5)
put(tv, S["swish"], 0.5); put(tv + 0.1, fade(pitch(S["ghost_whoosh"], 0.8), 0.0, 0.8), 0.35)
s = sc("s14")
for k, tt in enumerate(np.arange(s["t0"] + 0.3, s["t0"] + s["dur"] - 1, 0.55)): put(tt, STEPS[k % 6], 0.18)
put(wt(s, "CIMA") - 0.5, S["impact"], 0.75); put(wt(s, "CIMA") - 0.5, S["hb_impact"], 0.6)
s = sc("s15"); put(s["t0"] + s["dur"] - 1.6, S["big_impact"][: int(1.6 * SR)], 0.6)

# reverb leve (rua aberta, viaduto)
irn = int(1.2 * SR); ir = rng.standard_normal(irn).astype(np.float32) * np.exp(-np.arange(irn) / SR / 0.3)
ir = filt(ir[:, None].repeat(2, 1), "low", 3500)[:, 0]; ir /= np.abs(ir).sum() / 8
wet = np.stack([fftconvolve(mix[:, c], ir)[:N] for c in range(2)], 1).astype(np.float32)
fx = mix + wet * 0.2
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", sys.argv[1], "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
v = np.frombuffer(raw, np.float32).copy(); v = v / (np.abs(v).max() + 1e-9) * 0.88
vw = fftconvolve(v, ir[: int(0.5 * SR)] * 0.5)[: len(v)].astype(np.float32) * 0.06
v = v + vw
i = int(V.FLASH * SR); v = v[: N - i]
voice = np.zeros(N, np.float32); voice[i:i + len(v)] = v
ve = filt(np.abs(voice)[:, None], "low", 6, 1)[:, 0]
fx *= (1 - 0.5 * np.clip(ve / 0.06, 0, 1))[:, None]; fx += voice[:, None]
fx = np.tanh(fx * 1.1) * 0.92
w = wave.open("out/mix.wav", "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((fx * 32767).astype(np.int16).tobytes()); w.close(); print("ok", round(N / SR, 2))
