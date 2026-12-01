import * as viewer from "./viewport.js";

const el=id=>document.getElementById(id);
const state={key:"",rows:[],signature:"",history:[],draft:[],frame:null,ready:false,loaded:false};
let revision=0,busy=false,queued=false;
const applied=()=>state.history.at(-1)||[];
const sorted=ids=>[...new Set(ids)].sort((a,b)=>a-b);
const pct=n=>Number((100*n).toFixed(2))+"%";
const storage=()=>"anthroforge.pruning.v1."+state.key+"."+state.signature;
const changed=()=>state.draft.length>applied().length;
const message=(text,bad=false)=>{el("status").textContent=text;el("status").classList.toggle("bad",bad);};

async function api(route,body,binary=false) {
    const response=await fetch("/api/"+route,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
    if(!response.ok) throw Error(await response.text());
    return binary?response.blob():response.json();
}

function restore() {
    try {
        const rows=JSON.parse(localStorage.getItem(storage())||"[]"),available=new Set(state.rows.map(r=>r.id));
        if(!Array.isArray(rows) || !rows.every(row=>Array.isArray(row)&&row.every(id=>available.has(id)))) return [];
        return rows.map(sorted);
    } catch {return [];}
}

function persist() {
    try {localStorage.setItem(storage(),JSON.stringify(state.history));}
    catch {message("Applied in this tab. Browser storage is unavailable.",true);}
}

function controls() {
    el("apply").disabled=!state.ready || !changed();
    el("undo").disabled=!state.loaded || !state.history.length;
    el("download").disabled=!state.loaded || !state.frame;
    el("focus").disabled=!state.ready || !state.frame?.loss;
    el("limit").disabled=!state.loaded || !state.rows.length;
}

function toggle(id,on) {
    el("limit").value="0";
    state.draft=on?sorted([...state.draft,id]):state.draft.filter(i=>i!==id);
    update();
}

function option(row,i) {
    const label=document.createElement("label"),box=document.createElement("input");
    const caption=document.createElement("span"),quantity=document.createElement("small");
    box.type="checkbox";box.checked=state.draft.includes(row.id);box.disabled=applied().includes(row.id);
    caption.textContent="Projection "+String.fromCharCode(65+i);quantity.textContent=pct(row.fraction);
    label.title=row.centres+" supporting centres · CGAL tip "+row.id;
    box.onchange=()=>toggle(row.id,box.checked);
    label.append(box,caption,quantity);
    const wrap=document.createElement("div"),locate=document.createElement("button");
    locate.textContent="Locate";locate.setAttribute("aria-label","Locate "+caption.textContent);
    locate.onclick=()=>viewer.focusRegion(row.center,row.span);wrap.append(label,locate);return wrap;
}

function list() {
    el("list").replaceChildren(...state.rows.map(option));
    el("none").hidden=!state.loaded || state.rows.length>0;controls();
}

function threshold() {
    const limit=Number(el("limit").value);
    state.draft=sorted([...applied(),...state.rows.filter(r=>r.fraction<=limit).map(r=>r.id)]);
    list();update();
}

function show() {
    if(!state.frame) return;
    const {before,after,loss,lostSheet}=state.frame,mode=el("display").value;
    viewer.show(null,before,after,mode,mode==="solid"?0xd8cba8:null);
    viewer.showLoss(mode==="solid"?loss:lostSheet,mode==="sheet");
}

function report(frame) {
    state.frame=frame;state.ready=true;show();controls();
    const a=frame.before.metrics,b=frame.after.metrics;
    el("features").textContent=state.draft.length;
    el("volume").textContent=pct(frame.lost/frame.originalVoxels);
    el("centres").textContent=a.vertices.toLocaleString()+" → "+b.vertices.toLocaleString();
    el("faces").textContent=a.faces.toLocaleString()+" → "+b.faces.toLocaleString();
    el("after").textContent=changed()?"Removal preview":"Applied result";
    if(!state.draft.length) return message(state.rows.length?"Original geometry. Check a projection to preview its removal.":"Original geometry. No eligible terminal projection was found.");
    message((changed()?"Preview ready":"Removal applied")+" · "+b.crossings+" sheet crossings · topology preserved on both validation grids.");
}

async function pump() {
    if(busy || !queued || !state.loaded) return;
    busy=true;queued=false;
    const ticket=revision,body={case:state.key,features:[...state.draft]};
    try {
        const frame=await api("prune",body);
        if(ticket===revision) report(frame);
    } catch(error) {
        if(ticket===revision) await failed(ticket,error.message);
    } finally {busy=false;if(queued) pump();}
}

async function failed(ticket,reason) {
    if(!state.frame) {
        try {
            const original=await api("prune",{case:state.key,features:[]});
            if(ticket!==revision) return;
            state.frame=original;show();
        } catch { /* Keep the backend diagnostic below. */ }
    }
    if(ticket!==revision) return;
    state.ready=false;controls();el("after").textContent="Last available geometry";message(reason,true);
}

function update() {
    revision++;state.ready=false;queued=true;controls();
    el("after").textContent="Updating preview…";message("Checking the selected features and rebuilding the represented solid…");
    pump();
}

function apply() {
    if(!state.ready || !changed()) return;
    state.history.push([...state.draft]);el("limit").value="0";list();report(state.frame);persist();
}

function undo() {
    if(!state.history.length) return;
    state.history.pop();state.draft=[...applied()];el("limit").value="0";persist();list();update();
}

function reset() {
    revision++;queued=false;state.key=el("case").value;state.loaded=false;state.ready=false;state.frame=null;
    state.rows=[];state.history=[];state.draft=[];list();viewer.resetGeometry();viewer.fit();
    for(const id of ["features","volume","centres","faces"]) el(id).textContent="—";
    el("after").textContent="Loading…";message("Finding terminal projections and measuring their individual volumes…");
}

function initialSelection() {
    if(state.key==="branch" && !state.history.length && state.rows.length) {
        el("limit").value="0";state.draft=[state.rows[0].id];list();update();return;
    }
    el("limit").value=state.history.length?"0":".01";threshold();
}

async function load() {
    reset();const ticket=revision;
    try {
        const data=await api("features",{case:state.key});
        if(ticket!==revision) return;
        state.loaded=true;state.rows=data.features;state.signature=data.signature;state.history=restore();
        initialSelection();
    } catch(error) {if(ticket===revision) message(error.message,true);}
}

async function download() {
    const format=el("format").value,key=state.key;
    try {
        const blob=await api("prune-export",{case:key,features:applied(),format},true);
        const href=URL.createObjectURL(blob),a=document.createElement("a");
        a.href=href;a.download=key+"-simplified."+format;a.click();setTimeout(()=>URL.revokeObjectURL(href),1000);
    } catch(error) {message(error.message,true);}
}

function bind() {
    const requested=new URLSearchParams(location.search).get("case");
    if([...el("case").options].some(o=>o.value===requested)) el("case").value=requested;
    el("case").onchange=load;el("limit").onchange=threshold;el("display").onchange=show;
    el("undo").onclick=undo;el("apply").onclick=apply;el("download").onclick=download;
    el("focus").onclick=viewer.focusLoss;el("fit").onclick=viewer.fit;
}
try {viewer.start(()=>{});bind();load();}
catch(error) {message("Could not start the 3D viewer. "+error.message,true);}
