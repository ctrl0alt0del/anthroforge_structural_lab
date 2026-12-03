const axialFrames = Object.fromEntries(Object.entries(data.bones).map(([name,b]) => [name,b.axes]));
const bone = () => data.bones[$("bone").value];
const key = (size, deviation) => [$("policy").value,size,deviation].join("/");
const sourceKey = () => key("0","0");
const fitKey = () => key($("size").value,$("deviation").value);
const traceMode = () => ["rim","junction"].includes($("detail").value) && $("view").value === "rims";
const eligible = () => fitKey() === "free/0.08/0.015";
const treatment = () => eligible() && $("corner").value !== "selected";
const viewKey = () => treatment() ? "turn/"+$("corner").value : fitKey();
const bumpMode = () => eligible() && $("corner").value === "bumps";
const bumpSpot = () => bumpMode() && /^b\d+$/.test($("detail").value) && bone().bumps.events[Number($("detail").value.slice(1))];
const previousKey = () => ({fit:fitKey(),round:"turn/rounded",islands:key($("size").value,"0"),input:sourceKey()})[$("ref").value];
const stageRow = stage => stage === "bumps" ? bone().bumps.row : bone().turns.find(r => r.stage === stage);
const turnRow = () => stageRow($("corner").value);
const example = () => treatment() && !bumpMode() && turnRow().examples[$("detail").value];
const stageNames = {selected:"As fitted",localized:"Round tips only",relaxed:"Relax sharp controls",rounded:"Relax and round tips",bumps:"Bump reduction"};
const record = k => bone().rows.find(r => r.key === k);
const packed = k => bone().meshes[k];
let preferredReference = "fit", preferredCorner = "rounded";

function lineMesh(k) {
 const raw = shape($("bone").value,k), source = packed(k);
 if (bumpSpot()) return markedBump(raw,k,bumpSpot());
 if (!traceMode()) return {...raw, controls:example() ? [example().center] : ($("dots").checked ? source.controls : null)};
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
 if (bumpSpot()) return focusBox(shape($("bone").value,fitKey()).v,bumpSpot().path);
 if (example()) return focusBox(shape($("bone").value,fitKey()).v,example().neighborhood);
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
 if (bumpMode()) bone().bumps.events.forEach((e,i) => items.push(new Option(bumpName(e,i),"b"+i)));
 else if (treatment()) items.push(new Option("Reduced sharp bend","improved"),new Option("Remaining sharp bend","remaining"));
 bone().islands.forEach((g,i) => items.push(new Option("Original island "+(i+1)+" · "+percent(g.span/bone().diagonal),"g"+i)));
 $("detail").replaceChildren(...items);
 if (items.some(o => o.value === last)) $("detail").value = last;
}
function orient() {
 const i = Number($("pose").value) || 0;
 bone().axes = $("pose").value === "profile" && bumpSpot() ? profileAxes(bumpSpot()) : axialFrames[$("bone").value].map(r => [r[i],r[(i+1)%3],r[(i+2)%3]]);
 yaw = pitch = 0;
}
function counts(k) {
 if (traceMode()) return packed(k).traces[$("detail").value].controls.length+" controls on this path";
 if (k.startsWith("turn/")) return pretty(stageRow(k.slice(5)).triangles)+" faces · "+packed(k).controls.length+" curve controls";
 const r = record(k);
 return pretty(r.triangles)+" faces · "+r.controls+" curve controls";
}
function cornerReadout() {
 const r = turnRow(), raw = bone().turns.find(x => x.stage === "selected"), spot = example();
 let note = "";
 if (spot) note = "Marked "+spot.kind+" bend, "+spot.before.toFixed(0)+"° before and "+spot.after.toFixed(0)+"° after. ";
 if (spot && spot.reason) note += "Local rounding was limited by "+spot.reason+". ";
 if (traceMode()) note += "Both panels follow the same "+$("detail").value+". ";
 $("quality").textContent = note+"Turns over 45° fell from "+raw.sharp+" to "+r.sharp+" across the same long paths. Sharp length changed from "+percent(raw.sharp_length)+" to "+percent(r.sharp_length)+".";
 $("outcome").textContent = "The largest mapped displacement since island removal is "+percent(r.fit_distance)+" of the bone diagonal. The edge-on A view misses "+percent(r.original.views[1].missing)+" of the original MATTopo area, compared with "+percent(raw.original.views[1].missing)+" before rounding. The intersection check found "+r.crossings+" crossings.";
}
function cornerTable() {
 $("corner-results").hidden = !eligible() || bumpMode();
 if ($("corner-results").hidden) return;
 const body = $("corner-rows"); body.replaceChildren();
 for (const r of bone().turns) {
  const tr = body.insertRow(); tr.setAttribute("aria-current",String(r.stage === $("corner").value));
  for (const v of [stageNames[r.stage],r.triangles,r.sharp,r.acute,percent(r.sharp_length),percent(r.original.views[1].missing)]) tr.insertCell().textContent = v;
 }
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
 $("left-label").textContent = $("ref").selectedOptions[0].text+" · "+counts(previousKey());
 $("right-label").textContent = (treatment() ? stageNames[$("corner").value] : "Selected sheet")+" · "+counts(viewKey());
 $("ref").disabled = traceMode() || Boolean(example());
 $("dots").disabled = $("view").value !== "rims";
 const legends = {overlay:"Orange · reference only. Green · shared. Blue · selected only.",solid:"Triangulated medial sheets.",rims:"Orange · open rim. Teal · junction. Dark dots · editable controls when enabled."};
 $("key").textContent = (bumpSpot() && $("view").value === "rims" ? "Purple · measured stretch. Dashed line · original shoulder to shoulder." : legends[$("view").value])+" Drag either view to rotate both.";
}
function configureCorner() {
 $("corner").disabled = !eligible();
 $("corner-availability").hidden = eligible();
 $("corner").title = eligible() ? "" : "Tested with 8% island diameter, 1.5% deviation and unrestricted footprint.";
 $("corner").value = eligible() ? preferredCorner : "selected";
}
function configureReference() {
 const select = $("ref");
 select.querySelector("option[value=fit]").disabled = !treatment();
 select.querySelector("option[value=round]").disabled = !bumpMode();
 for (const k of ["input","islands"]) select.querySelector("option[value="+k+"]").disabled = Boolean(bumpSpot());
 let ref = preferredReference;
 if (ref === "round" && !bumpMode()) ref = "fit";
 if (ref === "fit" && !treatment()) ref = "input";
 if (bumpSpot() && ref !== "round") ref = "fit";
 select.value = example() || (traceMode() && treatment()) ? "fit" : (traceMode() ? "islands" : ref);
}
function refreshDetail() {
 configureCorner(); inspectOptions(); configureReference();
 $("pose").querySelector("option[value=profile]").disabled = !bumpSpot();
 if (!bumpSpot() && $("pose").value === "profile") { $("pose").value="0"; orient(); }
 base = lineMesh(previousKey()); current = lineMesh(viewKey()); focusPoints = focusDetail();
 labels(); if (bumpMode()) bumpReadout(); else if (treatment()) cornerReadout(); else readout(record(fitKey()));
 bumpTable(); cornerTable(); tableRows(); schedule();
}
function fromQuery(id, query) {
 const select = $(id), value = query.get(id === "bone" ? "specimen" : id);
 if ([...select.options].some(o => o.value === value)) select.value = value;
}
function handleChange(id) {
 if (id === "ref") preferredReference = $("ref").value;
 if (id === "corner") preferredCorner = $("corner").value;
 if (id === "detail" && bumpSpot()) $("pose").value = "profile";
 if (["pose","bone","detail"].includes(id)) orient();
 refreshDetail();
}
function startDetail() {
 const query = new URLSearchParams(location.search);
 const ids = ["bone","policy","size","deviation","ref","view","pose","corner"];
 for (const id of ids) fromQuery(id,query);
 preferredReference = $("ref").value;
 preferredCorner = $("corner").value; configureCorner();
 inspectOptions(); fromQuery("detail",query);
 $("dots").checked = query.get("dots") === "1";
 for (const id of [...ids,"detail","dots"]) $(id).onchange = () => handleChange(id);
 $("reset").onclick = () => {orient(); schedule();};
 for (const id of ["original","candidate"]) {orbit($(id));new ResizeObserver(schedule).observe($(id));}
 orient(); refreshDetail();
}
const bumpWords = {inward:"Inward notch",outward:"Outward bulge",uncertain:"Uncertain side",junction:"Junction excursion"};
const bumpName = (e,i) => bumpWords[e.side]+" · "+(i+1);
const atPoint = (v,i) => Array.from(v.slice(3*i,3*i+3));
const minus = (a,b) => a.map((x,i)=>x-b[i]);
const normalise = v => v.map(x=>x/(Math.hypot(...v)||1));
const cross3 = (a,b) => a.map((_,i)=>a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3]);

function profileAxes(e) {
 const v = shape($("bone").value,fitKey()).v, a = atPoint(v,e.path[0]);
 const x = normalise(minus(atPoint(v,e.path.at(-1)),a));
 const side = minus(atPoint(v,e.center),a).map(n=>e.side === "inward" ? -n : n);
 const z = normalise(cross3(x,side)), y = cross3(z,x);
 return x.map((n,i)=>[n,y[i],z[i]]);
}
function markedBump(raw,k,e) {
 const ref = shape($("bone").value,fitKey()).v, count = raw.v.length/3;
 const path = k === "turn/rounded" ? e.rounded_path : e.path;
 const v = new Float32Array(raw.v.length+6); v.set(raw.v);
 v.set(atPoint(ref,e.path[0]),raw.v.length); v.set(atPoint(ref,e.path.at(-1)),raw.v.length+3);
 return {...raw,v,highlight:path.slice(1).flatMap((cur,i)=>[path[i],cur]),guide:[count,count+1]};
}
function bumpReadout() {
 const events = bone().bumps.events, spot = bumpSpot(), score = turnRow();
 const mean = k => percent(events.reduce((s,e)=>s+e[k],0)/events.length);
 const below = events.filter(e=>e.after < .0025).length;
 const stats = events.length ? "Mean excursion height was "+mean("height")+" before and "+mean("after")+" after. "+below+" of "+events.length+" measured stretches now fall below 0.25% of the bone diagonal." : "No stretch met the excursion criteria.";
 const detail = spot ? bumpWords[spot.side]+". Height as fitted "+percent(spot.height)+", after rounding "+percent(spot.rounded)+", after bump reduction "+percent(spot.after)+". " : "";
 $("quality").textContent = detail+stats;
 const why = spot && spot.limit ? "Limiting condition · "+spot.limit+". " : "";
 $("outcome").textContent = why+"A fresh scan finds "+bone().bumps.scan_count+" excursions on the edited sheet. "+pretty(score.triangles)+" faces. Maximum mapped displacement since island removal "+percent(score.fit_distance)+". Triangle crossings "+score.crossings+".";
}
function bumpTable() {
 $("bump-results").hidden = !bumpMode();
 if (!bumpMode()) return;
 const body = $("bump-rows"); body.replaceChildren();
 bone().bumps.events.forEach((e,i) => {
  const tr = body.insertRow(), btn = document.createElement("button");
  btn.type = "button"; btn.textContent = bumpName(e,i);
  btn.onclick = () => { $("detail").value="b"+i; handleChange("detail"); $("original").scrollIntoView({block:"center"}); };
  tr.insertCell().append(btn); tr.setAttribute("aria-current",String($("detail").value === "b"+i));
  for (const value of [e.height,e.rounded,e.after]) tr.insertCell().textContent=percent(value);
 });
}
startDetail();
