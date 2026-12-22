# view.sh name lon lat range pitch hd h mode "extra js"
G="(async()=>{const a=__app;a.S.mode='$8';a.S.on.houses=0;$9;a.jump($2,$3,$4,$5,$6,$7);const t=Date.now();await new Promise(r=>setTimeout(r,2500));while(!a.viewer.scene.globe.tilesLoaded&&Date.now()-t<16000)await new Promise(r=>setTimeout(r,300));a.S.on.houses=${H:-0}})()"
cd /home/user/erde; PORT=8132 timeout 118 node test/shot.mjs sk_$1 "$G" ${WAIT:-32} ${VW:-800} ${VH:-450} 2>&1 | grep -vE "CORS|429|ERR_FAILED"
