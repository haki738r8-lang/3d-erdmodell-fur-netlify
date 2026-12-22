#!/bin/bash
# street.mk.sh LON LAT HOEHE PITCH -> Kamera auf Gehweg der naechsten Strasse
cat <<J
(async()=>{const a=__app,C=Cesium,D=Math.PI/180;const X=$1,Y=$2,kx=111320*Math.cos(Y*D),ky=110574;let b=null;
for(const t of a.tiles.values())if(t.roads)for(const r of t.roads){if(r.foot||r.br||r.len<50||r.w<5)continue;for(let i=0;i+5<r.pts.length;i+=3){const p=r.pts,dx=(p[i+3]-p[i])*kx,dy=(p[i+4]-p[i+1])*ky,l=Math.hypot(dx,dy);if(l<12)continue;const d=Math.hypot((p[i]-X)*kx,(p[i+1]-Y)*ky)-Math.min(l,60);if(!b||d<b.d)b={d,x:p[i],y:p[i+1],z:p[i+2],h:Math.atan2(dx,dy),dx:dx/l,dy:dy/l,w:r.w,c:r.c}}}
if(!b)return "keine Strasse";const o=b.w/2+1,lon=b.x+(b.dx*4+b.dy*o)/kx,lat=b.y+(b.dy*4-b.dx*o)/ky;
a.viewer.camera.setView({destination:C.Cartesian3.fromDegrees(lon,lat,b.z+$3),orientation:{heading:b.h-8*D,pitch:$4*D,roll:0}});a.measure();return [b.c,b.w,b.d|0,lon,lat,b.z]})()
J
