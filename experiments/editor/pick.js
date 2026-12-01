import * as view from "./viewport.js";

const el=id=>document.getElementById(id);
const query=new URLSearchParams(location.search);
const state={key:"",input:null,example:null,vertex:null,patch:null,result:null,applied:false};
let revision=0,originalView=false;
const status=(text,bad=false)=>{el("status").textContent=text;el("status").classList.toggle("bad",bad);};
const storage=()=>"anthroforge.surface-part.v1."+state.key+"."+state.input.sourceHash;
const percent=value=>(value*100).toFixed(2)+"%";

async function api(route,body,binary=false) {
    const response=await fetch("/api/part-"+route,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
    if(!response.ok) throw Error(await response.text());
    return binary?response.blob():response.json();
}

function buttons() {
    el("apply").disabled=!state.result || state.applied;
    el("undo").disabled=state.vertex===null;
    el("undo").textContent=state.applied?"Undo removal":"Clear selection";
    el("save").disabled=!state.applied;
    el("example").hidden=!state.example;el("example").disabled=!state.example || state.applied;
}

function draw() {
    const input=state.input;
    if(!input) return;
    view.showPart(input.source,state.patch?.triangles,originalView?input.original:(state.result?.solid??input.original));
    if(state.vertex!==null) view.annotate([{vertices:[state.vertex],action:"keep"}]);
    el("compare").hidden=!state.result;el("compare").textContent=originalView?"Show removal":"Show original medial solid";
    el("after").textContent=state.result && !originalView?(state.applied?"Applied medial solid":"Removal preview"):"Original medial solid";
    el("area").textContent=state.patch?percent(state.patch.area)+" of source surface selected":"Selected surface";
    buttons();
}

function resetPick() {
    revision++;originalView=false;Object.assign(state,{vertex:null,patch:null,result:null,applied:false});buttons();
}

function home() {
    if(!state.example) return view.fit();
    const basis=state.input.basis;
    const rotate=p=>basis[0].map((_,j)=>p.reduce((sum,v,i)=>sum+v*basis[i][j],0));
    view.orient(rotate(state.example.direction),rotate(state.example.up));
}

async function choose(vertex,restore=false) {
    if(!state.input || state.applied) return;
    resetPick();state.vertex=vertex;draw();
    const ticket=revision,body={case:state.key,vertex};
    status("Finding a closed boundary around the clicked protrusion…");
    try {
        const patch=await api("pick",body);
        if(ticket!==revision) return;
        state.patch=patch;draw();status("Surface selected. Checking removal at the attachment…");
        const result=await api("preview",body);
        if(ticket!==revision) return;
        state.result=result;state.applied=restore;draw();report();
    } catch(error) {if(ticket===revision) status(error.message,true);}
}

function report() {
    const s=state.result.stats;
    status((state.applied?"Applied":"Preview ready")+" · "+percent(s.fraction)+" of represented volume removed · "+
           s.removed+" medial centres removed · connectivity and openings preserved on both grids.");
}

function remember(vertex) {
    try {
        if(vertex===null) localStorage.removeItem(storage());
        else localStorage.setItem(storage(),String(vertex));
    } catch {status("The edit is available in this tab. Browser storage is unavailable.",true);}
}

function apply() {
    if(!state.result) return;
    state.applied=true;draw();report();remember(state.vertex);
}

function clearPick() {
    if(state.applied) remember(null);
    resetPick();draw();status("Click once on a protrusion to select it.");
}

function saved() {
    try {
        const value=localStorage.getItem(storage());
        return value!==null && /^\d+$/.test(value)?Number(value):null;
    } catch {return null;}
}

async function load(useExample=false) {
    resetPick();state.key=el("case").value;state.input=null;state.example=null;
    const ticket=revision;view.resetGeometry();buttons();el("area").textContent="Selected surface";
    el("after").textContent="Original medial solid";status("Loading the original surface and medial solid…");
    try {
        const data=await api("input",{case:state.key});
        const fixture=await exampleData;
        if(ticket!==revision) return;
        state.input=data;state.example=fixture?.sourceHash===data.sourceHash?fixture:null;
        draw();home();const prior=saved();
        if(prior!==null) return choose(prior,true);
        if(useExample && state.example) return choose(state.example.vertex);
        status("Click once on a protrusion to select it.");
    } catch(error) {if(ticket===revision) status(error.message,true);}
}

async function download() {
    if(!state.applied) return;
    const key=state.key,format=el("format").value;
    try {
        const blob=await api("export",{case:key,vertex:state.vertex,format},true);
        const url=URL.createObjectURL(blob),link=document.createElement("a");
        link.href=url;link.download=key+"-single-feature."+format;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
    } catch(error) {status(error.message,true);}
}

const exampleData=fetch("/scapula-example.json").then(r=>r.ok?r.json():null).catch(()=>null);
function start() {
    const key=query.get("case");
    if([...el("case").options].some(o=>o.value===key)) el("case").value=key;
    view.start(()=>{});view.clickSurface(choose);
    el("compare").onclick=()=>{originalView=!originalView;draw();};
    el("example").onclick=()=>choose(state.example.vertex);el("fit").onclick=home;
    el("case").onchange=()=>load();el("apply").onclick=apply;el("undo").onclick=clearPick;el("save").onclick=download;
    load(query.get("example")==="acromion");
}
try {start();} catch(error) {status("Could not open the 3D viewer. "+error.message,true);}
