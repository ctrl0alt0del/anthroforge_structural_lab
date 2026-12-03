const $ = id => document.getElementById(id);
const nameOf = s => ({Gueziec:"Guéziec",Combined:"Combined",E11:"E11 · 25%"}[s] || s);
const percent = x => (100*x).toFixed(2)+"%";
const pretty = x => x.toLocaleString("en-US");
const typed = (s,T) => new T(Uint8Array.from(atob(s),c=>c.charCodeAt(0)).buffer);
const colors = {old:"#bb572b",added:"#247cac",both:"#afc5b8",rim:"#cb6b33",junction:"#176b74"};
const saved = new Map();
let yaw=0,pitch=0,drag=null,frame=0,base=null,current=null,entry=null;
function shape(name,file){
 const key=name+"/"+file;
 if(!saved.has(key)){
  const p=data.bones[name].meshes[file];
  saved.set(key,{v:typed(p.v,Float32Array),f:typed(p.f,Uint16Array),rim:typed(p.rim,Uint16Array),j:typed(p.j,Uint16Array)});
 }
 return saved.get(key);
}
function viewCoordinates(v){
 const {axes,center}=data.bones[$("bone").value], out=new Float64Array(v.length);
 const cy=Math.cos(yaw),sy=Math.sin(yaw),cx=Math.cos(pitch),sx=Math.sin(pitch);
 for(let i=0;i<v.length;i+=3){
  const a=v[i]-center[0],b=v[i+1]-center[1],c=v[i+2]-center[2];
  const x=a*axes[0][0]+b*axes[1][0]+c*axes[2][0],y=a*axes[0][1]+b*axes[1][1]+c*axes[2][1];
  const z=a*axes[0][2]+b*axes[1][2]+c*axes[2][2],depth=sy*x+cy*z;
  out[i]=cy*x-sy*z;out[i+1]=cx*y-sx*depth;out[i+2]=sx*y+cx*depth;
 }
 return out;
}
function fit(p,w,h){
 let x=Infinity,y=Infinity,r=-Infinity,t=-Infinity;
 for(let i=0;i<p.length;i+=3){x=Math.min(x,p[i]);r=Math.max(r,p[i]);y=Math.min(y,p[i+1]);t=Math.max(t,p[i+1]);}
 return {x:(x+r)/2,y:(y+t)/2,k:.89*Math.min(w/(r-x||1),h/(t-y||1))};
}
function screen(p,pose,w,h){
 const out=p.slice();
 for(let i=0;i<out.length;i+=3){out[i]=w/2+(p[i]-pose.x)*pose.k;out[i+1]=h/2-(p[i+1]-pose.y)*pose.k;}
 return out;
}
function triangle(ctx,p,a,b,c){
 ctx.moveTo(p[a],p[a+1]);ctx.lineTo(p[b],p[b+1]);ctx.lineTo(p[c],p[c+1]);ctx.closePath();
}
function shading(p,a,b,c,k){
 const u=[(p[b]-p[a])/k,(p[a+1]-p[b+1])/k,p[b+2]-p[a+2]];
 const v=[(p[c]-p[a])/k,(p[a+1]-p[c+1])/k,p[c+2]-p[a+2]];
 const x=u[1]*v[2]-u[2]*v[1],y=u[2]*v[0]-u[0]*v[2],z=u[0]*v[1]-u[1]*v[0];
 const light=Math.max(0,Math.sign(z)*(-.32*x+.45*y+.82*z)/(Math.hypot(x,y,z)||1));
 return "rgb("+[103,161,145].map(c=>Math.round(c*(.65+.36*light))).join(",")+")";
}
function triangles(ctx,model,p,k){
 const f=model.f,ids=Array.from({length:f.length/3},(_,i)=>i*3);
 const depth=i=>p[3*f[i]+2]+p[3*f[i+1]+2]+p[3*f[i+2]+2];
 ids.sort((a,b)=>depth(a)-depth(b));
 ctx.lineWidth=.45;ctx.strokeStyle="rgba(36,67,56,.4)";
 for(const i of ids){
  const a=3*f[i],b=3*f[i+1],c=3*f[i+2];
  ctx.beginPath();triangle(ctx,p,a,b,c);ctx.fillStyle=shading(p,a,b,c,k);ctx.fill();ctx.stroke();
 }
}
function region(ctx,p,f,color){
 ctx.fillStyle=color;ctx.beginPath();
 for(let i=0;i<f.length;i+=3){
  const a=3*f[i],b=3*f[i+1],c=3*f[i+2];
  const ccw=(p[b]-p[a])*(p[c+1]-p[a+1])>(p[b+1]-p[a+1])*(p[c]-p[a]);
  triangle(ctx,p,a,ccw?b:c,ccw?c:b);
 }
 ctx.fill();
}
function lines(ctx,p,edges,color){
 ctx.beginPath();ctx.strokeStyle=color;ctx.lineWidth=1.15;
 for(let i=0;i<edges.length;i+=2){
  const a=3*edges[i],b=3*edges[i+1];ctx.moveTo(p[a],p[a+1]);ctx.lineTo(p[b],p[b+1]);
 }
 ctx.stroke();
}
function compare(ctx,a,b){
 const ca=document.createElement("canvas");ca.width=ctx.canvas.width;ca.height=ctx.canvas.height;
 const tmp=ca.getContext("2d");
 region(ctx,a,base.f,colors.old);region(tmp,b,current.f,colors.added);
 tmp.globalCompositeOperation="source-atop";region(tmp,a,base.f,colors.both);
 ctx.drawImage(ca,0,0);
}
function panel(canvas,model,orig,other,right){
 const w=canvas.width,h=canvas.height,ctx=canvas.getContext("2d"),pose=fit(orig,w,h);
 const a=screen(orig,pose,w,h),b=right?screen(other,pose,w,h):a,mode=$("view").value;
 ctx.clearRect(0,0,w,h);
 if(mode==="rims"){lines(ctx,b,model.rim,colors.rim);lines(ctx,b,model.j,colors.junction);}
 else if(right&&mode==="overlay")compare(ctx,a,b);
 else triangles(ctx,model,b,pose.k);
}
function draw(){
 frame=0;if(!base)return;
 const a=viewCoordinates(base.v),b=viewCoordinates(current.v);
 for(const [id,model,right] of [["original",base,false],["candidate",current,true]]){
  const c=$(id),scale=Math.min(window.devicePixelRatio||1,1.6);
  c.width=Math.round(c.clientWidth*scale);c.height=Math.round(c.clientHeight*scale);
  if(c.width&&c.height)panel(c,model,a,b,right);
 }
}
function schedule(){if(!frame)frame=requestAnimationFrame(draw);}
function orbit(canvas){
 canvas.onpointerdown=e=>{drag=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId);};
 canvas.onpointermove=e=>{if(!drag)return;yaw+=(e.clientX-drag[0])*.009;pitch+=(e.clientY-drag[1])*.009;
  drag=[e.clientX,e.clientY];schedule();};
 canvas.onpointerup=canvas.onpointercancel=()=>{drag=null;};
}
function resultText(r){
 if(!r.level)return "Control";
 return r.failures.length?"Failed":"Passed";
}
function table(rows){
 $("results").replaceChildren();
 for(const r of rows){
  const tr=$("results").insertRow();tr.setAttribute("aria-current",String(r===entry));
  const label=resultText(r);
  for(const val of [nameOf(r.method),pretty(r.triangles),percent(r.sheet),percent(r.rim),percent(r.junction),percent(r.radius),r.crossings,label])
   tr.insertCell().textContent=val;
  tr.lastChild.className=r.level?(r.failures.length?"fail":"pass"):"";
 }
}
function details(r){
 const names={"curve correspondence":"matched rim or junction arcs","complex topology":"connectivity or element dimension"};
 const faults=r.failures.map(s=>names[s]||s).join(", ");
 const reason=r.level?(faults?"Outside the screen for "+faults+".":"Passed all measured checks."):"Archived 25%-centre baseline.";
 const patches=r.method==="Hu"?" "+r.details.failed+" failed patch calls kept their original faces.":"";
 $("quality").textContent=nameOf(r.method)+" · "+pretty(r.triangles)+" triangles. "+reason+patches;
 const matched=r.matched==null?"unverified":percent(r.matched);
 $("checks").textContent="Matched arc error "+matched+". Original footprint missing in the reset camera "+percent(r.view_lost)+". Betti numbers "+r.abstract_betti.join(", ")+". Represented-solid overlap with the original "+percent(r.solid_iou)+".";
}
function legend(){
 const mode=$("view").value;
 const entries=mode==="overlay"?[["Original only",colors.old],["Shared",colors.both],["Candidate only",colors.added]]:
  mode==="rims"?[["Open rim",colors.rim],["Junction",colors.junction]]:[["Medial sheet","#679f91"]];
 $("legend").innerHTML=entries.map(([label,color])=>'<i style="background:'+color+'"></i>'+label).join(" ");
}
function controlText(n){
 const c=data.controls[n].envelope_patch,d=data.controls.disk,h=data.controls.hu_author_control;
 return "At 1%, the envelope method reduced the disk from "+d.input_triangles+" to "+d.triangles+" faces with "+percent(d.rim)+" rim error. On this specimen’s largest cut patch it reduced "+c.input_triangles+" to "+c.triangles+" faces with "+percent(c.rim)+" rim error. Hu’s full pipeline rejected both complete complexes. It reduced its bundled example from "+h.original+" to "+h.simplified+" faces.";
}
function refresh(){
 const n=$("bone").value,t=+$("level").value,all=data.rows.filter(r=>r.specimen===n),m=$("method").value;
 const rows=all.filter(r=>r.level===t||r.method==="E11");
 entry=rows.find(r=>r.method===m);const raw=all.find(r=>r.method==="Original");
 base=shape(n,raw.file);current=shape(n,entry.file);
 $("left-label").textContent="Original MATTopo · "+pretty(raw.triangles)+" faces";
 $("right-label").textContent=nameOf(m)+" · "+pretty(entry.triangles)+" faces";
 $("controls-note").textContent=controlText(n);
 table(rows);details(entry);legend();schedule();
}
function init(){
 const q=new URLSearchParams(location.search);if(Object.hasOwn(data.bones,q.get("specimen")))$("bone").value=q.get("specimen");
 for(const [id,param] of [["method","candidate"],["view","view"],["level","level"]]){
  const requested=q.get(param);if([...$(id).options].some(o=>o.value===requested))$(id).value=requested;
 }
 for(const id of ["level","method","view"])$(id).onchange=refresh;
 $("bone").onchange=()=>{yaw=pitch=0;refresh();};$("reset").onclick=()=>{yaw=pitch=0;schedule();};
 for(const id of ["original","candidate"]){orbit($(id));new ResizeObserver(schedule).observe($(id));}
 refresh();
}
init();
