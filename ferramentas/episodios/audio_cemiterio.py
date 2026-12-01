"""Mixagem "Os Olhos Vermelhos do Cemitério": gravações reais (kit sfx/ + Mixkit) + narração com ducking ~50%."""
import sys, os, subprocess, wave
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, resample
import cemiterio as V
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
def wt(s, k, nth=0): return s["t0"] + V.wt(s, k, nth=nth)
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
def cut(x, a, b, fo=0.05):
    y = x[int(a * SR):int(b * SR)].copy(); n = len(y); e = np.ones(n, np.float32)
    e[:100] = np.linspace(0, 1, 100); k = min(n, int(fo * SR)); e[-k:] = np.linspace(1, 0, k); return y * e[:, None]
KNOCK = filt(cut(S["knock_door"], 0.0, 0.17), "high", 300)
STEPS = [cut(S["steps"], t - 0.04, t + 0.38) for t in [1.5, 2.47, 3.42, 4.37, 6.3, 7.76]]
def scare(t, g=1.0):
    put(t, S["impact"], 1.0 * g); put(t, S["hit_drum"], 0.8 * g); put(t + 0.02, S["big_impact"][: int(2.5 * SR)], 0.6 * g)
    put(t, fade(S["creature_screech"][: int(1.6 * SR)], 0.0, 0.6), 0.55 * g); put(t + 0.03, pitch(S["cat_roar"], 1.15), 0.45 * g)
END = TOTAL
s05, s06, s07, s08 = sc("s05"), sc("s06"), sc("s07"), sc("s08")
tsil = wt(s06, "SILÊNCIO.")
# camas: grilos (falsa calma) até o "silêncio"; volta depois da fuga
bed("crickets", 0, tsil + 0.05, 0.30, 0.5, 0.06)
s15 = sc("s15"); bed("crickets", wt(s15, "NAMORADA") - 0.3, sc("s16")["t0"], 0.22, 1.0, 0.6)
bed("wind_int", 0, END, 0.16, 0.3, 1.5, hpf=120)
bed("deep_hum", s05["t0"], END, 0.14, 3, 1.5)
bed("horroramb", s07["t0"], sc("s15")["t0"] + 1, 0.18, 3, 2.0)
s16 = sc("s16"); bed("deep_hum", s16["t0"], END, 0.25, 0.5, 1.0, lpf=300)
# flash-forward
scare(0.0, 0.9)
s01 = sc("s01"); put(wt(s01, "ALEXANDRE") - 0.15, S["hb_impact"], 0.6)
put(s01["t0"] + 0.4, fade(S["creature_breath"], 0.3, 0.8), 0.25, -0.5)
# carro na estrada e chegando
s02 = sc("s02"); put(s02["t0"] + 0.2, fade(loop(S["car_arrive"][int(2 * SR):], s02["dur"]), 0.8, 1.0), 0.45)
put(s02["t0"] + s02["dur"] - 3.0, S["car_by"], 0.25, 0.4)
s03 = sc("s03"); put(s03["t0"], fade(S["car_arrive"][: int((s03["dur"] + 4) * SR)], 0.3, 1.0), 0.5)
s04 = sc("s04"); tf = wt(s04, "FARÓIS"); put(tf + 0.1, cut(S["knob"], 0, 0.3), 0.5)
# batidas
tb = wt(s05, "BATIDAS")
for t in (tb, tb + 0.32): put(t, KNOCK, 0.9, -0.3)
for t in (wt(s06, "TOC,"), wt(s06, "TOC.")): put(t, KNOCK, 1.0, -0.3); put(t, filt(S["hit_drum"][: int(0.4 * SR)], "low", 300), 0.4)
put(tsil + 0.3, fade(S["swell"], 0.5, 0.5), 0.2)
# desce do carro, passos no cascalho, respiração no frio
put(s07["t0"] + 0.05, cut(S["car_door_close"], 0.0, 0.65, 0.2), 0.6)
for k, tt in enumerate(np.arange(s07["t0"] + 0.7, s07["t0"] + 2.4, 0.5)): put(tt, STEPS[k % 6], 0.35, 0.2)
for tt in np.arange(s07["t0"] + 0.4, wt(s07, "NADA."), 1.35): put(tt, fade(pitch(S["blow"], 0.8), 0.05, 0.3), 0.18, 0.2)
# silêncio antes do susto + JUMP SCARE
tv = wt(s08, "VIU.")
for k, tt in enumerate(np.arange(s08["t0"] + 0.9, tv - 0.6, 0.62)): put(tt, STEPS[k % 6], 0.25)
put(s08["t0"], fade(loop(S["hb_med"], tv - s08["t0"]), 0.5, 0.2), 0.25)
mute0, mute1 = tv - 0.55, tv  # tira a ambiência pouco antes
scare(tv, 1.0)
s09 = sc("s09"); put(s09["t0"], fade(S["creature_breath"], 0.3, 0.8), 0.45, -0.4)
tp = wt(s09, "PULINHOS")
for h0 in (tp - 0.2, tp + 0.35, s09["t0"] + 0.6):
    put(h0 + 0.36, filt(S["hit_drum"][: int(0.5 * SR)], "low", 500), 0.35, -0.4)
s10 = sc("s10"); put(s10["t0"], fade(loop(S["hb_fast"], s10["dur"] + 0.5), 0.1, 0.4), 0.5)
s12 = sc("s12"); tc = wt(s12, "CHIOU"); tm = wt(s12, "MORDEU")
put(tc - 0.05, pitch(S["cat_roar"], 1.25), 0.8); put(tc + 0.15, S["creature_little"][int(0.45 * SR):], 0.45)
for j in range(3): put(tm + j * 0.35, filt(cut(S["lock"], 0, 0.12), "high", 1500), 0.6)
s13 = sc("s13"); put(s13["t0"] + 1.95, S["car_slam"], 0.7, -0.2)
tj = wt(s13, "PULOU"); put(tj - 0.3, S["swish"], 0.6); scare(tj, 0.95)
s14 = sc("s14"); ta = wt(s14, "ATRAVESSOU"); tcx = wt(s14, "CAIU"); tfx = wt(s14, "AFUNDOU")
put(ta - 0.2, fade(pitch(S["ghost_whoosh"], 0.85), 0.0, 0.8), 0.6); put(tcx, filt(S["hit_drum"][: int(0.6 * SR)], "low", 400), 0.5)
put(tfx, fade(pitch(S["sweep"], 0.6), 0.2, 1.0), 0.45); put(tfx, filt(S["big_impact"][: int(2 * SR)], "low", 200), 0.4)
put(s15["t0"] + 0.1, S["car_slam"], 0.7); put(s15["t0"] + 0.6, cut(S["lock"], 0, 0.4), 0.5); put(s15["t0"] + 0.9, S["car_by"], 0.6)
tbk = wt(s16, "BATE")
for t in (tbk + 0.3, tbk + 0.6): put(t, KNOCK, 0.9, 0.3)
tt = wt(s16, "ALEXANDRE"); put(tt - 0.3, fade(S["swell"], 0.6, 0.5), 0.35); put(tt + 0.6, fade(S["creature_breath"], 0.3, 0.8), 0.35, 0.4)
s17 = sc("s17"); put(s17["t0"] + 0.1, S["hb_impact"], 0.5); put(s17["t0"] + s17["dur"] - 1.6, S["big_impact"][: int(1.6 * SR)], 0.6)
# silêncio de tensão antes do jump scare
i0, i1 = int(mute0 * SR), int(mute1 * SR); mix[i0:i1] *= np.linspace(1, 0.08, i1 - i0)[:, None]
# reverb leve (campo aberto)
irn = int(1.2 * SR); ir = rng.standard_normal(irn).astype(np.float32) * np.exp(-np.arange(irn) / SR / 0.3)
ir = filt(ir[:, None].repeat(2, 1), "low", 3500)[:, 0]; ir /= np.abs(ir).sum() / 8
wet = np.stack([fftconvolve(mix[:, c], ir)[:N] for c in range(2)], 1).astype(np.float32)
fx = mix + wet * 0.18
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", "nar/edit.wav", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
v = np.frombuffer(raw, np.float32).copy(); v = v / (np.abs(v).max() + 1e-9) * 0.88
v = v + fftconvolve(v, ir[: int(0.5 * SR)] * 0.5)[: len(v)].astype(np.float32) * 0.05
i = int(V.TL[1]["t0"] * SR) if False else int(1.6 * SR); v = v[: N - i]
voice = np.zeros(N, np.float32); voice[i:i + len(v)] = v
ve = filt(np.abs(voice)[:, None], "low", 6, 1)[:, 0]
fx *= (1 - 0.5 * np.clip(ve / 0.06, 0, 1))[:, None]; fx += voice[:, None]
fx = np.tanh(fx * 1.1) * 0.92
os.makedirs("out", exist_ok=True)
w = wave.open("out/mix.wav", "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((fx * 32767).astype(np.int16).tobytes()); w.close(); print("ok", round(N / SR, 2))
