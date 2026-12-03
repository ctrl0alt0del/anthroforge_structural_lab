import * as viewer from "./viewport.js";
import * as section from "./section.js";
const el=id=>document.getElementById(id), original=()=>({budget:100,marks:[]});
const state={case:"",input:null,applied:null,output:null,history:[],mark:null,focus:null,ready:false,revision:0};
let timer,working=false,queued=false,tool="inspect",epoch=0,sectionReady=false;
const base=()=>state.history.at(-1)?.recipe??original();
const draft=()=>({budget:Number(el("budget").value),marks:[...base().marks,...(state.mark?[state.mark]:[])]});
const different=()=>JSON.stringify(base())!==JSON.stringify(draft());
const storage=()=>"anthroforge.medial.v1."+state.case+"."+state.input.signature;
function status(text,bad=false) { el("status").textContent=text;el("status").classList.toggle("bad",bad); }
async function request(route,data,binary=false) {
    const reply=await fetch("/api/"+route,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
    if(!reply.ok) throw Error((await reply.text())||"The geometry service could not finish.");
    return binary?reply.blob():reply.json();
}
function enable() {
    el("apply").disabled=!state.ready || !different();
    el("undo").disabled=!state.input || !state.history.length;
    el("export").disabled=!state.input || !state.applied;
    el("clear").disabled=!state.mark;el("depth").disabled=state.mark?.action!=="smooth";
    el("depth-value").value=el("depth").value+"%";
}
function controls(value) {
    tool=value;viewer.setTool(value);
    document.querySelectorAll("[data-tool]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.tool===value)));
    el("help").textContent={inspect:"Drag to rotate both views. Scroll to zoom.",smooth:"Click the input surface to place the smoothing brush.",keep:"Drag a stroke across the input surface to preserve its supporting sheet."}[value];
    if(value!=="inspect" && el("display").value!=="edit") {el("display").value="edit";show();}
}
function show() {
    if(!state.applied || !state.output) return;
    const mode=el("display").value;
    viewer.show(state.input.source,state.applied,state.output,mode);
    viewer.annotate(draft().marks);
    el("left-tag").textContent=mode==="edit"?"Input surface":"Applied "+mode;
    el("right-tag").textContent="Preview "+(mode==="edit"?"sheet":mode);
}
function numbers() {
    const a=state.applied.metrics,b=state.output.metrics;
    for(const [id,k] of [["count","vertices"],["faces","faces"]]) el(id).textContent=a[k].toLocaleString()+" → "+b[k].toLocaleString();
    el("iou").textContent=(b.iou*100).toFixed(2)+"%";
    el("crossings").textContent=b.crossings===null?"Original":String(b.crossings);
}
function history() {
    el("history").replaceChildren(...state.history.map(h=>Object.assign(document.createElement("li"),{textContent:h.label})));
    el("empty").hidden=state.history.length>0;
}
function storeHistory() {
    try { localStorage.setItem(storage(),JSON.stringify(state.history)); }
    catch { status("Applied in this tab. Browser storage is unavailable.",true); }
}
function restore() {
    try { return JSON.parse(localStorage.getItem(storage())||"[]"); }
    catch { return []; }
}
function mark(action,vertices) {
    if(!state.input) return;
    if(action==="keep" && new Set(vertices).size<2) {viewer.annotate(draft().marks);status("Trace across at least two source vertices.");return;}
    state.mark={action,vertices,depth:action==="smooth"?Number(el("depth").value):100};
    state.focus=vertices[Math.floor(vertices.length/2)];
    sectionReady=false;section.plot(null);viewer.annotate(draft().marks);schedule();
}
function example() {
    const m=state.input?.hint;
    if(!m) return;
    controls(m.action);mark(m.action,m.vertices);
    el("help").textContent=m.action==="smooth"?"The example bump is selected. Adjust depth below, or click a different point.":"The example ridge is selected. Apply the step, or draw a different stroke.";
}
function demand(withBase=false) {
    return {case:state.case,base:base(),draft:draft(),focus:state.focus,sweep:state.mark?.action==="smooth",withBase};
}
function schedule() {
    state.ready=false;state.revision++;enable();clearTimeout(timer);
    status("Computing the candidate and checking sheet crossings…");
    timer=setTimeout(()=>{queued=true;pump();},180);
}
function verified(data) {
    state.output=data.output;if(data.base) state.applied=data.base;
    state.ready=true;sectionReady=!!data.section?.depths;
    section.plot(data.section);show();numbers();enable();
    const percent=Math.round(100*data.output.metrics.vertices/state.input.original.metrics.vertices);
    el("section-info").textContent=data.section?"Cut through the selected point. The axes are scaled separately to show local changes.":"Select Smooth point and click the input surface to inspect a local cut.";
    const note=state.output.marks;
    const changes=[note.changed && note.changed+" edited radii (orange)",note.protected && note.protected+" protected centres (mint)"].filter(Boolean);
    status([different()?"Preview ready":"Applied geometry",percent+"% of original vertices retained",...changes].join(" · "));
}
async function pump() {
    if(working || !queued || !state.input) return;
    queued=false;working=true;
    const revision=state.revision, key=epoch;
    try {
        const data=await request("preview",demand(!state.applied));
        if(revision===state.revision && key===epoch) verified(data);
    } catch(error) {
        if(revision===state.revision && key===epoch) {state.ready=false;enable();status(error.message,true);}
    } finally {working=false;if(queued) pump();}
}
function appliedStep() {
    if(!state.ready || !different()) return;
    const action={smooth:"Smooth point "+state.mark?.depth+"%",keep:"Protect ridge"}[state.mark?.action]??"Reduce sheet";
    state.history.push({recipe:draft(),label:action+" · "+state.output.metrics.vertices.toLocaleString()+" vertices"});
    state.applied=state.output;state.mark=null;sectionReady=false;history();storeHistory();schedule();
}
function undo() {
    if(!state.history.length) return;
    state.history.pop();state.mark=null;state.focus=base().marks.at(-1)?.vertices[0]??null;
    state.applied=state.history.length?null:state.input.original;
    el("budget").value=base().budget;section.plot(null);history();storeHistory();schedule();
}
async function download() {
    const name=state.case, applied=base();
    try {
        const blob=await request("export",{case:name,draft:applied},true);
        const url=URL.createObjectURL(blob),a=document.createElement("a");
        a.href=url;a.download=name+"-applied.ma";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
    } catch(error) {status(error.message,true);}
}
function resetCase() {
    state.case=el("case").value;state.input=null;state.ready=false;state.applied=null;state.output=null;state.mark=null;state.history=[];
    state.focus=null;state.revision++;queued=false;clearTimeout(timer);sectionReady=false;section.plot(null);
    for(const id of ["count","faces","iou","crossings"]) el(id).textContent="—";
    el("example").hidden=true;el("section-info").textContent="";history();enable();status("Loading source surface and original medial sheet…");
}
function startCase(input) {
    state.input=input;state.history=restore();state.applied=input.original;state.output=input.original;
    el("budget").value=state.history.length?base().budget:50;el("display").value="edit";el("depth").value=50;
    el("example").hidden=!input.hint;el("example").textContent=input.hint?.action==="keep"?"Use example stroke":"Use example point";
    history();controls("inspect");viewer.fit();show();numbers();
    if(state.history.length) {state.applied=null;state.focus=base().marks.at(-1)?.vertices[0]??null;schedule();}
    else if(input.hint) example();
    else schedule();
}
async function load() {
    const key=++epoch;resetCase();
    try {const data=await request("input",{case:state.case});if(epoch===key) startCase(data);}
    catch(error) {if(epoch===key)status(error.message,true);}
}
function changeDepth() {
    if(state.mark?.action!=="smooth") return;
    state.mark={...state.mark,depth:Number(el("depth").value)};
    if(sectionReady) section.depth(state.mark.depth);
    schedule();
}
function clearMark() {
    state.mark=null;state.focus=base().marks.at(-1)?.vertices[0]??null;sectionReady=false;
    section.plot(null);viewer.annotate(base().marks);schedule();
}
function bind() {
    el("case").onchange=load;el("budget").onchange=schedule;el("depth").oninput=changeDepth;
    el("apply").onclick=appliedStep;el("undo").onclick=undo;el("export").onclick=download;
    el("fit").onclick=viewer.fit;el("example").onclick=example;el("clear").onclick=clearMark;
    el("display").onchange=()=>{if(el("display").value!=="edit")controls("inspect");show();};
    document.querySelectorAll("[data-tool]").forEach(b=>b.onclick=()=>controls(b.dataset.tool));
}
const requestedCase=new URLSearchParams(location.search).get("case");
if([...el("case").options].some(o=>o.value===requestedCase)) el("case").value=requestedCase;
try {viewer.start(mark);bind();load();}
catch(error) {status("3D viewer could not start. "+error.message,true);}
