"""Edita a narração (grátis): atempo leve, respiros entre cenas, pausas de tensão. Gera nar/edit.wav e align.json."""
import json, re, subprocess, numpy as np, wave
from align import speech_segments
from story import SCENES, FLASH
SR = 44100; TEMPO = 0.95
STARTS = [0, 3, 7, 9, 10, 12, 15, 19, 21, 24, 25, 26, 28, 30, 33, 35, 38]
EXTRA = dict(s02=0.5, s03=0.6, s04=0.6, s05=0.9, s06=0.9, s07=0.8, s08=1.0, s09=0.4, s10=0.5, s11=0.8, s12=0.6, s13=0.6, s14=0.5, s15=0.8, s16=1.0, s17=0.9)
INNER = {("s06", 1): 0.5, ("s06", 2): 0.6, ("s08", 1): 1.9, ("s13", 1): 0.9, ("s07", 3): 0.6, ("s14", 1): 0.3}  # pausa antes do seg n da cena
segs, dur = speech_segments("nar/narracao.mp3")
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", "nar/narracao.mp3", "-af", f"atempo={TEMPO}", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
x = np.frombuffer(raw, np.float32).copy()
segs = [[a / TEMPO, b / TEMPO] for a, b in segs]
out = []; t = 0.0; res = []
def take(a, b):
    y = x[int(a * SR):int(b * SR)].copy(); n = min(len(y), 300)
    y[:n] *= np.linspace(0, 1, n); y[-n:] *= np.linspace(1, 0, n); return y
for k, s in enumerate(SCENES):
    a = STARTS[k]; b = STARTS[k + 1] if k + 1 < len(STARTS) else len(segs)
    ss = segs[a:b]
    if k > 0:
        gap = min(0.5, segs[a][0] - segs[a - 1][1]) + EXTRA.get(s["id"], 0.5)
        out.append(np.zeros(int(gap * SR), np.float32)); t += gap
    newss = []
    for j, (p, q) in enumerate(ss):
        if j > 0:
            g = min(0.6, p - ss[j - 1][1]) + INNER.get((s["id"], j), 0.0)
            out.append(np.zeros(int(g * SR), np.float32)); t += g
        p0, q0 = max(0.0, p - 0.04), q + 0.08
        y = take(p0, q0); out.append(y); newss.append([t + 0.04, t + len(y) / SR - 0.08]); t += len(y) / SR
    words = s["text"].upper().split()
    phr, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r"[.,:…?]$", w): phr.append(cur); cur = []
    if cur: phr.append(cur)
    if len(phr) == len(newss): groups = list(zip(phr, newss))
    elif len(phr) > len(newss):
        tot = sum(len(" ".join(p)) for p in phr); vt = sum(q - p for p, q in newss); groups = []; pi = 0
        for si, (p, q) in enumerate(newss):
            tk = []; need = (q - p) / vt * tot; got = 0
            while pi < len(phr) and (got < need * 0.75 or not tk) and (len(phr) - pi) > (len(newss) - si - 1):
                tk.append(phr[pi]); got += len(" ".join(phr[pi])); pi += 1
            if si == len(newss) - 1: tk += phr[pi:]
            groups.append(([w for p_ in tk for w in p_], (p, q)))
    else:
        groups = [(words, (newss[0][0], newss[-1][1]))]
    wo = []
    for ws, (p, q) in groups:
        ch = [len(w) + 2 for w in ws]; T = sum(ch); acc = 0
        for w, c in zip(ws, ch):
            t0 = p + (q - p) * acc / T; acc += c; t1 = p + (q - p) * acc / T
            wo.append([w, t0 + FLASH, t1 + FLASH])
    res.append(dict(id=s["id"], start=newss[0][0] + FLASH, end=newss[-1][1] + FLASH, words=wo, nseg=len(newss), nphr=len(phr)))
y = np.concatenate(out); y = y / (np.abs(y).max() + 1e-9) * 0.9
w = wave.open("nar/edit.wav", "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype(np.int16).tobytes()); w.close()
json.dump(dict(dur=len(y) / SR + FLASH, scenes=res), open("align.json", "w"), ensure_ascii=False, indent=1)
for r in res: print(r["id"], round(r["start"], 2), round(r["end"], 2), r["nseg"], r["nphr"], r["words"][0][0], r["words"][-1][0])
print("voz editada", round(len(y) / SR, 2))
