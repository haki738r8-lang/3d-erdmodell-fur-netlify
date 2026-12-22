import '../../src/main.js'
import { createClouds, createCloudShell } from '../../src/clouds.js'
const C=window.Cesium,a=window.__app,v=a.viewer,S=a.S
const clouds=createClouds(C,v),shell=createCloudShell(C,v)
const T=window.__sky={clouds,shell,cover:.45,q:'mid',on:1,C}
v.scene.preUpdate.addEventListener(()=>{
  clouds.update({cover:T.cover,night:S.night,windDir:250,windSpeed:6,quality:T.q,enabled:!!T.on,alt:S.alt,live:S.mode==='live'})
  shell.update({visible:true,alpha:1}); for(let i=0;i<v.imageryLayers.length;i++){const l=v.imageryLayers.get(i);if(l.dayAlpha===.92)l.show=false}
})
import { waterShader } from '../../src/water.js'
import { Mesh, glb } from '../../src/mesh.js'
const ws=waterShader(C), D=Math.PI/180
T.water=async(lon,lat,h,R=2000)=>{const m=new Mesh();m.quad([-R,-R,0],[R,-R,0],[R,R,0],[-R,R,0],[90,90,90],[0],[0,0,2*R,0,2*R,2*R,0,2*R])
  const o=await C.Model.fromGltfAsync({gltf:glb(m,{doubleSided:true}),upAxis:C.Axis.Z,forwardAxis:C.Axis.X,customShader:ws,modelMatrix:C.Transforms.eastNorthUpToFixedFrame(C.Cartesian3.fromDegrees(lon,lat,h)),environmentMapOptions:{enabled:false}}); v.scene.primitives.add(o);T.w=o}
const sm=(a,b,x)=>{x=Math.min(1,Math.max(0,(x-a)/(b-a)));return x*x*(3-2*x)}
v.scene.preUpdate.addEventListener(()=>{ const L=v.scene.context.uniformState.lightDirectionWC,up=C.Ellipsoid.WGS84.geodeticSurfaceNormal(v.camera.positionWC),el=S.mode==='live'?Math.asin(C.Cartesian3.dot(L,up))/D:48
  const cl=S.mode==='live'?T.cover*.5:0,warm=sm(16,0,el),k=sm(-2,14,el)*(1-.55*cl); ws.setUniform('u_time',performance.now()/1000%3600);ws.setUniform('u_night',S.night);ws.setUniform('u_cloud',cl);ws.setUniform('u_sun',new C.Cartesian3(1.45*k,(1.35-.5*warm)*k,(1.2-.87*warm)*k))})
