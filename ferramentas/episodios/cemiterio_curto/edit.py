"""Edita a narração (grátis): atempo leve, respiros entre cenas, pausas de tensão. Gera nar/edit.wav e align.json."""
import json, re, subprocess, numpy as np, wave
from align import speech_segments
from story import SCENES, FLASH
SR = 44100; TEMPO = 1.06
ALLS = [0, 3, 7, 9, 10, 12, 15, 19, 21, 24, 25, 26, 28, 30, 33, 35, 38]
ALLID = [f's{i:02d}' for i in range(1, 18)]
RANGE = {i: (ALLS[k], ALLS[k + 1] if k + 1 < len(ALLS) else 40) for k, i in enumerate(ALLID)}
EXTRA = {}
INNER = {("s08", 1): 0.55, ("s13", 1): 0.3}  # pausa antes do seg n da cena
segs, dur = speech_segments("nar/narracao.mp3")
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", "nar/narracao.mp3", "-af", f"atempo={TEMPO}", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
x = np.frombuffer(raw, np.float32).copy()
segs = [[a / TEMPO, b / TEMPO] for a, b in segs]
out = []; t = 0.0; res = []
def take(a, b):
    y = x[int(a * SR):int(b * SR)].copy(); n = min(len(y), 300)
    y[:n] *= np.linspace(0, 1, n); y[-n:] *= np.linspace(1, 0, n); return y
for k, s in enumerate(SCENES):
    a, b = RANGE[s['id']]; b = min(b, len(segs))
    ss = segs[a:b]
    if k > 0:
        gap = 0.32
        out.append(np.zeros(int(gap * SR), np.float32)); t += gap
    newss = []
    for j, (p, q) in enumerate(ss):
        if j > 0:
            g = min(0.25, p - ss[j - 1][1]) + INNER.get((s["id"], j), 0.0)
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
