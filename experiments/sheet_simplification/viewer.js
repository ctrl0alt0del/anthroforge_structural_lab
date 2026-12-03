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
