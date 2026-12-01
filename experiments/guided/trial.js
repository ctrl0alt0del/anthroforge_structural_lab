const el = id => document.getElementById(id);
const canvas = el("view"), ctx = canvas.getContext("2d");
const buffer = document.createElement("canvas"), paint = buffer.getContext("2d");
let cases = [], decisions = [], item, data, vertices, faces, screen, order;
let yaw = -.4, pitch = -.40, zoom = 1, scale, action = "inspect", mark = [], drag;
let elapsed = 0, started = null, ready = false;

function clock() {
  if (started !== null) elapsed += performance.now() - started;
  started = ready && !document.hidden ? performance.now() : null;
}

function mode(value) {
  action = value;
  for (const id of ["inspect","mark"]) el(id).setAttribute("aria-pressed",String(value===id));
}

function fitCanvas() {
  const bounds = canvas.getBoundingClientRect();
  const ratio = Math.min(devicePixelRatio || 1,1.5);
  canvas.width = buffer.width = Math.max(1,Math.round(bounds.width*ratio));
  canvas.height = buffer.height = Math.max(1,Math.round(bounds.height*ratio));
  if (ready) draw();
}

function project() {
  const a = Math.cos(yaw), b = Math.sin(yaw), c = Math.cos(pitch), d = Math.sin(pitch);
  scale = .88*Math.min(canvas.width,canvas.height)*zoom;
  vertices.forEach(([x,y,z],i) => {
    const side = a*x+b*z, depth = -b*x+a*z;
    screen[3*i] = canvas.width/2 + scale*side;
    screen[3*i+1] = canvas.height/2 - scale*(c*y-d*depth);
    screen[3*i+2] = d*y+c*depth;
  });
}

function facet(f) {
  const [i,j,k] = faces[f].map(n=>3*n);
  const ux=screen[j]-screen[i], uy=screen[j+1]-screen[i+1], uz=(screen[j+2]-screen[i+2])*scale;
  const vx=screen[k]-screen[i], vy=screen[k+1]-screen[i+1], vz=(screen[k+2]-screen[i+2])*scale;
  const nx=uy*vz-uz*vy, ny=uz*vx-ux*vz, nz=ux*vy-uy*vx;
  const light = (.35*nx+.42*ny-.84*nz)*Math.sign(-nz)/(Math.hypot(nx,ny,nz)||1);
  const tone = Math.round(100+119*Math.max(0,light));
  paint.fillStyle = paint.strokeStyle = `rgb(${tone+13},${tone+9},${tone})`;
  paint.beginPath(); paint.moveTo(screen[i],screen[i+1]); paint.lineTo(screen[j],screen[j+1]);
  paint.lineTo(screen[k],screen[k+1]); paint.closePath(); paint.fill(); paint.stroke();
}

function draw() {
  project();
  const depth=faces.map(([i,j,k])=>screen[i*3+2]+screen[j*3+2]+screen[k*3+2]);
  order.sort((a,b)=>depth[a]-depth[b]);
  paint.fillStyle="#192f33"; paint.fillRect(0,0,canvas.width,canvas.height); paint.lineWidth=.55;
  order.forEach(facet);
  overlay();
}

function overlay() {
  ctx.drawImage(buffer,0,0);
  ctx.lineWidth=4; ctx.strokeStyle=ctx.fillStyle="#ff9d4e";
  ctx.beginPath();
  mark.forEach((v,i)=>ctx[i?"lineTo":"moveTo"](screen[3*v],screen[3*v+1])); ctx.stroke();
  for (const v of mark) {
    ctx.beginPath(); ctx.arc(screen[3*v],screen[3*v+1],item.action==="smooth"?6:2,0,Math.PI*2); ctx.fill();
  }
  el("accept").disabled = !ready || mark.length<(item.action==="smooth"?1:2);
}

function hit(f,x,y) {
  const [a,b,c]=faces[f].map(i=>3*i);
  const ax=screen[a], ay=screen[a+1], ux=screen[b]-ax, uy=screen[b+1]-ay;
  const vx=screen[c]-ax, vy=screen[c+1]-ay, det=ux*vy-uy*vx;
  if (Math.abs(det)<1e-8) return null;
  const u=((x-ax)*vy-(y-ay)*vx)/det, v=(ux*(y-ay)-uy*(x-ax))/det, w=1-u-v;
  if (Math.min(u,v,w)<0) return null;
  const id = w>=u && w>=v ? a : (u>=v?b:c);
  return [w*screen[a+2]+u*screen[b+2]+v*screen[c+2],id/3];
}

function pick(e) {
  const rect=canvas.getBoundingClientRect();
  const x=(e.clientX-rect.left)*canvas.width/rect.width, y=(e.clientY-rect.top)*canvas.height/rect.height;
  let front=null;
  for (const f of order) { const p=hit(f,x,y); if (p && (!front || p[0]>front[0])) front=p; }
  if (!front) return;
  if (item.action==="smooth") mark=[front[1]];
  else if (mark.at(-1)!==front[1]) mark.push(front[1]);
  overlay();
}

function move(e) {
  if (!ready || !drag) return;
  if (action==="inspect") {
    yaw+=(e.clientX-drag[0])*.009; pitch+=(e.clientY-drag[1])*.009; draw();
  } else if (item.action==="keep") pick(e);
  drag=[e.clientX,e.clientY];
}

async function next() {
  ready=false; started=null; mark=[]; elapsed=0;
  if (decisions.length===cases.length) return finish();
  item=cases[decisions.length]; el("accept").disabled=true; el("skip").disabled=true;
  el("prompt").textContent="Preparing surfaceвЂ¦"; el("status").textContent="";
  data=await (await fetch(item.url)).json(); vertices=data.vertices; faces=data.faces;
  screen=new Float64Array(3*vertices.length); order=faces.map((_,i)=>i);
  yaw=-.4; pitch=-.40; zoom=1; mode("inspect");
  el("counter").textContent=`Surface ${decisions.length+1} of ${cases.length}`;
  el("prompt").textContent=item.action==="smooth"?"Click the small bump you would smooth.":"Trace the long ridge you would keep.";
  ready=true; draw(); clock(); el("skip").disabled=false;
}

function decide(skip) {
  if (!ready || (!skip && el("accept").disabled)) return;
  ready=false; clock();
  decisions.push({name:item.name,action:skip?"skip":item.action,vertices:skip?[]:[...mark],
    source_sha256:item.source_sha256,active_seconds:elapsed/1000});
  next().catch(failure);
}

function finish() {
  canvas.hidden=true; canvas.style.display="none"; document.querySelector("nav").hidden=true;
  document.querySelector("nav").style.display="none";
  el("counter").textContent="Trial complete"; el("prompt").textContent="Your decisions are ready.";
  const blob=new Blob([JSON.stringify({version:1,cases:decisions},null,2)],{type:"application/json"});
  const a=document.createElement("a"); a.href=URL.createObjectURL(blob); a.download="guided-marks.json";
  a.textContent="Download decisions"; el("status").replaceChildren(a);
}

function failure(error) {
  ready=false; clock(); el("status").textContent="Could not load the trial. "+error.message;
}

canvas.onpointerdown=e=>{if(!ready)return; canvas.setPointerCapture(e.pointerId); drag=[e.clientX,e.clientY]; if(action==="mark"){if(item.action==="keep")mark=[];pick(e);}};
canvas.onpointermove=move; canvas.onpointerup=canvas.onpointercancel=()=>{drag=null;};
canvas.onwheel=e=>{if(!ready)return; e.preventDefault(); zoom=Math.max(.5,Math.min(5,zoom*Math.exp(-e.deltaY*.001))); draw();};
el("clear").onclick=()=>{mark=[];if(ready)overlay();};
for(const id of ["mark","inspect"]) el(id).onclick=()=>mode(id);
el("accept").onclick=()=>decide(false); el("skip").onclick=()=>decide(true);
document.addEventListener("visibilitychange",clock); window.addEventListener("resize",fitCanvas);
fitCanvas();
fetch("index.json").then(r=>r.json()).then(items=>{cases=items;return next();}).catch(failure);
