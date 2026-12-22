import subprocess,sys
S={'n1':(5.5,'stSwing stSlideTower stClimbNet stPlayhouse stCarousel stSandbox'),'n2':(5.0,'stNestSwing stSeesaw stBasket stBalance stTableTennis stBusStop stClimbFrame'),'n3':(2.4,'stLampOld stBench stBenchBack stBin stHydrant stTraffic stPostBox stTableSet stTrash stCabinet stBikeRack')}
for k in sys.argv[1:]:
    sp,L=S[k]; L=L.split(); it=[]
    for i,m in enumerate(L): y=(i-(len(L)-1)/2)*sp; it+=[f'{m}:{sp*.7}:{y}:-35',f'{m}_far:{-sp*.7}:{y}:-35']
    W=len(L)*sp; subprocess.run(['bash','shot.sh',k,'1300','560',str(W*1.15),'0',str(W*.36),'0','0',str(sp*.18),'52','--',*it])
