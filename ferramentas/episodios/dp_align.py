import math, json, re
from align import speech_segments, LEAD
from story import SCENES
segs, dur = speech_segments("nar/narracao.wav")
sc=[s for s in SCENES if s["text"]]
ch=[len(s["text"]) for s in sc]
n=len(segs); m=len(sc)
voiced=sum(b-a for a,b in segs); R=sum(ch)/voiced
from functools import lru_cache
import sys; sys.setrecursionlimit(10000)
def cost(k,i,j):  # scene k uses segs i..j-1
    v=sum(b-a for a,b in segs[i:j]); r=ch[k]/v
    gap = (segs[j][0]-segs[j-1][1]) if j<n else 0.6
    return 3*math.log(r/R)**2 - 0.8*min(gap,0.6)
@lru_cache(None)
def f(k,i):
    if k==m: return (0,()) if i==n else (1e9,())
    best=(1e9,())
    for j in range(i+1,n+1-(m-k-1)):
        c,p=f(k+1,j); c+=cost(k,i,j)
        if c<best[0]: best=(c,(j,)+p)
    return best
c,p=f(0,0); st=[0]+list(p[:-1])
print("STARTS =",st)
for k,s in enumerate(sc):
    i=st[k]; j=p[k]; v=sum(b-a for a,b in segs[i:j])
    print(s["id"], i, j, round(segs[i][0],2), round(segs[j-1][1],2), "rate", round(ch[k]/v/R,2), s["text"][:40])
