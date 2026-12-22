
# measures torso lean, head pitch and idle foot height ; writes ped/cal.json corrections
import sys,json;from skin import *
def joint(path,anim,ph):
    b=open(path,'rb').read();n=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+n]);return j
def meas(i,a):
    L=[];lo=[]
    for ph in np.linspace(0,1,9)[:-1]:
        m,_=pose(f'/home/user/erde/public/assets/mvPed{i}.glb',a,ph,);G=LAST['G'];nm=LAST['n'];f=lambda k:G[nm[k]][:3,3];d=f('neck_01')-f('pelvis');L.append([np.degrees(np.arctan2(d[2],d[1])),np.degrees(np.arctan2(*(lambda e:(e[1],e[2]))(G[nm['head']][:3,:3]@LAST['hf'])))]);lo.append(m[0][1][:,1].min())
    return np.mean(L,0),np.array(lo)
if __name__=='__main__':
    C=json.load(open('ped/cal.json'))
    for i in range(1,9):
        for a,k,n,t in(('walk','walk','nw',4.),('idle','idle','ni',1.)):
            (l,h),lo=meas(i,a);print(i,a,'lean',round(l,1),'head pitch',round(h,1),'foot',lo.min().round(3),lo.max().round(3))
            if len(sys.argv)>1:
                C.setdefault('f'+a[0],{});C['f'+a[0]][f'mvPed{i}']=round(C['f'+a[0]].get(f'mvPed{i}',0)-float(lo.mean()),4)
                q=f'mvPed{i}';d=(l-t)*(abs(l-t)>3);C[k][q]=round(C[k].get(q,0)+d*1.25,1);C[n][q]=round(C[n].get(q,0)+(h+d*1.25+3)*(abs(h+3)>1.5),1)
    if len(sys.argv)>1:json.dump(C,open('ped/cal.json','w'))
