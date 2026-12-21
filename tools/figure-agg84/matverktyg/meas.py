"""meas.py dir...: ref minus ours (mm, + = ref further out) per height, for each view; dirs hold g40/g80/g180.gray"""
import sys, os
K=1.205
S='/Users/alexholm/Developer/ai-media/aequiv-figure/matverktyg'
def load(p,w,h):
    b=open(p,'rb').read(); return [b[r*w:(r+1)*w] for r in range(h)]
def edges(img,w,thr=40):
    out=[]
    for row in img:
        xs=[x for x in range(w) if row[x]>thr]
        out.append((xs[0],xs[-1]) if xs else None)
    return out
def neck(e,top,lo,hi):
    rows=[(e[r][1]-e[r][0],r) for r in range(top+lo,top+hi) if e[r]]
    w,r=min(rows); return r,(e[r][0]+e[r][1])/2
def gaps(refp,rw,ourp):
    ref=edges(load(refp,rw,562),rw); our=edges(load(ourp,600,700),600)
    rt=next(i for i,v in enumerate(ref) if v); ot=next(i for i,v in enumerate(our) if v)
    rn,rc=neck(ref,rt,150,260); on,oc=neck(our,ot,180,300)
    out={}
    for yp in range(ot+250,700,12):
        z=round(1.66-(yp-350)/1105,3); yr=round(rt+(yp-ot)/K)
        if yr>=562 or not ref[yr] or not our[yp] or ref[yr][1]>=rw-2: continue
        out[z]=((ref[yr][0]-rc)*K/1.105-(our[yp][0]-oc)/1.105, (ref[yr][1]-rc)*K/1.105-(our[yp][1]-oc)/1.105)
    return out
views=[('side 80: back edge',f'{S}/ref_a.gray',467,'g80',1,1.44,1.68),('3/4: near shoulder',f'{S}/mal_b.gray',467,'g40',1,1.48,1.68),
       ('3/4: far side',f'{S}/mal_b.gray',467,'g40',0,1.56,1.68),('back: shoulder line',f'{S}/mal_c.gray',468,'g180',1,1.58,1.68),('side 80: chest',f'{S}/ref_a.gray',467,'g80',0,1.30,1.62)]
dirs=sys.argv[1:]
for title,refp,rw,g,side,lo,hi in views:
    tabs=[gaps(refp,rw,f'{d}/{g}.gray') for d in dirs]
    print(f'== {title}'); print('z      '+' '.join(f'{os.path.basename(d)[:7]:>7}' for d in dirs))
    for z in sorted(tabs[0],reverse=True):
        if lo<=z<=hi: print(f'{z:.3f} '+' '.join(f'{(-t[z][0] if side==0 else t[z][1]) if z in t else float("nan"):7.0f}' for t in tabs))
