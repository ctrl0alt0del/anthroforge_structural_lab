const axialFrames = Object.fromEntries(Object.entries(data.bones).map(([name,b]) => [name,b.axes]));
const bone = () => data.bones[$("bone").value];
const key = (size, deviation) => [$("policy").value,size,deviation].join("/");
const sourceKey = () => key("0","0");
const fitKey = () => key($("size").value,$("deviation").value);
const traceMode = () => ["rim","junction"].includes($("detail").value) && $("view").value === "rims";
const previousKey = () => traceMode() || $("ref").value === "islands" ? key($("size").value,"0") : sourceKey();
const record = k => bone().rows.find(r => r.key === k);
const packed = k => bone().meshes[k];
let preferredReference = "input";

function lineMesh(k) {
 const raw = shape($("bone").value,k), source = packed(k);
 if (!traceMode()) return {...raw, controls:$("dots").checked ? source.controls : null};
 const kind = $("detail").value, trace = source.traces[kind], path = trace.path;
 const pairs = path.slice(1).flatMap((v,i) => [path[i],v]);
 return {...raw, rim:kind === "rim" ? pairs : [], j:kind === "junction" ? pairs : [],
         controls:$("dots").checked ? trace.controls : null};
}
function focusBox(coordinates, ids) {
 const pts = ids.map(i => Array.from(coordinates.slice(i*3,i*3+3)));
 const axes = [0,1,2].map(k => pts.map(p => p[k]));
 const span = Math.max(...axes.map(a => Math.max(...a)-Math.min(...a)));
 const pad = Math.max(.009*bone().diagonal,.08*span);
 return pts.flatMap(p => [-1,1].flatMap(x => [-1,1].flatMap(y => [-1,1].flatMap(z => [p[0]+pad*x,p[1]+pad*y,p[2]+pad*z]))));
}
function focusDetail() {
 const detail = $("detail").value;
 if (detail.startsWith("g")) {
  const ids = bone().islands[Number(detail.slice(1))].ids;
  return focusBox(shape($("bone").value,sourceKey()).v,ids);
 }
 if (traceMode()) return focusBox(base.v,packed(previousKey()).traces[detail].path);
 return null;
}
function inspectOptions() {
 const last = $("detail").value, items = [new Option("Whole sheet","")];
 if ($("view").value === "rims") items.push(new Option("Longest rim","rim"),new Option("Longest junction","junction"));
 bone().islands.forEach((g,i) => items.push(new Option("Original island "+(i+1)+" · "+percent(g.span/bone().diagonal),"g"+i)));
 $("detail").replaceChildren(...items);
 if (items.some(o => o.value === last)) $("detail").value = last;
}
function orient() {
 const i = Number($("pose").value);
 bone().axes = axialFrames[$("bone").value].map(r => [r[i],r[(i+1)%3],r[(i+2)%3]]);
 yaw = pitch = 0;
}
function counts(k) {
 if (traceMode()) return packed(k).traces[$("detail").value].controls.length+" controls on this path";
 const r = record(k);
 return pretty(r.triangles)+" faces · "+r.controls+" curve controls";
}
function readout(r) {
 const detail = $("detail").value, a = r.baseline, b = r.original;
 let note = "";
 if (traceMode()) {
  const t = packed(fitKey()).traces[detail];
  note = "On this same path, "+new Set(t.path).size+" original points are represented by "+t.controls.length+" controls. ";
 } else if (detail.startsWith("g")) {
  const i = Number(detail.slice(1));
  note = r.group_edges_left[i]+" of "+bone().islands[i].edges+" original edges of this island still mark a rim or junction. ";
 }
 const groups = r.groups === 1 ? "one connected group" : r.groups+" connected groups";
 $("quality").textContent = note+"The edit removed "+r.removed_pages+" attached patches. The curves form "+groups+", with "+r.islands+" small islands up to 8%. On the same long paths, sharp turns before and after fitting are "+r.before_turns+" and "+r.turns+".";
 $("outcome").textContent = "Maximum sampled 3D error is "+percent(a.position)+" against the 5% input and "+percent(b.position)+" against the original MATTopo sheet. The respective radius errors are "+percent(a.radius)+" and "+percent(b.radius)+". The original edge-on A footprint is missing "+percent(b.views[1].missing)+".";
}
function tableRows() {
 const rows = $("rows"); rows.replaceChildren();
 for (const r of bone().rows.filter(v => v.policy === $("policy").value)) {
  const tr = rows.insertRow(); tr.setAttribute("aria-current",String(r.key === fitKey()));
  const cells = [percent(r.size),percent(r.deviation),r.triangles,r.islands,r.controls,r.turns,percent(r.baseline.position),percent(r.baseline.views[1].missing)];
  for (const v of cells) tr.insertCell().textContent = v;
 }
}
function labels() {
 const paired = traceMode() || $("ref").value === "islands";
 $("left-label").textContent = (paired ? "After island removal" : "5% starting sheet")+" · "+counts(previousKey());
 $("right-label").textContent = "Selected sheet · "+counts(fitKey());
 $("ref").disabled = traceMode();
 $("dots").disabled = $("view").value !== "rims";
 const legends = {overlay:"Orange · reference only. Green · shared. Blue · selected only.",solid:"Triangulated medial sheets.",rims:"Orange · open rim. Teal · junction. Dark dots · editable controls when enabled."};
 $("key").textContent = legends[$("view").value]+" Drag either view to rotate both.";
}
function refreshDetail() {
 $("ref").value = traceMode() ? "islands" : preferredReference;
 base = lineMesh(previousKey()); current = lineMesh(fitKey()); focusPoints = focusDetail();
 labels(); readout(record(fitKey())); tableRows(); schedule();
}
function fromQuery(id, query) {
 const select = $(id), value = query.get(id === "bone" ? "specimen" : id);
 if ([...select.options].some(o => o.value === value)) select.value = value;
}
function handleChange(id) {
 if (id === "ref") preferredReference = $("ref").value;
 if (id === "view" || id === "bone") inspectOptions();
 if (id === "pose" || id === "bone") orient();
 refreshDetail();
}
function startDetail() {
 const query = new URLSearchParams(location.search);
 const ids = ["bone","policy","size","deviation","ref","view","pose"];
 for (const id of ids) fromQuery(id,query);
 preferredReference = $("ref").value;
 inspectOptions(); fromQuery("detail",query);
 $("dots").checked = query.get("dots") === "1";
 for (const id of [...ids,"detail","dots"]) $(id).onchange = () => handleChange(id);
 $("reset").onclick = () => {orient(); schedule();};
 for (const id of ["original","candidate"]) {orbit($(id));new ResizeObserver(schedule).observe($(id));}
 orient(); refreshDetail();
}
startDetail();
