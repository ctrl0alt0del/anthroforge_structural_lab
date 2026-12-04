import * as T from "three";
import {OrbitControls} from "/lib/OrbitControls.js";
import {$,S,packed} from "./state.js";
const world=new T.Scene(),content=new T.Group(),cam=new T.OrthographicCamera(-1,1,1,-1,.001,1000);
const ray=new T.Raycaster(),target=new T.Vector3();let renderer,orbit,sourceMesh,press,extent=1;
let surfaceCache=null;
let picked=null;
let handlesMesh=null,selectHandle=null;
export const colors=["#a688cc","#e4a451","#51a89b"],palette=["#75a89e","#c9a561","#7facc0","#b58baf","#adc681","#e0aa8e","#739694","#debf65","#9c94c6","#b2b892","#629bb1","#cc8a73"];
export function init(click){
 const canvas=$("canvas");renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,2));
 world.add(content,new T.HemisphereLight(0xfff7e4,0x82978f,1.9));
 const key=new T.DirectionalLight(0xfff1d6,1.75);key.position.set(-2,2.5,3);world.add(key);
 orbit=new OrbitControls(cam,canvas);orbit.addEventListener("change",draw);
 canvas.addEventListener("pointerdown",e=>{press=[e.clientX,e.clientY,e.button];});
 canvas.addEventListener("pointerup",e=>{if(press?.[2]===0&&Math.hypot(e.clientX-press[0],e.clientY-press[1])<4)hit(e,click);press=null;});
 new ResizeObserver(resize).observe(canvas);$("fit").onclick=fit;resize();
}
function resize(){
 if(!renderer)return;const canvas=$("canvas"),w=canvas.clientWidth,h=canvas.clientHeight;if(!w||!h)return;
 renderer.setSize(w,h,false);const aspect=w/h;
 cam.top=extent*Math.max(1,1/aspect);cam.bottom=-cam.top;cam.left=-cam.top*aspect;cam.right=-cam.left;
 cam.updateProjectionMatrix();draw();
}
function hit(e,click){
 if(!S.data)return;const box=$("canvas").getBoundingClientRect();
 ray.setFromCamera(new T.Vector2(2*(e.clientX-box.left)/box.width-1,1-2*(e.clientY-box.top)/box.height),cam);
 if(handlesMesh){ray.params.Points.threshold=extent*.022/cam.zoom;const item=ray.intersectObject(handlesMesh)[0];if(item){selectHandle(item.index);return;}}
 if(!sourceMesh)return;
 const item=ray.intersectObject(sourceMesh)[0];if(!item)return;
 const ids=[item.face.a,item.face.b,item.face.c],pos=sourceMesh.geometry.attributes.position;
 const idx=ids.sort((a,b)=>target.fromBufferAttribute(pos,a).distanceToSquared(item.point)-target.fromBufferAttribute(pos,b).distanceToSquared(item.point))[0];
 click(item.faceIndex,S.data.faces[idx]);
}
export function fit(){
 if(!S.data)return;
 const p=S.data.xyz,box=new T.Box3().setFromArray(p),centre=box.getCenter(new T.Vector3()),size=box.getSize(new T.Vector3()).length();
 const right=new T.Vector3().crossVectors(new T.Vector3(...S.data.up),new T.Vector3(...S.data.eye)).normalize();
 const up=new T.Vector3(...S.data.up),aspect=$("canvas").clientWidth/$("canvas").clientHeight;
 let height=0;for(let i=0;i<p.length;i+=3){target.fromArray(p,i).sub(centre);height=Math.max(height,Math.abs(target.dot(up)),Math.abs(target.dot(right))/aspect);}
 extent=height*1.16/Math.max(1,1/aspect);cam.zoom=1;cam.up.copy(up);cam.position.fromArray(S.data.eye).multiplyScalar(size*2).add(centre);
 orbit.target.copy(centre);orbit.minZoom=.25;orbit.maxZoom=18;orbit.update();resize();
}
export function clear(){
 sourceMesh=null;picked=null;handlesMesh=null;selectHandle=null;
 for(const o of [...content.children]){content.remove(o);if(o.geometry!==surfaceCache?.g)o.geometry.dispose();o.material.dispose();}
}
export function mark(id){
 if(picked){content.remove(picked);picked.geometry.dispose();picked.material.dispose();picked=null;}
 if(id==null)return;
 const pos=S.data.xyz.slice(id*3,id*3+3);
 picked=new T.Points(geo(pos,null),new T.PointsMaterial({color:"#ffc15b",size:9,sizeAttenuation:false,depthTest:false,transparent:true}));
 picked.renderOrder=5;content.add(picked);draw();
}
export function draw(){if(renderer)renderer.render(world,cam);}
export function fitHandles(points,index,select){
 const data=new Float32Array(points.flat()),g=geo(data,null);
 handlesMesh=new T.Points(g,new T.PointsMaterial({color:"#f3b358",size:6,sizeAttenuation:false,depthTest:false}));
 handlesMesh.renderOrder=4;content.add(handlesMesh);selectHandle=select;
 const mark=new T.Points(geo(data.slice(index*3,index*3+3),null),new T.PointsMaterial({color:"#be361d",size:12,sizeAttenuation:false,depthTest:false}));
 mark.renderOrder=5;content.add(mark);
}
export const cameraState=()=>({eye:cam.position.toArray(),target:orbit.target.toArray(),up:cam.up.toArray(),zoom:cam.zoom});
export function restoreCamera(saved){
 if(!saved)return;
 if(![saved.eye,saved.target,saved.up].every(v=>Array.isArray(v)&&v.length===3&&v.every(Number.isFinite))||!Number.isFinite(saved.zoom))return;
 cam.position.fromArray(saved.eye);orbit.target.fromArray(saved.target);cam.up.fromArray(saved.up);
 cam.zoom=Math.min(18,Math.max(.25,saved.zoom));cam.updateProjectionMatrix();orbit.update();draw();
}
function geo(points,indices){
 const g=new T.BufferGeometry();g.setAttribute("position",new T.BufferAttribute(points,3));
 if(indices)g.setIndex(new T.BufferAttribute(indices,1));return g;
}
function faceObject(g,color,alpha,vertexColors=false){
 if(!g.attributes.normal)g.computeVertexNormals();const m=new T.MeshPhongMaterial({color,vertexColors,side:T.DoubleSide,transparent:alpha<1,opacity:alpha,depthWrite:alpha===1,shininess:17,polygonOffset:true,polygonOffsetFactor:1});
 const o=new T.Mesh(g,m);content.add(o);return o;
}
export function lines(points,indices,color,opacity=1){
 const m=new T.LineBasicMaterial({color,transparent:opacity<1,opacity});
 const o=new T.LineSegments(geo(points,indices),m);content.add(o);return o;
}
export function body(payload,color="#d6c7a5",alpha=1,positions=null){
 return faceObject(geo(positions??packed(payload.points,Float32Array),packed(payload.faces,Uint32Array)),color,alpha);
}
export function source(field=null,mask=null,alpha=1){
 const {xyz,faces,fields}=S.data;
 if(!mask&&surfaceCache?.data===S.data&&surfaceCache.field===field){sourceMesh=faceObject(surfaceCache.g,0xffffff,alpha,true);return sourceMesh;}
 const indexed=geo(xyz,faces),g=indexed.toNonIndexed(),attrs=new Float32Array(faces.length*3);indexed.dispose();
 const paletteColors=[...(field==="initial"||field==="dimension"?colors:palette)].map(c=>new T.Color(c));
 const ivory=new T.Color("#d8caaa"),orange=new T.Color("#ed914a");
 for(let f=0;f<faces.length/3;f++){
  const c=mask?.has(f)?orange:field?paletteColors[fields[field][f]%paletteColors.length]:ivory;
  for(let i=0;i<3;i++)c.toArray(attrs,9*f+i*3);
 }
 if(!mask){surfaceCache?.g.dispose();surfaceCache={data:S.data,field,g};}
 g.setAttribute("color",new T.BufferAttribute(attrs,3));sourceMesh=faceObject(g,0xffffff,alpha,true);return sourceMesh;
}
export function borders(){lines(S.data.xyz,S.data.edgeIds,"#183c36");}
export function guide(model){
 const p=packed(model.points,Float32Array),f=packed(model.faces,Uint32Array),e=packed(model.edges,Uint32Array);
 if(f.length)faceObject(geo(p,f),"#67bbae",1);
 if(e.length)lines(p,e,"#ffcd70");
 const points=new T.Points(geo(p,null),new T.PointsMaterial({color:f.length?"#b7dabd":"#ffd98a",size:3,sizeAttenuation:false}));
 content.add(points);
}
export function legend(items){
 $("legend").replaceChildren(...items.map(([text,color])=>{const s=document.createElement("span"),i=document.createElement("i");i.style.background=color;s.append(i,text);return s;}));
}
export function polyline(points,color){
 if(!points?.length)return;
 const g=new T.BufferGeometry().setFromPoints(points.map(p=>new T.Vector3(...p)));
 const o=new T.Line(g,new T.LineBasicMaterial({color,transparent:true,depthTest:false}));o.renderOrder=4;content.add(o);
}
