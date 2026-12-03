import {$,S} from "./state.js";
const defaults={width:100,height:100,offset:0};
export let edits={};
export function resetStations(){edits={};}
const key=()=>$("piece").value+"/"+$("station").value;
export function stationControls(){
 const c=edits[key()]??defaults;
 for(const id of Object.keys(defaults)){$("local-"+id).value=c[id];$("local-"+id+"-out").textContent=c[id]+"%";}
 $("reset-station").disabled=!edits[key()];
}
export function bindStations(render){
 for(const id of Object.keys(defaults))$("local-"+id).oninput=()=>{edits[key()]={...(edits[key()]??defaults),[id]:+$("local-"+id).value};stationControls();render();};
 $("reset-station").onclick=()=>{delete edits[key()];stationControls();render();};
}
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
function reshape(ring,centre,axes,edit){
 const uv=ring.map(p=>{const v=p.map((x,i)=>x-centre[i]);return axes.map(a=>dot(a,v));});
 const widths=uv.map(p=>p[0]),shift=(Math.max(...widths)-Math.min(...widths))*edit.offset/100;
 ring.forEach((p,i)=>p.forEach((x,j)=>{p[j]=x+(shift+uv[i][0]*(edit.width/100-1))*axes[0][j]+uv[i][1]*(edit.height/100-1)*axes[1][j];}));
}
export function ringsAt(path,pathId,xyz,show){
 const outlines=[];
 path.order.forEach((station,ringId)=>{
  const start=ringId*96,ring=Array.from({length:32},(_,k)=>Array.from(xyz.slice(start+3*k,start+3*k+3)));
  const edit=edits[pathId+"/"+station];
  if(edit){reshape(ring,path.centres[station],path.axes[station],edit);ring.forEach((p,k)=>xyz.set(p,start+k*3));}
  outlines[station]=ring;if(show)show([...ring,ring[0]],station);
 });
 return outlines;
}
