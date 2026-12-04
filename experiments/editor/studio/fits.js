import {$,S,api,kinds,note,pct,saveBlob,stats,signal} from "./state.js";
import * as scene from "./scene.js";

const sessions=new Map(),catalogues=new Map(),history=new WeakMap();
let state=null,study=null,display=null,pending=null,context="";
const sourceArgs=()=>({fitInput:$("fit-input").value,tolerance:+$("sheet-tolerance").value/100,feature:S.applied});
const contextKey=()=>JSON.stringify([S.bone,$("fit-input").value==="active"?sourceArgs():"benchmark"]);
const region=()=>study.regions[state.region];
const choice=()=>region().candidates[state.candidate];
const recipeKey=()=>state.region+"/"+state.candidate;
const draft=()=>state.drafts[recipeKey()]??={handle:choice().edit_handle??0,edits:{}};
const params=()=>({...sourceArgs(),regionIndex:state.region,candidate:state.candidate,edits:draft().edits});
const fresh=()=>({region:0,candidate:null,drafts:{},overlay:false,view:"solid"});
const options=(id,items)=>$(id).replaceChildren(...items.map((s,i)=>new Option(s,i)));
const active=ticket=>ticket===S.revision&&S.phase==="fit";
export const fitState=()=>Number.isInteger(state?.candidate)&&study&&context===contextKey()?{input:$("fit-input").value,sheet:study.sheet,state:structuredClone(state)}:null;
export function validateFitState(saved,data){
 if(saved==null)return;
 const s=saved.state, mode=saved.input;
 if(!["active","benchmark"].includes(mode)||(mode==="active"&&data.info.extractor!=="mattopo"))throw Error("Invalid fitting input in workspace.");
 if(!s||!Number.isInteger(s.region)||s.region<0||s.region>=data.regions.length||!Number.isInteger(s.candidate)||s.candidate<0)throw Error("Invalid primitive selection.");
 if(!["solid","sheet"].includes(s.view)||!s.drafts||typeof s.drafts!=="object"||typeof s.overlay!=="boolean")throw Error("Invalid primitive view.");
 for(const [key,d] of Object.entries(s.drafts)){
  if(!/^\d+\/\d+$/.test(key)||!Number.isInteger(d?.handle)||d.handle<0||!d.edits||typeof d.edits!=="object")throw Error("Invalid saved handle.");
  for(const [i,x] of Object.entries(d.edits)){
   if(!/^\d+$/.test(i)||!Array.isArray(x)||![2,3].includes(x.length)||!x.slice(0,2).every(Number.isFinite)||x[0]<-5||x[0]>5||x[1]<70||x[1]>130)throw Error("Invalid saved handle edit.");
   if(x.length===3&&!["normal","along","across"].includes(x[2]))throw Error("Invalid saved movement direction.");
  }
 }
}
export function restoreFits(saved){
 $("fit-input").value=saved?.input==="active"?"active":"benchmark";
 pending=saved?{key:contextKey(),state:saved.state,sheet:saved.sheet}:null;
 if(!saved)sessions.delete(contextKey());
}
function session(){
 context=contextKey();
 state=(pending?.key===context?pending.state:null)??sessions.get(context)??fresh();
 if(!state.drafts||typeof state.drafts!=="object")throw Error("Invalid saved primitive controls.");
 sessions.set(context,state);
}
function controls(){
 const r=region();state.candidate??=r.preview??0;
 if(!r.candidates[state.candidate])throw Error("Unknown saved primitive candidate.");
 options("fit-candidate",r.candidates.map((a,i)=>a.family+(i===r.selected?" · selected":a.passed?" · passed":"")));
 $("fit-candidate").value=state.candidate;$("fit-region").value=state.region;
 $("fit-overlay").checked=state.overlay;$("fit-view").querySelector('[value="sheet"]').disabled=r.dimension!==2;
 $("fit-view").value=r.dimension===2?state.view:"solid";
 $("fit-verdict").textContent=verdict(choice(),r);$("fit-edit").hidden=true;
 const seam=study.interfaces?.find(i=>i.regions.includes(r.region));$("fit-seam").hidden=!seam;
 if(seam)$("fit-seam").textContent=seam.max_gap==null?"Attachment study · adjacent primitive unavailable.":"Independent region fits · maximum seam gap "+pct(seam.max_gap)+".";
}
function verdict(a,r){
 if(a.error)return a.error;
 const selected=r.selected===state.candidate?"Selected · fewest fitted parameters.":a.passed?"Passed.":"Research preview · failed the fit screen.";
 const base=a.baseline,after=a.edit,reason=[];
 if(a.max_error>.05)reason.push("surface error "+pct(a.max_error));
 if(base.medial_crossings)reason.push(base.medial_crossings+" medial crossings");
 if(base.crossings||after.crossings)reason.push(base.crossings+" / "+after.crossings+" solid crossings before / after edit");
 if(base.components!==1||base.euler!==a.expected_euler||after.components!==1||after.euler!==a.expected_euler)reason.push("solid topology differs");
 if(a.opening_ok===false)reason.push("opening coverage below 80%");
 if(after.medial_crossings)reason.push(after.medial_crossings+" medial crossings after the test edit");
 if(base.collapsed_faces||after.collapsed_faces)reason.push("collapsed medial triangles");
 return [selected,...reason].join(" · ");
}
async function fetchCatalogue(ticket){
 const key=context,record=catalogues.get(key)??await api("fits",sourceArgs());
 if(!active(ticket))return false;
 if(pending?.key===key&&pending.sheet!==undefined&&pending.sheet!==record.sheet)throw Error("The saved primitive references a different sheet.");
 pending=null;
 catalogues.set(key,record);study=record;
 if(!study.regions[state.region])throw Error("Unknown saved primitive region.");
 options("fit-region",study.regions.map(r=>r.dimension+"D "+kinds[r.dimension]+" · region "+r.region));
 const input=study.sheet?"MATTopo sheet · "+pct(study.tolerance)+" tolerance":"CGAL guide and frozen source regions";
 $("fit-origin").textContent=input+($("fit-input").value==="active"&&S.applied?" · applied feature edit":" · uncut source");
 return true;
}
export async function enterFits(ticket){
 $("fit-input").querySelector('[value="active"]').disabled=S.data.info.extractor!=="mattopo";
 if(S.data.info.extractor!=="mattopo")$("fit-input").value="benchmark";
 session();display=null;$("fit-edit").hidden=true;$("fit-verdict").textContent="";
 $("view-state").textContent="Fitting input";stats({});note("Loading primitive fits…");
 if(!await fetchCatalogue(ticket))return;
 controls();await loadPreview(ticket);
}
async function loadPreview(ticket){
 display=null;$("fit-edit").hidden=true;scene.clear();scene.draw();
 if(choice().error){scene.source(null,null,.32);scene.draw();stats({});$("view-state").textContent="No fitted primitive";note(choice().error,true);return;}
 note("Evaluating primitive geometry…");
 try{const data=await api("fit-preview",params());if(!active(ticket))return;
  display=data;options("fit-handle",data.roles.map((role,i)=>role+" "+(i+1)));
  $("fit-scale-label").textContent=["Axis length","Section width","Medial radius"][region().dimension];
  $("fit-edit").hidden=false;draw();
 }catch(e){if(active(ticket)){return failedPreview(e,ticket);}}
}
async function failedPreview(error,ticket){
 const d=draft(),hadEdits=Object.keys(d.edits).length>0;
 if(hadEdits){d.edits=history.get(d)?.pop()??{};await loadPreview(ticket);}
 else{$("view-state").textContent="Preview unavailable";stats({});}
 if(active(ticket))note((hadEdits?"Edit rejected. ":"")+error.message,true);
}
function selectHandle(i){draft().handle=i;draw();}
function readSliders(){
 const d=draft(),values=d.edits[d.handle]??[0,100];
 $("fit-handle").value=d.handle;$("fit-shift").value=values[0];$("fit-scale").value=values[1];labels();
 $("fit-direction-row").hidden=!display.sheet;$("fit-direction").value=values[2]??"normal";
 $("fit-undo").disabled=!(history.get(d)?.length||Object.keys(d.edits).length);
}
function labels(){
 $("fit-shift-value").textContent=$("fit-shift").value+"% of diagonal";
 $("fit-scale-value").textContent=$("fit-scale").value+"%";
}
function draw(){
 if(!display)return;
 const i=draft().handle,sheet=$("fit-view").value==="sheet"&&display.sheet;
 if(!Number.isInteger(i)||!display.roles[i])throw Error("Unknown saved primitive handle.");
 scene.clear();if(state.overlay)scene.source(null,null,.14);scene.body(sheet?display.sheet:display.solid,sheet?"#67bbae":"#d9c7a6");
 scene.fitHandles(display.handles,i,selectHandle);scene.legend([["Selected control","#be361d"],["Available control","#f3b358"]]);scene.draw();
 readSliders();const c=display.checks;
 stats({"Fitted parameters":choice().parameters,"Max sampled error":pct(display.max_error),"Solid crossings":c.crossings,...(display.sheet?{"Medial crossings":c.medial_crossings,"Baseline volume IoU":pct(choice().iou)}:{})});
 $("view-state").textContent=choice().family+" · "+(sheet?"medial sheet":"restored solid");
 note((display.intact?"Displayed geometry passes embedding and topology checks.":"Displayed geometry fails embedding or topology checks.")+" Pick a control in the view or the list.",!display.intact);
}
function adjust(){
 if(!display)return;
 const d=draft(),key=d.handle,values=[+$("fit-shift").value,+$("fit-scale").value];
 if(display.sheet&&$("fit-direction").value!=="normal")values.push($("fit-direction").value);
 const stack=history.get(d)??[];stack.push(structuredClone(d.edits));history.set(d,stack);
 if(values[0]===0&&values[1]===100&&values.length===2)delete d.edits[key];else d.edits[key]=values;
 loadPreview(++S.revision);
}
function undo(){
 const d=draft(),stack=history.get(d);
 if(stack?.length)d.edits=stack.pop();else d.edits={};
 loadPreview(++S.revision);
}
async function download(){
 const name=S.bone;
 try{const data=await api("fit-export",params());saveBlob(new Blob([JSON.stringify(data)],{type:"application/json"}),name+"-primitive.json");}
 catch(e){note(e.message,true);}
}
export function bindFits(){
 $("fit-input").onchange=signal;
 $("fit-region").onchange=()=>{state.region=+$("fit-region").value;state.candidate=null;signal();};
 $("fit-candidate").onchange=()=>{state.candidate=+$("fit-candidate").value;signal();};
 $("fit-handle").onchange=()=>selectHandle(+$("fit-handle").value);
 $("fit-direction").onchange=adjust;
 $("fit-view").onchange=()=>{state.view=$("fit-view").value;draw();};
 $("fit-overlay").onchange=()=>{state.overlay=$("fit-overlay").checked;draw();};
 for(const id of ["fit-shift","fit-scale"]){$(id).oninput=labels;$(id).onchange=adjust;}
 $("fit-undo").onclick=undo;$("fit-export").onclick=download;
}
