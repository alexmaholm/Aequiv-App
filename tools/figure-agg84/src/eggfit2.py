import random, math, sys
sys.path.insert(0, "/Users/alexholm/Developer/ai-media/aequiv-figure")
import faceless, eggfit
side = [(r, f, b) for r, f, b in faceless.SIDE if r <= 227]
def err(p):
    if min(p[2], p[3], p[4]) < 20: return 1e9
    e = 0.0
    for r, f, b in side:
        ex = eggfit.side_extent(p, r)
        e += 900 if ex is None else (ex[0]-f)**2 + (ex[1]-b)**2
    return e/len(side)
random.seed(3)
best = ([468.75,142,69,54,64,38], err([468.75,142,69,54,64,38]))
for restart in range(25):
    x = [random.uniform(440,480), random.uniform(120,160), random.uniform(60,95), random.uniform(40,80), random.uniform(45,75), random.uniform(10,45)]
    e = err(x)
    for s in (6,3,1.5,0.7,0.3):
        for _ in range(40):
            moved=False
            for i in range(6):
                for d in (-s,s):
                    y=list(x); y[i]+=d; ey=err(y)
                    if ey<e-1e-9: x,e,moved=y,ey,True
            if not moved: break
    if e<best[1]: best=(x,e)
print("BEST", [round(v,2) for v in best[0]], "rms", round(math.sqrt(best[1]),2))
for r,f,b in side:
    ex=eggfit.side_extent(best[0],r); print(r,f,b,ex)
