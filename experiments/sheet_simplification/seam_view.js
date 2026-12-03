const hip = data.bones.pelvis;
const rows = Object.fromEntries(hip.rows.map(r=>[r.stage,r]));
const names = {previous:"Previous bump result",pinned:"Pinned · full · 1.5%",half:"Shared · half · 1.5%",strong:"Shared · full · 1.5%",flap:"Flap removal only","strong-flap":"Shared · full · 1.5% + remove flap","wide-keep":"Shared · full · 3%",wide:"Shared · full · 3% + remove flap"};
const locations = {right:"Right step",bottom:"Bottom notch",left:"Left spike",top:"Top flap"};
const site = () => hip.sites[$("site").value];
const pairs = p => p.slice(1).flatMap((b,i)=>[p[i],b]);

function panelMesh(key) {
 const geom = shape("pelvis",key), s = site();
 if (!s || !$("mark").checked) return geom;
 const xyz = new Float32Array(geom.v.length+s.guide.length*3);
 xyz.set(geom.v); xyz.set(s.guide.flat(),geom.v.length);
 return {...geom,v:xyz,highlight:pairs(s.path),guide:pairs(s.guide.map((_,i)=>geom.v.length/3+i))};
}
function focus() {
 const original = shape("pelvis","previous"), s = site();
 if (!s) return Array.from(original.v);
 const coords = s.path.map(i=>Array.from(original.v.slice(i*3,i*3+3))).concat(s.guide);
 return coords.flatMap(p=>[-1,1].flatMap(x=>[-1,1].flatMap(y=>[-1,1].flatMap(z=>
  [p[0]+x*.015*hip.diagonal,p[1]+y*.015*hip.diagonal,p[2]+z*.015*hip.diagonal]))));
}
function comparisonText(left,right) {
 const k = $("site").value, s = site();
 if (!s) return "Select one of the four marked areas to compare its outline.";
 const note = $("view").value==="rims" && $("mark").checked ? " Purple follows the sheet. The dashed line shows the fitted guide." : "";
 const count=right.solver[k]?.proposed_crossings || 0;
 const rejected=count ? " The full proposed move produced "+count+" triangle crossings, so the solver shortened the move." : "";
 return locations[k]+". Bump height changes from "+percent(left.sites[k].height)+" to "+percent(right.sites[k].height)+" of the bone diagonal."+rejected+note;
}
function measureTable() {
 const body = $("scores"); body.replaceChildren();
 for (const r of hip.rows) {
  const tr=body.insertRow();tr.setAttribute("aria-current",String(r.stage===$("stage").value));
  tr.insertCell().textContent=names[r.stage];
  for(const k of Object.keys(locations)) tr.insertCell().textContent=percent(r.sites[k].height);
  for(const v of [r.triangles,r.crossings]) tr.insertCell().textContent=v;
 }
}
function refresh() {
 const left=rows[$("ref").value],right=rows[$("stage").value];
 base=panelMesh(left.stage);current=panelMesh(right.stage);focusPoints=focus();
 $("left-label").textContent=names[left.stage]+" · "+left.triangles+" faces";
 $("right-label").textContent=names[right.stage]+" · "+right.triangles+" faces";
 $("mark").disabled=!site() || $("view").value!=="rims";
 $("quality").textContent=comparisonText(left,right);
 const clear=1-right.baseline.views[0].largest_filled;
 $("outcome").textContent="Maximum cumulative displacement "+percent(right.travel)+". Prior projected opening still clear "+percent(clear)+". Triangle crossings "+right.crossings+".";
 measureTable();schedule();
}
function initialize() {
 const query=new URLSearchParams(location.search);
 for(const id of ["ref","stage"]) for(const r of hip.rows) $(id).add(new Option(names[r.stage],r.stage));
 $("ref").value="previous";$("stage").value="strong-flap";
 for(const id of ["site","ref","stage","view"]){
  if([...$(id).options].some(o=>o.value===query.get(id))) $(id).value=query.get(id);
  $(id).onchange=refresh;
 }
 $("mark").onchange=refresh;$("reset").onclick=()=>{yaw=pitch=0;schedule();};
 for(const id of ["original","candidate"]){orbit($(id));new ResizeObserver(schedule).observe($(id));}
 refresh();
}
initialize();
