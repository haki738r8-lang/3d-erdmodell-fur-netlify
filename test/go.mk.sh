#!/bin/bash
# go.mk.sh LON LAT RADIUS WOLKEN SCHATTEN MODUS
cat <<J
(async()=>{const a=__app;a.viewer.scene.msaaSamples=1;for(const k in a.QUAL){a.QUAL[k].r=$3;a.QUAL[k].cars=14}a.S.on.shadows=$5;a.S.on.clouds=$4;a.S.mode="$6";if(!document.getElementById("hid"))document.head.insertAdjacentHTML("beforeend","<style id=hid>body>*:not(#globe){visibility:hidden!important}</style>");a.jump($1,$2,120,-50,0,60);a.viewer.useDefaultRenderLoop=false;clearInterval(window.__r);clearTimeout(window.__t);const lp=()=>{a.viewer.render();const g=a.viewer.scene.context._gl,p=new Uint8Array(4);g.readPixels(0,0,1,1,g.RGBA,g.UNSIGNED_BYTE,p);window.__t=setTimeout(lp,4000)};lp();return 1})()
J
