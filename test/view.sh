# view.sh name lon lat range pitch hd h mode [extra js] — erst Boden, dann Häuser
G="(async()=>{const a=__app;a.S.mode='$8';a.S.on.houses=0;$9;a.jump($2,$3,$4,$5,$6,$7);const t=Date.now();await new Promise(r=>setTimeout(r,2500));while(!a.viewer.scene.globe.tilesLoaded&&Date.now()-t<28000)await new Promise(r=>setTimeout(r,300));a.S.on.houses=1})()"
timeout 115 node test/shot.mjs $1 "$G" ${WAIT:-58} ${VW:-800} ${VH:-450} $MOB 2>&1 | grep -vE "CORS|429|ERR_FAILED"
