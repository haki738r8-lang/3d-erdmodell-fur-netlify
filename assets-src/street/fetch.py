import json,subprocess,sys,os
def get(u,o):
    if os.path.exists(o) and os.path.getsize(o)>0: return
    os.makedirs(os.path.dirname(o),exist_ok=True)
    subprocess.run(['curl','-s','-m','50','-A','generic-client','-o',o,u],check=True)
kind=sys.argv[1]
for a in sys.argv[2:]:
    j=f'{"ph" if kind=="m" else "tex"}/{a}.json'; get(f'https://api.polyhaven.com/files/{a}',j)
    d=json.load(open(j))
    if kind=='m':
        g=d['gltf']['1k']['gltf']; get(g['url'],f'ph/{a}/{a}.gltf')
        for k,v in g['include'].items():
            assert '..' not in k; get(v['url'],f'ph/{a}/{k}')
    else:
        for m in ['Diffuse','AO','Displacement','nor_gl']:
            if m in d: get(d[m]['1k']['jpg']['url'],f'tex/{a}_{m}.jpg')
