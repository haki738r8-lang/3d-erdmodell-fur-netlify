# lawn preview: many instances
import sys; sys.argv=[sys.argv[0]]+sys.argv[1:]
from preview import *
rng=np.random.default_rng(1); s=scene(10,900,580); world(s,az=230); box(0,0,(400,400,.02),(.050,.058,.022),-.012)
for i in range(-6,7):
    for j in range(-3,9): load('vegGrass',i*.92,j*.92,rng.uniform(0,6.28),sc=rng.uniform(.9,1.15))
for i in range(-6,-1):
    for j in range(3,9): load('vegGrassTall',i*.8,j*.8,rng.uniform(0,6.28))
for i in range(5): load('vegHedge',1.2+i,4.2)
for i in range(3): load('vegFlowers',1.0+i,2.6,rng.integers(4)*1.5708)
load('vegShrub_near',-.6,4.); load('vegShrub_mid',.4,5.6,1.); load('vegShrub_near',4.6,1.9,2.,sc=.8); box(-1.7,2.2,(.45,.28,1.8),(.6,.08,.06)); load('vegA_near',-1.5,9)
cam(s,(1,-3.6,1.65),(.9,3.,.6),24); s.render.filepath=os.path.abspath(sys.argv[1]); bpy.ops.render.render(write_still=True)
