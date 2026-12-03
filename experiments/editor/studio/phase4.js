import {$,S,api,kinds,note,num,packed,pct,saveBlob,stats,sweep} from "./state.js";
import * as v from "./scene.js";
import {edits,resetStations,bindStations,stationControls,ringsAt} from "./stations.js";
let chart=0,vertex=0,displayed=[];
const region=()=>S.data.regions.find(r=>r.id===+$("coord-region").value);
const input=()=>({input:$("coord-input").value,region:region().id,policy:$("policy").value,chart,solver:$("solver").value,feature:S.applied,tool:S.toolEdit,tolerance:Number($("sheet-tolerance").value)/100,...sweep()});
export function setupRegions(){
 $("coord-region").replaceChildren(...S.data.regions.map(r=>new Option(`${r.dim}D ${kinds[r.dim]} · region ${r.id} · ${pct(r.area)}`,r.id)));
 $("coord-input").querySelector('[value="sheet"]').disabled=S.data.info.extractor!=="mattopo";
 $("coord-input").value=S.applied?"edit":S.toolEdit?"tool":S.data.info.extractor==="mattopo"?"sheet":"reduced";
}
export function resetCoords(){
 chart=0;vertex=0;S.coord=null;displayed=[];resetStations();$("coord-edit").hidden=true;
 $("bend").value=0;$("size").value=100;$("station").value=0;
}
function sync(){
 const dim=region().dim,src=$("coord-input").value;
 $("coord-input").querySelector('[value="edit"]').disabled=!S.applied;
 $("coord-input").querySelector('[value="tool"]').disabled=!S.toolEdit;
 $("policy-row").hidden=dim!==1;$("solver-row").hidden=dim!==2;
 $("sweep-fields").hidden=["original","sheet"].includes(src)||(["edit","tool"].includes(src)&&dim!==1);
 $("benchmark").textContent=["edit","tool"].includes(src)?"Calculated on the applied surface. Curve sections use the selected guide and transferred source ownership.":dim===2&&src==="reduced"?"Opposing-wall charts are built on the selected model’s reconstructed solid.":"Coordinates and test edits use the selected structural input.";
 if(src==="reduced")benchmark(dim);
 if(src==="sheet")$("benchmark").textContent="Using the restored Phase 3 sheet at "+$("sheet-tolerance").value+"% tolerance.";
}
function benchmark(dim){
 const s=sweep(),r=S.data.checks.find(r=>r.arm===s.arm&&r.method===s.method&&r.setting===s.setting&&
  (dim===1?r.policy===$("policy").value:dim===2?r.input==="represented":false));
 if(!r)return;
 $("benchmark").textContent=dim===2?`Published check · ${pct(r.facing_coverage)} facing coverage · ${num(r.middle_crossings)} middle crossings.`:
  `Published check · ${r.passed==="True"?"passed":"failed"} · ${r.stations||0} stations · ${r.baseline_crossings||"unavailable"} baseline / ${r.edited_crossings||"unavailable"} edited crossings.`;
}
export function showCoords(){
 sync();if(S.coord)return drawCoords();
 v.source("dimension",null,.85);v.borders();v.legend([["Source dimensions","#51a89b"]]);v.draw();
 stats({"Selected region":region().id,"Guide":region().dim+"D "+kinds[region().dim],"Source area":pct(region().area)});
 $("view-state").textContent="Phase 4 · "+region().dim+"D "+kinds[region().dim];note("Calculate coordinates to inspect and edit this region.");
}
export async function calculate(){
 const ticket=++S.revision,params=input();S.coord=null;displayed=[];$("coord-edit").hidden=true;
 $("build").disabled=true;v.clear();showCoords();note("Computing "+kinds[region().dim].toLowerCase()+" coordinates on the selected input…");
 try{const r=await api("coordinates",params);if(ticket!==S.revision)return;S.coord=r;vertex=0;configure(r);drawCoords();
  note("Coordinate checks refer to the nominal geometry and the protocol’s full test edit.");
 }catch(e){if(ticket===S.revision)note(e.message,true);}
 finally{if(ticket===S.revision)$("build").disabled=false;}
}
function configure(r){
 const n=r.kind==="curve"?r.paths.length:r.kind==="sheet"?r.charts:0;
 $("piece").replaceChildren(...Array.from({length:n},(_,i)=>new Option((r.kind==="curve"?"Path ":"Chart ")+(i+1),i)));
 $("piece").value=String(r.kind==="sheet"?chart:0);$("piece-label").textContent=r.kind==="sheet"?"Sheet chart":"Guide path";
 $("piece-row").hidden=n<=1;$("station-row").hidden=r.kind!=="curve";$("bend-row").hidden=r.kind!=="sheet";
 $("size-label").textContent={curve:"Local width",compact:"Regional size",sheet:"Local thickness"}[r.kind];
 $("coord-edit").hidden=false;$("export-coord").disabled=r.kind==="curve"&&!r.paths.some(p=>p.loft);
 $("profile").hidden=r.kind==="compact";$("station-tools").hidden=r.kind!=="curve"||!r.paths.length;
 if(r.kind==="curve")stationRange();
}
function stationRange(){
 const p=S.coord.paths[+$("piece").value||0];$("station").max=Math.max(0,(p?.rings.length??1)-1);
 $("station").value=Math.floor($("station").max/2);
}
function interpolated(model,target,amount,extra=null){
 const base=packed(model.points,Float32Array),to=packed(target,Float32Array),more=extra?packed(extra[0],Float32Array):null;
 const out=Float32Array.from(base,(x,i)=>x+(to[i]-x)*amount+(more?(more[i]-x)*extra[1]:0));
 displayed.push([out,packed(model.faces,Uint32Array)]);return out;
}
function curve(r,gain){
 let ring=null;const pathId=+$("piece").value,i=+$("station").value,piece=r.paths[pathId];
 r.paths.forEach((p,k)=>{if(p.loft){const xyz=interpolated(p.loft,p.loft.edited,gain);
   const rings=ringsAt(p,k,xyz,k===pathId?(line,j)=>v.polyline(line,j===i?"#ffd577":"#729f92"):null);
   if(k===pathId)ring=rings[i];v.body(p.loft,k===pathId?"#91c3b5":"#acaca1",.66,xyz);}v.polyline(p.centres,"#bd923e");});
 stationControls();
 if(ring)v.polyline([...ring,ring[0]],"#ffd577");
 $("station-out").textContent=piece?`${i+1} / ${piece.rings.length}`:"—";plot(ring?projectRing(ring,piece.centres[i]):[],[],null);
 stats({"Stations":r.stations,"Station faults":r.faults,"Guide coverage":pct(r.coverage),"Baseline crossings":num(r.crossings),"Test edit crossings":num(r.editedCrossings)});
 $("coord-result").textContent=r.passed?"Passed the baseline curve and protocol width-edit checks.":"Failed the baseline curve screen. Inspect the coverage, station faults and crossings.";
}
function projectRing(points,centre){
 const offsets=points.map(p=>p.map((x,i)=>x-centre[i])),norm=v=>Math.hypot(...v),unit=v=>v.map(x=>x/(norm(v)||1)),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
 const x=unit(offsets[0]),perps=offsets.map(v=>v.map((n,i)=>n-dot(v,x)*x[i]));
 const y=unit(perps.reduce((a,b)=>norm(a)>norm(b)?a:b));return offsets.map(p=>[dot(p,x),dot(p,y)]);
}
function sheet(r,gain){
 const xyz=interpolated(r.geometry,r.bend,+$("bend").value/100,[r.thick,gain]);v.body(r.geometry,"#80bfb1",1,xyz);
 plot(r.uv,r.triangles,vertex);const a=vertex*3,b=(vertex+r.uv.length)*3;
 v.polyline([Array.from(xyz.slice(a,a+3)),Array.from(xyz.slice(b,b+3))],"#ffb64a");
 stats({"Charts":num(r.charts),"Facing coverage":pct(r.coverage),"Middle crossings":num(r.crossings),"Chart folds":num(r.folds),"UV overlaps":num(r.overlaps)});
 const physical=r.coverage<.8||r.crossings>0?"Whole-region physical screen failed.":"Coverage and middle-crossing checks passed. Full edit qualification is pending.";
 $("coord-result").textContent=physical+" Sample "+(vertex+1)+" · thickness "+r.thickness[vertex].toPrecision(4)+" source units.";
}
function drawCoords(){
 const r=S.coord;if(!r)return;displayed=[];$("edit-check").textContent="";v.clear();v.source(null,null,.12);
 const gain=(+$("size").value-100)/10;$("size-out").textContent=$("size").value+"%";$("bend-out").textContent=$("bend").value+"%";
 if(r.kind==="curve")curve(r,gain);else if(r.kind==="sheet")sheet(r,gain);
 else{v.body(r.geometry,"#b294c9",1,interpolated(r.geometry,r.edited,gain));stats({"Region":region().id,"Edited crossings":num(r.crossings),"Size edit":r.passed?"Passed":"Failed"});$("coord-result").textContent="Compact region · size change about its measured centre.";}
 v.legend([["Original source context","#d8caaa"],["Coordinate geometry","#81b9aa"]]);v.draw();$("view-state").textContent="Phase 4 · "+$("coord-input").selectedOptions[0].textContent;
}
let projected=[];
function plot(points,tris,mark){
 const c=$("profile"),ctx=c.getContext("2d");ctx.clearRect(0,0,c.width,c.height);projected=[];if(!points.length)return;
 let lo=[Infinity,Infinity],hi=[-Infinity,-Infinity];for(const p of points)for(let i=0;i<2;i++){lo[i]=Math.min(lo[i],p[i]);hi[i]=Math.max(hi[i],p[i]);}
 const scale=Math.min((c.width-22)/(hi[0]-lo[0]||1),(c.height-20)/(hi[1]-lo[1]||1));
 projected=points.map(([x,y])=>[(x-(lo[0]+hi[0])/2)*scale+c.width/2,c.height/2-(y-(lo[1]+hi[1])/2)*scale]);
 ctx.strokeStyle="#388171";ctx.lineWidth=tris.length?.65:2;ctx.beginPath();
 for(const t of (tris.length?tris:[points.map((_,i)=>i)])){ctx.moveTo(...projected[t[0]]);for(const i of t.slice(1))ctx.lineTo(...projected[i]);ctx.closePath();}ctx.stroke();
 if(mark!==null){ctx.fillStyle="#bd6826";ctx.beginPath();ctx.arc(...projected[mark],4,0,2*Math.PI);ctx.fill();}
}
function exportMesh(){
 let offset=1;const text=[];for(const [p,f] of displayed){for(let i=0;i<p.length;i+=3)text.push(`v ${p[i]} ${p[i+1]} ${p[i+2]}`);
  for(let j=0;j<f.length;j+=3)text.push(`f ${f[j]+offset} ${f[j+1]+offset} ${f[j+2]+offset}`);offset+=p.length/3;}
 saveBlob(new Blob([text.join("\n")+"\n"],{type:"text/plain"}),S.bone+"-coordinates.obj");
}
export function bindCoords(){
 bindStations(drawCoords);$("check-edit").onclick=checkEdit;
 $("build").onclick=calculate;for(const id of ["coord-input","policy","solver","coord-region"])$(id).onchange=()=>{resetCoords();signalRefresh();};
 $("piece").onchange=()=>{if(S.coord.kind==="sheet"){chart=+$("piece").value;calculate();}else{stationRange();drawCoords();}};
 for(const id of ["bend","size","station"])$(id).oninput=drawCoords;$("export-coord").onclick=exportMesh;
 $("profile").onclick=e=>{if(S.coord?.kind!=="sheet"||!projected.length)return;const b=e.target.getBoundingClientRect();
  const x=(e.clientX-b.left)*e.target.width/b.width,y=(e.clientY-b.top)*e.target.height/b.height;
  vertex=projected.reduce((best,p,i)=>Math.hypot(p[0]-x,p[1]-y)<Math.hypot(projected[best][0]-x,projected[best][1]-y)?i:best,0);drawCoords();};
}
function signalRefresh(){document.dispatchEvent(new Event("lab-render"));}
export function coordinateState(){
 return {built:!!S.coord,chart,piece:$("piece").value,station:$("station").value,bend:$("bend").value,size:$("size").value,edits};
}
export async function restoreCoordinates(saved){
 chart=Number.isInteger(saved.chart)?saved.chart:0;
 await calculate();if(!S.coord)throw Error($("status").textContent);
 if(S.coord.kind==="curve"&&S.coord.paths.length){$("piece").value=saved.piece;stationRange();$("station").value=saved.station;}
 $("bend").value=saved.bend;$("size").value=saved.size;
 for(const [k,v] of Object.entries(saved.edits??{})){
  if(!/^\d+\/\d+$/.test(k)||!v||![v.width,v.height,v.offset].every(Number.isFinite)||v.width<60||v.width>150||v.height<60||v.height>150||Math.abs(v.offset)>50)throw Error("Invalid saved station edit.");
  edits[k]={width:v.width,height:v.height,offset:v.offset};
 }
 drawCoords();
}
async function checkEdit(){
 const geometry=displayed,ticket=S.revision;
 const controls={size:+$("size").value,bend:+$("bend").value,stations:edits};$("edit-check").textContent="Checking…";
 try{const r=await api("check",{...input(),controls});
  if(displayed===geometry&&S.revision===ticket)$("edit-check").textContent=num(r.crossings)+" crossing pairs across "+num(r.triangles)+" displayed triangles.";
 }catch(e){if(displayed===geometry&&S.revision===ticket)$("edit-check").textContent=e.message;}
}
