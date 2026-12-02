const $ = id => document.getElementById(id);
const val = id => Number($(id).value);
const names = ["0D · Point","1D · Curve","2D · Sheet"];
const titles = {pelvis:"Hip bone",bulb_sweep:"Bulb and stem",branch:"Branching tube"};
const title = k => titles[k] || (k[0].toUpperCase()+k.slice(1).replaceAll("_"," "));
const pct = n => (100*n).toFixed(1)+"%";
const dot = (a,b) => a.reduce((sum,x,i)=>sum+x*b[i],0);
const plus = (a,b,k=1) => a.map((x,i)=>x+k*b[i]);
const lerp = (a,b,t) => a.map((x,i)=>x+(b[i]-x)*t);
const center = points => points.reduce((s,p)=>plus(s,p,1/points.length),points[0].map(()=>0));
const extent = (p,i) => [p.reduce((a,v)=>Math.min(a,v[i]),Infinity),p.reduce((a,v)=>Math.max(a,v[i]),-Infinity)];
let cases;
let sample=0;
function options(id,items) {
  $(id).replaceChildren(...items.map(([value,text])=>new Option(text,value)));
}
function selection() {
  const c=cases[$("specimen").value], base=c.regions[val("region")];
  const r=$("policy").value==="tree" && base.trunk?base.trunk:base;
  return {c,r,base,p:r.pieces[val("piece")],method:$("method").value};
}
function ctx(id) {
  const c=$(id).getContext("2d");
  c.clearRect(0,0,c.canvas.width,c.canvas.height);
  return c;
}
function layout(points,canvas) {
  const [x,X]=extent(points,0), [y,Y]=extent(points,1);
  const k=.86*Math.min(canvas.width/Math.max(X-x,1e-9),canvas.height/Math.max(Y-y,1e-9));
  return v=>[(v[0]-(x+X)/2)*k+canvas.width/2,canvas.height/2-(v[1]-(y+Y)/2)*k,(v[2]||0)*k];
}
function project(c,cloud,canvas) {
  const a=val("angle")*Math.PI/180, cs=Math.cos(a), sn=Math.sin(a);
  const [u,v,w]=[0,1,2].map(i=>c.axes.map(row=>row[i]));
  const view=p=>[dot(p,u)*cs+dot(p,w)*sn,dot(p,v),dot(p,w)*cs-dot(p,u)*sn];
  const screen=layout(cloud.map(view),canvas);
  return p=>screen(view(p));
}
function trace(c,points,closed=true) {
  c.moveTo(points[0][0],points[0][1]);
  for(const p of points.slice(1)) c.lineTo(p[0],p[1]);
  if(closed) c.closePath();
}
function line(c,points,colour,width=1,closed=false) {
  if(!points.length) return;
  c.beginPath();
  trace(c,points,closed);
  c.strokeStyle=colour;
  c.lineWidth=width;
  c.stroke();
}
function signed(a,b,c) {
  return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
}
function silhouette(c,points,faces) {
  c.beginPath();
  for(const f of faces) {
    const tri=f.map(i=>points[i]);
    if(signed(...tri)>0) trace(c,tri);
  }
  c.fillStyle="#e1e4da";
  c.fill();
}
let ghost={};
function drawSource(c,model,view) {
  if(ghost.model!==model || ghost.angle!==val("angle")) {
    const layer=new OffscreenCanvas(c.canvas.width,c.canvas.height);
    silhouette(layer.getContext("2d"),model.vertices.map(view),model.faces);
    ghost={model,angle:val("angle"),layer};
  }
  c.drawImage(ghost.layer,0,0);
}
function lighting(tri) {
  const a=plus(tri[1],tri[0],-1), b=plus(tri[2],tri[0],-1);
  const n=[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  return .55+.45*Math.abs(dot(n,[-.27,-.44,.85]))/Math.max(Math.hypot(...n),1e-12);
}
function scanRow(buf,tri,area,bounds,y,colour) {
  const [a,b,c]=tri;
  for(let x=bounds[0];x<=bounds[1];x++) {
    const u=((b[0]-x-.5)*(c[1]-y-.5)-(b[1]-y-.5)*(c[0]-x-.5))/area;
    const v=((c[0]-x-.5)*(a[1]-y-.5)-(c[1]-y-.5)*(a[0]-x-.5))/area;
    const w=1-u-v, i=y*buf.width+x, z=u*a[2]+v*b[2]+w*c[2];
    if(Math.min(u,v,w)<0 || z<=buf.depth[i]) continue;
    buf.depth[i]=z;
    const edge=Math.min(u,v,w)<.025?.84:1;
    for(let channel=0;channel<3;channel++) buf.pixels[i*4+channel]=colour[channel]*edge;
    buf.pixels[i*4+3]=255;
  }
}
function rasterTriangle(buf,tri,rgb) {
  const area=signed(...tri);
  if(Math.abs(area)<1e-5) return;
  const [xmin,xmax]=extent(tri,0), [ymin,ymax]=extent(tri,1);
  const bounds=[Math.max(0,Math.floor(xmin)),Math.min(buf.width-1,Math.ceil(xmax))];
  const colour=rgb.map(n=>n*lighting(tri)), stop=Math.min(buf.height-1,Math.ceil(ymax));
  for(let y=Math.max(0,Math.floor(ymin));y<=stop;y++) scanRow(buf,tri,area,bounds,y,colour);
}
function surface(c,points,faces,rgb) {
  const {width,height}=c.canvas, layer=new OffscreenCanvas(width,height);
  const context=layer.getContext("2d"), image=context.createImageData(width,height);
  const depth=new Float32Array(width*height).fill(-Infinity);
  const buf={width,height,depth,pixels:image.data};
  for(const f of faces) rasterTriangle(buf,f.map(i=>points[i]),rgb);
  context.putImageData(image,0,0);
  c.drawImage(layer,0,0);
}
function uvChart(c,uv,faces) {
  const view=layout(uv,c.canvas), pts=uv.map(view);
  const signs=faces.map(f=>signed(...f.map(i=>pts[i])));
  const orientation=Math.sign(signs.reduce((a,b)=>a+b,0));
  const good=new Path2D(), bad=new Path2D();
  faces.forEach((f,i)=>trace(signs[i]*orientation<=0?bad:good,f.map(j=>pts[j])));
  c.fillStyle="#bcdfd3";
  c.fill(good);
  c.fillStyle="#e09367";
  c.fill(bad);
  c.strokeStyle="#588578";
  c.lineWidth=.6;
  c.stroke(good);
  c.stroke(bad);
}
function marker(c,p) {
  c.beginPath();
  c.arc(p[0],p[1],4.5,0,2*Math.PI);
  c.fillStyle="#7b321d";
  c.fill();
  c.strokeStyle="#fff";
  c.lineWidth=1.5;
  c.stroke();
}
function sheetWorld(c,p,method,view) {
  const field=p.methods[method];
  const mid=p.mid.map((x,i)=>lerp(x,field.edited_mid[i],val("bend")/100));
  const h=p.offsets.map((x,i)=>lerp(x,field.edited_offsets[i],(val("size")-100)/10));
  const vertices=[...mid.map((x,i)=>plus(x,h[i],-1)),...mid.map((x,i)=>plus(x,h[i]))];
  const n=mid.length, rim=p.boundary;
  const walls=rim.flatMap((a,i)=>{const b=rim[(i+1)%rim.length];return [[a,b,b+n],[a,b+n,a+n]];});
  const faces=[...p.faces,...p.faces.map(f=>f.map(i=>i+n)),...walls];
  surface(c,vertices.map(view),faces,[88,163,144]);
  marker(c,view(mid[sample]));
}
function sheet(w,l,p,v,m) {
  const field=p.methods[m];
  if(!field) return empty("This chart has no usable coordinates for the selected method.");
  sample=Math.min(sample,p.mid.length-1);
  sheetWorld(w,p,m,v);
  uvChart(l,field.uv,p.faces);
  marker(l,layout(field.uv,l.canvas)(field.uv[sample]));
  const thickness=2*Math.hypot(...p.offsets[sample]);
  $("world-note").textContent="The dot marks the same middle-sheet sample in both views. Its original thickness is "+thickness.toFixed(4)+" source-coordinate units.";
  $("local-note").textContent="Click a UV vertex to locate it on the sheet. Selected (u, v) = ("+field.uv[sample].map(x=>x.toFixed(3)).join(", ")+"). "+field.flips+" flips, "+field.collapsed+" collapsed triangles, "+field.overlaps+" intersecting pairs.";
}
function pickSample(event) {
  const {r,p,method}=selection();
  if(r.dim!==2 || !p?.methods[method]) return;
  const canvas=$("local"), bounds=canvas.getBoundingClientRect();
  const x=(event.clientX-bounds.left)*canvas.width/bounds.width, y=(event.clientY-bounds.top)*canvas.height/bounds.height;
  const uv=p.methods[method].uv, view=layout(uv,canvas);
  const dist=uv.map(v=>{const point=view(v);return Math.hypot(point[0]-x,point[1]-y);});
  sample=dist.indexOf(Math.min(...dist));
  render();
}
function selectedStation(p) {
  return Math.round((p.contours.length-1)*val("station")/100);
}
function ringAt(p,i,edit) {
  const ring=p.contours[i];
  if(!ring || ring[0][0]===null) return [];
  const j=Math.floor(p.centers.length/2), d=plus(p.centers[i],p.centers[j],-1);
  const gain=(val("size")/100-1)*Math.exp(-dot(d,d)/(.16*p.s.at(-1))**2);
  return ring.map(([x,y])=>[x*(edit?1+gain:1),y]);
}
function curve(w,l,p,v) {
  const active=selectedStation(p), chosen=ringAt(p,active,true), original=ringAt(p,active,false);
  p.contours.forEach((_,i)=>{
    const ring=ringAt(p,i,true).map(([x,y])=>v(plus(plus(p.centers[i],p.axes[i][0],x),p.axes[i][1],y)));
    line(w,ring,i===active?"#964b25":"#bdab89",i===active?3:1,true);
  });
  line(w,p.centers.map(v),"#994d24",3);
  if(chosen.length) drawSection(l,original,chosen);
  $("station-out").textContent=(100*p.s[active]/p.s.at(-1)).toFixed(0)+"%";
  $("world-note").textContent=p.closed?"Closed path with a periodic seam.":"Open spline path. One physical station is highlighted.";
  const twist=p.measures[active][2];
  $("local-note").textContent=chosen.length?"At s = "+p.s[active].toFixed(3)+", measured width × height is "+p.measures[active].slice(0,2).map(x=>x.toFixed(3)).join(" × ")+". Major-axis angle modulo 180° is "+(twist===null?"ambiguous":(twist*180/Math.PI).toFixed(1)+"°")+".":"No closed section at this station.";
}
function drawSection(c,base,edited) {
  const view=layout([...base,...edited],c.canvas);
  line(c,base.map(view),"#8d9d93",4,true);
  line(c,edited.map(view),"#9a512c",2,true);
}
function ball(w,l,p,v,r) {
  const basis=[0,1,2].map(i=>p.axes.map(row=>row[i]));
  const vertices=p.local.map(row=>row.reduce((s,x,i)=>plus(s,basis[i],x*val("size")/100),p.center));
  surface(w,vertices.map(v),p.faces,[168,130,186]);
  const point=v(p.center);
  w.beginPath(); w.arc(point[0],point[1],5,0,2*Math.PI); w.fillStyle="#421e5b"; w.fill();
  const xy=p.local.map(x=>x.slice(0,2)), view=layout(xy,l.canvas);
  for(const x of xy.map(view)) l.fillRect(x[0],x[1],2,2);
  $("world-note").textContent="Point marks the area-weighted centre. Size changes about that point.";
  $("local-note").textContent=r.ambiguous?"Repeated or near-equal eigenvalues leave at least two axes interchangeable.":"Samples projected onto the two leading principal axes.";
}
function empty(text) {
  $("world-note").textContent=text;
  $("local-note").textContent="";
}
function outcome(r,method="uniform") {
  const s=r.screen;
  if(r.dim===2) return "Paired "+pct(r.coverage)+" of the candidate facing skin. "+(s.methods?.[method]?title(method)+" chart screen "+(s.methods[method].passed?"passed.":"failed.")+" Middle-sheet crossings: "+s.middle_crossings+".":"No usable sheet.");
  if(r.dim===1) return "Curve screen "+(s.passed?"passed. ":"failed. ")+s.stations+" stations, "+s.station_faults+" faults. Source coverage "+pct(r.coverage)+". Baseline intersecting triangle pairs: "+(r.cross??"unavailable")+".";
  return s.unique_axes?"Size and oriented principal frame passed.":(s.passed?"Size edit passed. Orientation is ambiguous.":"Compact edit failed its checks.");
}
function render() {
  const {c,r,p,method}=selection(), w=ctx("world"), l=ctx("local");
  const cloud=$("source").checked?c.vertices:(p?.mid||p?.centers||c.vertices);
  const view=project(c,cloud,w.canvas);
  if($("source").checked) drawSource(w,c,view);
  if(!p||p.error) empty(p?.error||"No supported guide for this region.");
  else if(r.dim===2) sheet(w,l,p,view,method);
  else if(r.dim===1) curve(w,l,p,view);
  else ball(w,l,p,view,r);
  $("message").textContent=outcome(r,method);
  $("size-out").textContent=val("size")+"%";
  $("bend-out").textContent=val("bend")+"%";
  $("angle-out").textContent=val("angle")+"°";
}
function pieces() {
  const {r,base}=selection();
  $("policy-wrap").hidden=!base.trunk;
  const word=["Body","Path","Chart"][r.dim];
  options("piece",r.pieces.map((p,i)=>[i,word+" "+(i+1)+(r.dim===2?" · "+p.faces.length+" triangles":"")]));
  $("method-wrap").hidden=$("bend-wrap").hidden=r.dim!==2;
  $("station-wrap").hidden=r.dim!==1;
  $("size-name").textContent=["Size","Section width","Thickness"][r.dim];
  $("local-title").textContent=["Principal coordinates","Cross-section at station","Sheet in (u, v)"][r.dim];
  reset();
}
function regions() {
  const c=cases[$("specimen").value];
  options("region",c.regions.map((r,i)=>[i,names[r.dim]+" · region "+r.id+" · "+pct(r.area)]));
  pieces();
}
function reset() {
  for(const [id,v] of Object.entries({size:100,bend:0,angle:0,station:50})) $(id).value=v;
  render();
}
function matrix() {
  for(const [k,c] of Object.entries(cases)) for(const r of c.regions) {
    const row=$("matrix").insertRow();
    for(const text of [title(k),r.id,names[r.dim],outcome(r)]) row.insertCell().textContent=text;
    if(r.trunk) {
      const alternate=$("matrix").insertRow();
      for(const text of [title(k),r.id,"1D · Longest tree path",outcome(r.trunk)]) alternate.insertCell().textContent=text;
    }
  }
}
function wire() {
  $("local").onclick=pickSample;
  $("specimen").onchange=regions;
  $("region").onchange=pieces;
  $("policy").onchange=pieces;
  for(const id of ["method","piece","bend","size","angle","station","source"]) $(id).oninput=render;
  $("reset").onclick=reset;
}
async function start() {
  const bytes=Uint8Array.from(atob($("payload").textContent.trim()),c=>c.charCodeAt(0));
  const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
  cases=JSON.parse(await new Response(stream).text());
  options("specimen",Object.keys(cases).map(k=>[k,title(k)]));
  const query=new URLSearchParams(location.search), k=query.get("specimen");
  $("specimen").value=Object.hasOwn(cases,k)?k:"bent_plate";
  $("policy").value=query.get("policy")==="tree"?"tree":"all";
  wire();
  regions();
  matrix();
}
start().catch(e=>{$("message").textContent="Could not read the coordinate archive. "+e.message;});
