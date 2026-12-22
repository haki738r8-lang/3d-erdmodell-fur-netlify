import json,subprocess,os
G=lambda u,o:subprocess.run(['curl','-sL','--retry','3','-o',o,u])
al={'shrub_01':['Alpha'],'shrub_03':['Alpha'],'shrub_02':['Alpha'],'shrub_04':['Alpha'],'island_tree_01':['leaves_alpha'],'searsia_lucida':['Alpha'],'fir_tree_01':['twig_alpha'],'pine_tree_01':['twig_alpha'],'grass_medium_01':['Alpha','dry_diff'],'grass_medium_02':['Alpha','dry_diff'],'grass_bermuda_01':['Alpha'],'periwinkle_plant':['Alpha'],'celandine_01':['Alpha'],'dandelion_01':['Alpha'],'nettle_plant':['Alpha','opacity'],'tree_small_02':['leaves_alpha']}
for a,ks in al.items():
    j=json.load(open(a+'.files.json'))
    for k in ks:
        if k in j:
            x=j[k]['1k']; f='png' if 'png' in x else 'jpg'; G(x[f]['url'],f'{a}/{k}.png')
for t in 'bark_platanus japanese_zelkova_bark trident_maple_bark sakura_bark pine_bark palm_bark palm_tree_bark bark_brown_02 japanese_hackberry_bark bark_willow chinese_hackberry_bark'.split():
    G(f'https://api.polyhaven.com/files/{t}',t+'.json'); j=json.load(open(t+'.json')); os.makedirs('bark',exist_ok=True)
    for k in ('Diffuse','AO','Displacement'):
        if k in j: G(j[k]['1k']['jpg' if 'jpg' in j[k]['1k'] else 'png']['url'],f'bark/{t}_{k}.jpg')
