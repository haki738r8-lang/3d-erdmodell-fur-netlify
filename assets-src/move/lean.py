import sys,json,struct;from skin import *
def joints(id,anim,ph):
    import skin
    p=f'/home/user/erde/public/assets/{id}.glb';b=open(p,'rb').read();n=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+n]);m,_=pose(p,anim,ph);return j
for a in('walk','idle'):
    for i in(1,4,7):
        L=[]
        for ph in np.linspace(0,1,9)[:-1]:
            m,_=pose(f'/home/user/erde/public/assets/mvPed{i}.glb',a,ph);P=m[0][1];y=P[:,1];hd=P[y>y.max()-.2].mean(0);hp=P[(y>.88)&(y<1.0)&(np.abs(P[:,0])<.15)].mean(0);L.append(np.degrees(np.arctan2(hd[2]-hp[2],hd[1]-hp[1])))
        print(a,i,np.round(np.mean(L),1))
