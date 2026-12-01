import * as T from "three";
import {OrbitControls} from "/lib/OrbitControls.js";

const canvas=document.querySelector("#view"), camera=new T.OrthographicCamera(-1,1,1,-1,.01,20);
const scenes=[new T.Scene(),new T.Scene()], roots=[new T.Group(),new T.Group()];
const marks=new T.Group(), ray=new T.Raycaster();
let renderer, orbit, pickMesh, tool="inspect", onMark, drawing=null, sourceData=null;

function array(text, Type) {
    const binary=atob(text), bytes=new Uint8Array(binary.length);
    for(let i=0;i<bytes.length;i++) bytes[i]=binary.charCodeAt(i);
    return new Type(bytes.buffer);
}

function indexed(pos, indices) {
    const geo=new T.BufferGeometry();
    geo.setAttribute("position",pos);
    geo.setIndex(new T.BufferAttribute(indices,1));
    return geo;
}

function primitive(group, geom, material, Type) {
    const obj=new Type(geom,material);
    group.add(obj);
    return obj;
}

function build(group, data, sheet, color) {
    const pos=new T.BufferAttribute(array(data.p,Float32Array),3);
    const geo=indexed(pos,array(data.f,Uint32Array));
    geo.computeVertexNormals();
    const material=new T.MeshPhongMaterial({color,side:T.DoubleSide,shininess:12,flatShading:sheet,polygonOffset:true,polygonOffsetFactor:1,polygonOffsetUnits:1});
    const face=primitive(group,geo,material,T.Mesh);
    if(sheet) wire(group,data,pos,geo);
    return face;
}

function wire(group,data,pos,geo) {
    const line=()=>new T.LineBasicMaterial({color:0x204c41,transparent:true,opacity:.67});
    primitive(group,new T.WireframeGeometry(geo),line(),T.LineSegments);
    if(data.e) primitive(group,indexed(pos,array(data.e,Uint32Array)),line(),T.LineSegments);
    if(data.i) primitive(group,indexed(pos,array(data.i,Uint32Array)),new T.PointsMaterial({size:.008,color:0xe4b47c}),T.Points);
}

function clear(group) {
    for(const child of [...group.children]) {
        group.remove(child);
        child.geometry.dispose();
        child.material.dispose();
    }
}

function lights(scene,i) {
    scene.background=new T.Color(i?0x233d38:0x293e3c);
    scene.add(new T.HemisphereLight(0xfffcdf,0x778b81,1.8),roots[i]);
    const key=new T.DirectionalLight(0xfff1d5,2.5);
    key.position.set(-1,2,3); scene.add(key);
}

export function fit() {
    camera.position.set(.18,.32,2.3); camera.up.set(0,1,0); camera.zoom=1;
    orbit.target.set(0,0,0); orbit.update(); render();
}

function render() {
    if(!renderer) return;
    const width=canvas.clientWidth, height=canvas.clientHeight, half=width/2;
    renderer.setSize(width,height,false);
    const aspect=half/height, extent=.54*Math.max(.74,1/aspect);
    camera.left=-extent*aspect; camera.right=extent*aspect;
    camera.top=extent; camera.bottom=-extent; camera.updateProjectionMatrix();
    scenes.forEach((scene,i)=>{
        renderer.setViewport(i*half,0,half,height); renderer.setScissor(i*half,0,half,height);
        renderer.render(scene,camera);
    });
}

export function show(source, before, after, mode, boneColor=null) {
    sourceData=source; pickMesh=null;
    roots.forEach(clear);
    const edit=mode==="edit", sheet=mode!=="solid";
    const left=build(roots[0],edit?source:before[sheet?"sheet":"solid"],!edit&&sheet,boneColor??(edit?0xe4d2ad:0x9fcac0));
    if(edit) pickMesh=left;
    const right=build(roots[1],after[sheet?"sheet":"solid"],sheet,boneColor??(sheet?0x88c7a3:0xbed7ab));
    if(sheet) highlight(right.geometry.attributes.position,after.marks);
    marks.visible=edit; render();
}

function highlight(pos, marks) {
    for(const [key,color] of [["smooth",0xff8245],["keep",0x82edcf]]) {
        if(!marks[key]) continue;
        const geo=indexed(pos,array(marks[key],Uint32Array));
        const mat=new T.PointsMaterial({color,size:4,sizeAttenuation:false,depthTest:false});
        primitive(roots[1],geo,mat,T.Points).renderOrder=4;
    }
}

function marker(ids,color,attr) {
    const path=ids.map(id=>new T.Vector3().fromBufferAttribute(attr,id));
    const geo=()=>new T.BufferGeometry().setFromPoints(path);
    const dot=new T.PointsMaterial({color,size:9,sizeAttenuation:false,depthTest:false});
    primitive(marks,geo(),dot,T.Points).renderOrder=5;
    if(ids.length>1) primitive(marks,geo(),new T.LineBasicMaterial({color,depthTest:false}),T.Line).renderOrder=5;
}

export function annotate(list) {
    clear(marks);
    if(sourceData && pickMesh) for(const m of list) marker(m.vertices,m.action==="keep"?0x82edcf:0xff8245,pickMesh.geometry.attributes.position);
    render();
}

function hit(e) {
    if(!pickMesh) return null;
    const r=canvas.getBoundingClientRect(), x=(e.clientX-r.left)/(r.width/2), y=(e.clientY-r.top)/r.height;
    if(x<0 || x>1 || y<0 || y>1) return null;
    ray.setFromCamera(new T.Vector2(x*2-1,1-y*2),camera);
    const h=ray.intersectObject(pickMesh)[0];
    if(!h) return null;
    const attr=pickMesh.geometry.attributes.position,vec=new T.Vector3();
    const ids=[h.face.a,h.face.b,h.face.c];
    return ids.sort((a,b)=>vec.fromBufferAttribute(attr,a).distanceToSquared(h.point)-vec.fromBufferAttribute(attr,b).distanceToSquared(h.point))[0];
}

function down(e) {
    if(tool==="inspect" || e.button!==0) return;
    const id=hit(e);
    if(id===null) return;
    e.stopImmediatePropagation(); orbit.enabled=false; canvas.setPointerCapture(e.pointerId);
    drawing=[id]; dotDraft();
}

function dotDraft() {
    clear(marks); marker(drawing,tool==="keep"?0x82edcf:0xff8245,pickMesh.geometry.attributes.position); render();
}

function move(e) {
    if(!drawing || tool!=="keep") return;
    const id=hit(e);
    if(id!==null && id!==drawing.at(-1)) { drawing.push(id); dotDraft(); }
}

function up() {
    if(!drawing) return;
    const path=drawing; drawing=null; orbit.enabled=true;
    const ids=path.length<=64?path:Array.from({length:64},(_,i)=>path[Math.round(i*(path.length-1)/63)]);
    onMark(tool,ids);
}

export function setTool(value) { tool=value; }
export function start(callback) {
    onMark=callback;
    renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:false});
    renderer.setPixelRatio(Math.min(devicePixelRatio,1.6));renderer.setScissorTest(true);
    scenes.forEach(lights); scenes[0].add(marks);
    canvas.addEventListener("pointerdown",down,true); canvas.addEventListener("pointermove",move);
    canvas.addEventListener("pointerup",up); canvas.addEventListener("pointercancel",up);
    orbit=new OrbitControls(camera,canvas);orbit.minZoom=.4;orbit.maxZoom=18;
    orbit.addEventListener("change",render);new ResizeObserver(render).observe(canvas);
    fit();
}


const lossGroup=new T.Group();
export function showLoss(data,sheet) {
    clear(lossGroup);
    if(data) {
        const face=build(lossGroup,data,sheet,0xff7942);
        face.material.dispose();
        face.material=new T.MeshBasicMaterial({color:0xf07939,side:T.DoubleSide,transparent:true,opacity:.85,depthTest:false});
        face.renderOrder=3;
    }
    scenes[0].add(lossGroup);render();
}

export function focusLoss() {
    if(!lossGroup.children.length) return;
    const box=new T.Box3().setFromObject(lossGroup);
    focusRegion(box.getCenter(new T.Vector3()).toArray(),box.getSize(new T.Vector3()).length());
}

export function focusRegion(point,span) {
    const center=new T.Vector3(...point);
    const direction=camera.position.clone().sub(orbit.target).normalize();
    orbit.target.copy(center);camera.position.copy(center).addScaledVector(direction,2.3);
    camera.zoom=Math.min(10,Math.max(1,.8/Math.max(span,.03)));
    orbit.update();render();
}

export function resetGeometry() {
    roots.forEach(clear);clear(marks);clear(lossGroup);pickMesh=null;sourceData=null;render();
}

export function showPart(source, selection, solid) {
    roots.forEach(clear);clear(marks);clear(lossGroup);
    sourceData=source;marks.visible=true;
    pickMesh=build(roots[0],source,false,0xd8cba8);
    build(roots[1],solid,false,0xd8cba8);
    if(selection) {
        const pos=pickMesh.geometry.attributes.position;
        const geo=indexed(pos,array(selection,Uint32Array));
        geo.setAttribute("normal",pickMesh.geometry.attributes.normal);
        const mat=new T.MeshPhongMaterial({color:0xe57539,side:T.DoubleSide,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2});
        primitive(roots[0],geo,mat,T.Mesh);
    }
    render();
}

export function clickSurface(callback) {
    let press=null;
    canvas.addEventListener("pointerdown",e=>{press=e.button===0?[e.clientX,e.clientY,e.pointerId]:null;});
    canvas.addEventListener("pointercancel",()=>{press=null;});
    canvas.addEventListener("pointerup",e=>{
        const start=press;press=null;
        if(!start || e.pointerId!==start[2] || Math.hypot(e.clientX-start[0],e.clientY-start[1])>4) return;
        const id=hit(e);
        if(id!==null) callback(id);
    });
}

export function orient(direction,up) {
    camera.up.fromArray(up).normalize();
    camera.position.fromArray(direction).normalize().multiplyScalar(2.3);
    camera.zoom=1;orbit.target.set(0,0,0);orbit.update();render();
}

export function focusPart(triangles) {
    if(!triangles || !pickMesh) return;
    const pos=pickMesh.geometry.attributes.position,box=new T.Box3(),point=new T.Vector3();
    for(const id of array(triangles,Uint32Array)) box.expandByPoint(point.fromBufferAttribute(pos,id));
    focusRegion(box.getCenter(new T.Vector3()).toArray(),box.getSize(new T.Vector3()).length());
}
