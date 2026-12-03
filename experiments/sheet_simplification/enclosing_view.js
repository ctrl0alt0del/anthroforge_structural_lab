const titles={Collapse:"Bounded 3D collapse",Quadric:"Quadric 3D collapse",Enclosing:"Single enclosing sheet",SourceCover:"Original-face cover",Combined:"Earlier strict result"};
const axisNames=["Broad","Edge-on A","Edge-on B"];
const originalAxes=new Map(Object.entries(data.bones).map(([name,b])=>[name,b.axes]));
const percentage=x=>x<1e-8?"<0.001%":percent(x);
const worst=r=>Math.max(r.source_distance,r.extra_distance);
function status(r,bone){
 if(r.views[0].missing>1e-8)return "Broad footprint lost";
 if(Math.max(worst(r),r.radius)>r.level+1e-10)return "Exceeds 3D tolerance";
 if(r.crossings||r.isolated||r.free_edges||r.abstract_betti.join()!==bone.betti.join())return "Topology changed";
 return "Within measured limits";
}
function pose(){
 const name=$("bone").value,i=+$("pose").value;
 data.bones[name].axes=originalAxes.get(name).map(row=>[row[i],row[(i+1)%3],row[(i+2)%3]]);
 yaw=pitch=0;
}
function results(rows,bone,i){
 const body=$("results");body.replaceChildren();
 for(const r of rows){
  const line=body.insertRow(),v=r.views[i];line.setAttribute("aria-current",String(r===entry));
  for(const field of [titles[r.kind],pretty(r.triangles),percent(1-r.triangles/bone.original_faces),percentage(v.missing),percentage(v.added),percent(worst(r)),percent(r.radius),r.crossings,status(r,bone)]){
   line.insertCell().textContent=field;
  }
 }
}
function describe(bone,r,i){
 const v=r.views[i],lost=100*r.views[0].largest_filled;
 const topology="Betti numbers "+r.abstract_betti.join(", ")+" (original "+bone.betti.join(", ")+").";
 const arcs=r.matched_arcs==null?" The original rim and junction arcs no longer match one to one.":" Matched rim and junction arc error "+percent(r.matched_arcs)+".";
 $("quality").textContent=titles[r.kind]+" · "+percent(1-r.triangles/bone.original_faces)+" fewer faces. "+status(r,bone)+". "+axisNames[i]+" footprint missing "+percentage(v.missing)+", added "+percentage(v.added)+".";
 $("detail").textContent="Original to candidate in 3D "+percent(r.source_distance)+". Candidate to original "+percent(r.extra_distance)+". "+topology+arcs+" Junction edges "+pretty(r.junction_edges)+" (original "+pretty(bone.original_junctions)+"). The candidate covers "+lost.toFixed(2)+"% of the largest original opening in the broad view.";
 $("floor").textContent="The original junction graph has "+pretty(bone.junction_arcs)+" arcs. Keeping all their incident sheets requires at least "+pretty(bone.face_floor)+" triangles, even with a freely enclosing outer rim.";
}
function legend(){
 const entries=$("view").value==="overlay"?[["Original only",colors.old],["Shared",colors.both],["Candidate only",colors.added]]:
  $("view").value==="rims"?[["Open rim",colors.rim],["Junction",colors.junction]]:[["Medial triangles","#679f91"]];
 $("key").replaceChildren();
 for(const [name,color] of entries){const sw=document.createElement("i");sw.style.background=color;$("key").append(sw,name+" ");}
}
function refresh(){
 const name=$("bone").value,bone=data.bones[name],i=+$("pose").value;
 const rows=bone.rows.filter(r=>r.level===+$("level").value);
 entry=rows.find(r=>r.kind===$("method").value);
 base=shape(name,"Original.ma");current=shape(name,entry.file);
 $("left-label").textContent="Original MATTopo · "+pretty(bone.original_faces)+" faces";
 $("right-label").textContent=titles[entry.kind]+" · "+pretty(entry.triangles)+" faces";
 results(rows,bone,i);describe(bone,entry,i);legend();schedule();
}
function initialize(){
 const q=new URLSearchParams(location.search);
 for(const [id,parameter] of [["bone","specimen"],["view","view"],["method","candidate"],["level","level"],["pose","pose"]]){
  if([...$(id).options].some(o=>o.value===q.get(parameter)))$(id).value=q.get(parameter);
  $(id).onchange=()=>{if(id==="pose"||id==="bone")pose();refresh();};
 }
 for(const id of ["original","candidate"]){orbit($(id));new ResizeObserver(schedule).observe($(id));}
 $("reset").onclick=()=>{pose();schedule();};
 pose();refresh();
}
initialize();
