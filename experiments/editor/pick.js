import * as view from "./viewport.js";

const el=id=>document.getElementById(id);
const query=new URLSearchParams(location.search);
const state={key:"",input:null,example:null,vertex:null,patch:null,result:null,applied:false};
const defaults={mode:"auto",scale:25,reach:0};
let revision=0,originalView=false,timer=null,dragging=false,dragBusy=false,dragDirty=false;
const status=(text,bad=false)=>{el("status").textContent=text;el("status").classList.toggle("bad",bad);};
const storage=()=>"anthroforge.surface-part.v1."+state.key+"."+state.input.sourceHash;
const percent=value=>(value*100).toFixed(2)+"%";
const settings=()=>({mode:el("mode").value,scale:Number(el("scale").value),reach:Number(el("reach").value)});
const recipe=()=>({case:state.key,vertex:state.vertex,settings:settings()});
const isRelief=()=>state.patch?.method==="relief" || (!state.patch && el("mode").value==="relief");

async function api(route,body,binary=false) {
    const response=await fetch("/api/part-"+route,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
    if(!response.ok) throw Error(await response.text());
    return binary?response.blob():response.json();
}

function setSettings(options) {
    for(const [key,value] of Object.entries({...defaults,...options})) el(key).value=String(value);
    controlLabels();
}

function controlLabels() {
    const {scale,reach,mode}=settings();
    el("scale-value").textContent=scale+"%";el("reach-value").textContent=(reach>0?"+":"")+reach+"%";
    el("scale").disabled=state.applied || mode==="part";
    el("reach").disabled=el("mode").disabled=state.applied;
}

function buttons() {
    el("apply").disabled=!state.result || state.applied;
    el("undo").disabled=state.vertex===null;el("undo").textContent=state.applied?"Undo removal":"Clear selection";
    el("save").disabled=!state.applied;el("example").hidden=!state.example;el("example").disabled=!state.example || state.applied;
    const medial=el("format").querySelector('[value="ma"]');medial.disabled=isRelief();
    if(medial.disabled) el("format").value="obj";
    el("focus").hidden=!state.patch;controlLabels();
}

function draw() {
    if(!state.input) return;
    const original=isRelief()?state.input.source:state.input.original;
    view.showPart(state.input.source,state.patch?.triangles,originalView?original:(state.result?.solid??original));
    if(state.vertex!==null) view.annotate([{vertices:[state.vertex],action:"keep"}]);
    const kind=isRelief()?"source surface":"medial solid";
    el("compare").hidden=!state.result;el("compare").textContent=originalView?"Show removal":"Show original "+kind;
    el("after").textContent=state.result && !originalView?(state.applied?"Applied "+kind:"Removal preview"):"Original "+kind;
    el("area").textContent=state.patch?percent(state.patch.area)+" of source surface selected":"Selected surface";
    el("dimensions").textContent=dimensionSummary(state.patch);
    buttons();
}

function dimensionSummary(patch) {
    if(!patch) return "";
    if(!patch.classification) return "Dimensional classification is unavailable for this variant.";
    const {regions,patches}=patch.classification;
    const kinds=["compact","curve","sheet"];
    const labels=regions.map(r=>r.dimension+"D "+kinds[r.dimension]+" (region "+r.id+")");
    return labels.join(", ")+" · "+patches.length+" CGAL "+(patches.length===1?"patch":"patches")+" touched";
}

function invalidate() {
    clearTimeout(timer);timer=null;dragging=false;dragDirty=false;revision++;originalView=false;state.patch=null;state.result=null;state.applied=false;
}

function home() {
    if(!state.example) return view.fit();
    const basis=state.input.basis;
    const rotate=p=>basis[0].map((_,j)=>p.reduce((sum,v,i)=>sum+v*basis[i][j],0));
    view.orient(rotate(state.example.direction),rotate(state.example.up));
}

async function selectRegion(ticket,body,restore) {
    try {
        const patch=await api("pick",body);
        if(ticket!==revision) return;
        state.patch=patch;draw();
        status("Checking removal for this boundary…");
        const result=await api("preview",body);
        if(ticket!==revision) return;
        state.result=result;state.applied=restore;draw();report();
    } catch(error) {if(ticket===revision) status(error.message,true);}
}

function choose(vertex,restore=false) {
    if(!state.input || state.applied) return;
    invalidate();state.vertex=vertex;draw();
    status("Finding the feature boundary…");
    return selectRegion(revision,recipe(),restore);
}

function queueSample() {
    if(dragging && dragDirty && !dragBusy && timer===null) timer=setTimeout(sampleBoundary,60);
}

async function sampleBoundary() {
    timer=null;dragBusy=true;dragDirty=false;
    const ticket=revision,body=recipe();
    try {
        const patch=await api("pick",body);
        if(ticket!==revision) return;
        state.patch=patch;draw();
        status("Showing offset "+body.settings.reach+"% at fit radius "+body.settings.scale+"%. Release to check removal.");
    } catch(error) {if(ticket===revision) {state.patch=null;draw();status(error.message,true);}}
    finally {dragBusy=false;queueSample();}
}

function adjust(finish) {
    if(state.applied) return;
    controlLabels();
    if(state.vertex===null) return;
    if(finish) return choose(state.vertex);
    if(!dragging) {
        invalidate();dragging=true;draw();status("Updating the feature boundary…");
    }
    dragDirty=true;queueSample();
}

function report() {
    const s=state.result.stats,action=state.applied?"Applied":"Preview ready";
    if(isRelief()) return status(action+" · "+percent(s.fraction)+" of source volume removed · edited surface exports as OBJ.");
    status(action+" · "+percent(s.fraction)+" of represented volume removed · "+
           s.removed+" medial centres removed · connectivity and openings preserved on both grids.");
}

function remember(value) {
    try {
        if(value===null) localStorage.removeItem(storage());
        else localStorage.setItem(storage(),JSON.stringify(value));
    } catch {status("The edit is available in this tab. Browser storage is unavailable.",true);}
}

function apply() {
    if(!state.result) return;
    originalView=false;state.applied=true;draw();report();remember(recipe());
}

function clearPick() {
    if(state.input) remember(null);
    invalidate();state.vertex=null;draw();status("Click once on a protrusion to select it.");
}

function saved() {
    try {
        const value=JSON.parse(localStorage.getItem(storage()));
        if(Number.isInteger(value)) return {vertex:value,settings:{...defaults,mode:"part"}};
        return Number.isInteger(value?.vertex)?value:null;
    } catch {return null;}
}

function example() {
    const fixture=state.example;
    setSettings(fixture.settings);
    const pending=choose(fixture.vertex);
    if(fixture.name==="bump") pending.then(()=>{if(state.example===fixture && state.vertex===fixture.vertex) view.focusPart(state.patch?.triangles);});
    return pending;
}

function activate(data,examples,wanted) {
    state.input=data;state.example=examples.find(item=>item?.sourceHash===data.sourceHash);
    if(state.example) el("example").textContent="Try "+(state.example.name==="acromion"?"an acromion":"a "+state.example.name)+" point";
    draw();home();const prior=saved();
    if(prior) {setSettings(prior.settings);return choose(prior.vertex,true);}
    if(wanted && state.example?.name===wanted) return example();
    status("Click once on a protrusion to select it.");
}

async function load(wanted=null) {
    invalidate();state.vertex=null;state.key=el("case").value;state.input=null;state.example=null;
    const ticket=revision;setSettings(defaults);view.resetGeometry();buttons();
    el("area").textContent="Selected surface";el("dimensions").textContent="";el("after").textContent="Original medial solid";el("compare").hidden=true;
    status("Loading the original surface and medial solid…");
    try {
        const [input,fixtures]=await Promise.all([api("input",{case:state.key}),exampleData]);
        if(ticket===revision) return activate(input,fixtures,wanted);
    } catch(error) {if(ticket===revision) status(error.message,true);}
}

async function download() {
    if(!state.applied) return;
    const body={...recipe(),format:el("format").value};
    try {
        const blob=await api("export",body,true);
        const url=URL.createObjectURL(blob),link=document.createElement("a");
        link.href=url;link.download=body.case+"-single-feature."+body.format;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
    } catch(error) {status(error.message,true);}
}

const exampleData=Promise.all(["scapula","ridge","bump"].map(name=>fetch("/"+name+"-example.json").then(r=>r.ok?r.json():null).catch(()=>null)));
function start() {
    const key=query.get("case")??({ridge:"ridge",bump:"femur_bump"})[query.get("example")];
    if([...el("case").options].some(o=>o.value===key)) el("case").value=key;
    view.start(()=>{});view.clickSurface(choose);
    el("compare").onclick=()=>{originalView=!originalView;draw();};el("example").onclick=example;el("fit").onclick=home;
    el("focus").onclick=()=>view.focusPart(state.patch?.triangles);
    el("mode").onchange=()=>adjust(true);
    for(const id of ["reach","scale"]) {el(id).oninput=()=>adjust(false);el(id).onchange=()=>adjust(true);}
    el("case").onchange=()=>load();el("apply").onclick=apply;el("undo").onclick=clearPick;el("save").onclick=download;
    load(query.get("example"));
}
try {start();} catch(error) {status("Could not open the 3D viewer. "+error.message,true);}
