# v.sh name lon lat range pitch heading height mode — wie test/view.sh, aber mit mehr Zeit und ohne Oberfläche
cd /home/user/erde; rm -f test/$1.png
G="(async()=>{const a=__app;document.head.insertAdjacentHTML('beforeend','<style>body>*:not(#globe){display:none!important}</style>');a.S.mode='$8';a.S.on.houses=0;a.S.on.flights=0;a.S.on.traffic=${TR:-0};a.jump($2,$3,$4,$5,$6,$7);const t=Date.now();await new Promise(r=>setTimeout(r,2500));while(!a.viewer.scene.globe.tilesLoaded&&Date.now()-t<28000)await new Promise(r=>setTimeout(r,300));a.S.on.houses=1})()"
PORT=8131 timeout 280 node test/shot.mjs $1 "$G" ${WAIT:-60} ${VW:-800} ${VH:-450} 2>&1 | grep -vE "CORS|429|ERR_FAILED" | cut -c1-700
