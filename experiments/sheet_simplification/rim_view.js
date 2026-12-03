const names={original:"Original MATTopo","trim.ma":"After side-sheet cleanup","angular.ma":"Before curve fairing","net.ma":"Faired curve network","fit.ma":"Fitted patches","sheet.ma":"Rebuilt sheet",previous:"Previous enclosing collapse"};
const initialAxes=new Map(Object.entries(data.bones).map(([n,b])=>[n,b.axes]));
function specimen(){return data.bones[$("bone").value];}
function row(){return specimen().rows.find(r=>r.setting===+$("level").value);}
function keyFor(stage){return stage==="original"||stage==="previous"?stage:$("level").value+"/"+stage;}
function geometry(stage){
 const n=$("bone").value,k=keyFor(stage),m=shape(n,k),p=specimen().meshes[k];
 if(!$("tiny").checked||$("view").value!=="rims")return m;
 return {...m,rim:typed(p.smallrim,Uint16Array),j:typed(p.smallj,Uint16Array)};
}
function refreshGroups(){
 const last=$("group").value,groups=row().stage.original_islands;
 $("group").replaceChildren(new Option("Whole sheet",""),...groups.map((g,i)=>new Option((i+1)+" · "+g.status,i)));
 if(last!==""&&+last<groups.length)$("group").value=last;
}
function focus(){
 const choice=$("group").value;
 focusPoints=null;
 if(choice==="")return;
 const raw=shape($("bone").value,"original").v;
 const ids=row().stage.original_islands[+choice].vertices;
 const xyz=ids.map(i=>Array.from(raw.slice(i*3,i*3+3)));
 const axes=[0,1,2].map(k=>xyz.map(p=>p[k]));
 const mid=axes.map(a=>(Math.min(...a)+Math.max(...a))/2);
 const radius=Math.max(.014*specimen().diagonal,1.25*Math.max(...axes.map(a=>Math.max(...a)-Math.min(...a))));
 focusPoints=Float64Array.from([-1,1].flatMap(x=>[-1,1].flatMap(y=>[-1,1].flatMap(z=>[x,y,z].map((s,i)=>mid[i]+s*radius)))));
}
function setPose(){
 const i=+$("pose").value;
 specimen().axes=initialAxes.get($("bone").value).map(r=>[r[i],r[(i+1)%3],r[(i+2)%3]]);
 yaw=pitch=0;
}
function metrics(){
 $("rows").replaceChildren();
 for(const r of specimen().rows){
  const tr=$("rows").insertRow();tr.setAttribute("aria-current",String(r===row()));
  for(const x of [percent(r.setting),pretty(r.triangles),percent(Math.max(r.source_distance,r.extra_distance)),percent(r.radius),percent(r.views[0].missing),percent(r.views[1].missing),pretty(r.final.junctions),r.crossings])tr.insertCell().textContent=x;
 }
}
function readout(){
 const r=row(),b=specimen(),fair=r.stage.fair;
 const fixed=r.stage.original_islands.filter(g=>["replaced","removed attached page"].includes(g.status)).length;
 const g=$("group").value===""?null:r.stage.original_islands[+$("group").value];
 $("quality").textContent="Original small curve groups "+b.source.small_components+". Direct local repairs "+fixed+". Small groups on the rebuilt sheet "+r.final.small_components+". Across the same "+fair.paths+" long paths, fairing changed the count of turns over 45° from "+fair.before_turns+" to "+fair.after_turns+".";
 const local=g?"Selected group spans "+percent(g.span/b.diagonal)+" of the bone diagonal. The initial inspection recorded “"+g.status+"”. ":"";
 $("local").textContent=local+"The rebuilt sheet has "+pretty(r.triangles)+" faces, Betti numbers "+r.abstract_betti.join(", ")+" and "+r.crossings+" detected crossings. "+r.stage.restored_charts+" of "+r.stage.charts+" charts recovered their source triangulation during fitting.";
}
function legend(){
 const mode=$("view").value,labels=mode==="rims"?[["Open rim",colors.rim],["Junction",colors.junction]]:mode==="overlay"?[["Reference only",colors.old],["Shared",colors.both],["Candidate only",colors.added]]:[["Sheet triangles","#679f91"]];
 const key=$("key");key.replaceChildren();
 for(const [label,c] of labels){const i=document.createElement("i");i.style.background=c;key.append(i,label+" ");}
 key.append(" · Drag either view to rotate both.");
}
function refresh(){
 const left=$("ref").value,right=$("method").value;
 base=geometry(left);current=geometry(right);focus();
 $("left-label").textContent=names[left]+" · "+pretty(base.f.length/3)+" faces";
 $("right-label").textContent=names[right]+" · "+pretty(current.f.length/3)+" faces";
 $("tiny").disabled=$("view").value!=="rims";
 readout();legend();metrics();schedule();
}
function initialize(){
 const query=new URLSearchParams(location.search);
 for(const [id,param] of [["bone","specimen"],["level","level"],["ref","ref"],["view","view"],["pose","pose"],["method","stage"]]){
  if([...$(id).options].some(o=>o.value===query.get(param)))$(id).value=query.get(param);
  $(id).onchange=()=>{if(id==="bone"||id==="pose")setPose();if(id==="bone"||id==="level")refreshGroups();refresh();};
 }
 refreshGroups();
 if([...$("group").options].some(o=>o.value===query.get("group")))$("group").value=query.get("group");
 $("group").onchange=$("tiny").onchange=refresh;
 $("reset").onclick=()=>{setPose();schedule();};
 for(const id of ["original","candidate"]){orbit($(id));new ResizeObserver(schedule).observe($(id));}
 setPose();refresh();
}
initialize();
