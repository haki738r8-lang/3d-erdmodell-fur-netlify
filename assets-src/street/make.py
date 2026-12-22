import sys,json,os,time
from lib import *
import play
try: import furniture
except ImportError: furniture=None
F={f.__name__:f for mod in(play,furniture) if mod for f in mod.ALL}
man=os.path.join(HERE,'built.json'); B=json.load(open(man)) if os.path.exists(man) else {}
for n in (sys.argv[1:] or F):
    t=time.time(); r=[]
    try:
        for l in(0,1): m=M(n,l); F[n](m); m.bake(rays=48 if l==0 else 32); r.append(m.save())
    except Exception: import traceback; print(n,traceback.format_exc()[-900:]); continue
    B[n]=dict(near=r[0],far=r[1]); p=100*r[1]['triangles']/r[0]['triangles']; d=[round(b-a,2) for a,b in zip(r[0]['min'],r[0]['max'])]
    print(f"{n:15s} {r[0]['triangles']:6d} far {r[1]['triangles']:5d} {p:5.1f}%{' !!' if p>12 else ''} {d} {r[0]['materials']} {r[0]['bytes']//1024}KB {time.time()-t:.1f}s",flush=True)
json.dump(B,open(man,'w'),indent=1)
