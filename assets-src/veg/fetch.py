import json,subprocess,sys,os
from concurrent.futures import ThreadPoolExecutor as T
def get(u,o=None):
    c=['curl','-sL','--retry','3',u]+(['-o',o] if o else [])
    return subprocess.run(c,capture_output=True).stdout
def job(a):
    j=json.loads(get(f'https://api.polyhaven.com/files/{a}')); json.dump(j,open(a+'.files.json','w'))
    g=j.get('gltf',{}).get('1k',{}).get('gltf'); os.makedirs(a,exist_ok=True); n=0
    print(a,'gltf size',(g or {}).get('size'),'incl',[(k,v['size']) for k,v in (g or {}).get('include',{}).items()])
    for k,v in (g or {}).get('include',{}).items():
        if not k.endswith('.bin'): get(v['url'],f'{a}/'+k.split('/')[-1])
    for k in j:
        if k not in('gltf','blend','fbx','usd') : print('   map',k)
with T(6) as p: list(p.map(job,sys.argv[1:]))
