import {$,S,api,names,note,packed,phases,settings,signal} from "./state.js";
import * as v from "./scene.js";
import {classification,extraction,inspect} from "./layers.js";
import {bindFeature,enterFeature,resetDraft,restore,selectFeature} from "./feature.js";
import {bindCoords,resetCoords,setupRegions,showCoords} from "./phase4.js";
import {bindStudies,toolKey} from "./studies.js";
import {bindProject,finishOpen,setControl,validateSelection} from "./project.js";
import {bindSheet,currentSheet,sheetControls} from "./sheet.js";
import {bindFits,enterFits,restoreFits} from "./fits.js";
const url=new URL(location.href),cache=new Map();
let boneVersion=0;
function selection(box,value){
 if([ ...box.options ].some(o=>o.value===value))box.value=value;
}
function address(){
 const u=new URL(location.href);
 for(const k of ["method","arm","setting"])u.searchParams.delete(k);
 for(const [k,val] of Object.entries({specimen:S.bone,phase:S.phase,mode:S.mode,route:$("route").value,resolution:$("sheet-tolerance").value}))u.searchParams.set(k,val);
 if(S.phase==="coordinates")for(const k of ["method","arm","setting"])u.searchParams.set(k,$(k).value);
 history.replaceState(null,"",u);
}
function chrome(){
 sheetControls();
 document.querySelectorAll("[data-pane]").forEach(p=>p.hidden=p.dataset.pane!==S.phase);
 document.querySelectorAll("[data-phase]").forEach(b=>{if(b.dataset.phase===S.phase)b.setAttribute("aria-current","step");else b.removeAttribute("aria-current");});
 $("compare").hidden=true;$("view-title").textContent=phases[S.phase];$("inspector").textContent={extract:"Extraction route",classify:"Surface inspector",simplify:"Simplification",coordinates:"Coordinate editor",fit:"Primitive controls"}[S.phase];
 $("build").disabled=false;address();
}
async function render(){
 const ticket=++S.revision;chrome();if(!S.data)return;
 if(S.phase!=="simplify"||S.mode==="feature"){v.clear();v.legend([]);v.draw();}
 note("Loading selected model…");
 try{if(S.phase==="extract")await extraction(ticket);if(S.phase==="classify")classification();
  if(S.phase==="simplify")await (S.mode==="feature"?enterFeature():currentSheet(ticket));
  if(S.phase==="coordinates")showCoords();if(S.phase==="fit")await enterFits(ticket);if(ticket===S.revision)v.draw();
 }catch(e){if(ticket===S.revision)note(e.message,true);}
}
function phase(value){
 S.phase=value;signal();
}
function clicked(face,point){
 if(!S.data||!(S.phase==="classify"||(S.phase==="simplify"&&S.mode==="feature"&&!S.applied)))return;
 if(S.phase==="classify"){if(!S.applied)resetDraft();S.face=face;S.point=point;inspect();return;}
 S.face=face;S.point=point;selectFeature();
}
function toFeature(){
 if(S.applied){S.point=S.applied.vertex;S.face=null;}
 S.mode="feature";resetDraft();phase("simplify");
}
function loadFields(raw){
 const fields={...raw.fields,initial:raw.initial};
 return Object.assign(raw,{xyz:packed(raw.geometry.points,Float32Array),faces:packed(raw.geometry.faces,Uint32Array),
  fields:Object.fromEntries(Object.entries(fields).map(([k,s])=>[k,packed(s,Uint16Array)])),edgeIds:packed(raw.edges,Uint32Array)});
}
async function loadBone(initial=false,opening=false){
 const bone=$("bone").value,ticket=++boneVersion;++S.revision;S.bone=bone;S.data=null;S.face=null;S.point=null;S.applied=null;
 resetDraft();resetCoords();v.clear();v.legend([]);v.draw();$("name").textContent=names[bone];$("metrics").replaceChildren();
 $("view-state").textContent="Loading specimen…";document.querySelector("aside").inert=true;note("Loading source geometry and measured handoffs…");
 $("coord-region").replaceChildren();
 try{const data=cache.get(bone)??loadFields(await api("source"));cache.set(bone,data);if(ticket!==boneVersion)return;
  S.data=data;restore();try{S.toolEdit=JSON.parse(localStorage.getItem(toolKey()));}catch{S.toolEdit=null;}
  S.project=opening;settings(initial?url.searchParams.get("setting"):null);setupRegions();v.fit();document.querySelector("aside").inert=false;if(!opening)signal();
 }catch(e){if(ticket===boneVersion)note(e.message,true);}
}
async function openProject(p){
 const data=cache.get(p.specimen)??loadFields(await api("source",{case:p.specimen}));
 validateSelection(p,data);cache.set(p.specimen,data);
 if(p.applied)await api("preview",{case:p.specimen,feature:p.applied});
 $("bone").value=p.specimen;await loadBone(false,true);
 S.phase=p.phase;S.mode=p.mode;S.face=p.face;S.point=p.point;S.applied=p.applied;S.toolEdit=p.tool;
 const c=p.controls;for(const id of ["method","arm"])setControl(id,c[id]);settings(c.setting);
 setControl("sheet-tolerance",String(Number(p.sheetTolerance??.05)*100));
 for(const id of ["field","route","pick-mode","reach","scale","coord-input","coord-region","policy","solver"])setControl(id,c[id]);
 $("boundaries").checked=p.boundaries;$("skin").checked=p.skin;
 restoreFits(p.primitive);await render();await finishOpen(p);
}
function bind(){
 document.addEventListener("lab-render",render);$("bone").onchange=()=>loadBone();
 document.addEventListener("lab-tool-edit",()=>{resetCoords();S.phase="coordinates";$("coord-input").value="tool";signal();});
 document.querySelectorAll("[data-phase]").forEach(b=>b.onclick=()=>phase(b.dataset.phase));
 document.querySelectorAll("[data-mode]").forEach(b=>b.onclick=()=>{S.mode=b.dataset.mode;signal();});
 for(const id of ["route","skin","field","boundaries"])$(id).onchange=signal;
 for(const id of ["method","arm","setting"])$(id).onchange=()=>{if(id!=="setting")settings(id==="arm"?$("setting").value:null);resetCoords();signal();};
 $("to-feature").onclick=toFeature;
 bindFeature();bindSheet();bindCoords();bindFits();bindStudies();bindProject(openProject);
}
function start(){
 $("coord-holder").append($("sweep-template").content.cloneNode(true));
 selection($("bone"),url.searchParams.get("specimen"));for(const id of ["method","arm","route"])selection($(id),url.searchParams.get(id));
 const phase=url.searchParams.get("phase");if(Object.hasOwn(phases,phase))S.phase=phase;
 const mode=url.searchParams.get("mode");S.mode=["feature","restored"].includes(mode)?mode:"sheet";
 const level=url.searchParams.get("resolution")??(mode==="sheet"?"5":null);
 if(level!==null&&Number.isInteger(Number(level)*2)&&+level>=0&&+level<=7.5)$("sheet-tolerance").value=level;
 v.init(clicked);bind();chrome();loadBone(true);
}
try{start();}catch(e){note("The 3D workspace could not start. "+e.message,true);}
