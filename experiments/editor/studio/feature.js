import {$,S,api,download,kinds,note,num,packed,pct,pick,signal,stats} from "./state.js";
import * as v from "./scene.js";
import {resetCoords} from "./phase4.js";
let debounce=0,selectionId=0;
const storage=()=>"aflab.studio.applied.v1."+S.bone+"."+S.data.info.surface_sha256;
const active=()=>S.phase==="simplify"&&S.mode==="feature";
export function restore(){
 S.applied=null;try{const r=JSON.parse(localStorage.getItem(storage()));if(r&&Number.isInteger(r.vertex))S.applied=r;}catch{}
 if(S.applied){S.point=S.applied.vertex;for(const [k,id] of [["mode","pick-mode"],["reach","reach"],["scale","scale"]])$(id).value=S.applied[k];}
}
function store(value){
 S.applied=value;
 if(S.project)return;
 try{if(value)localStorage.setItem(storage(),JSON.stringify(value));else localStorage.removeItem(storage());}
 catch{note("Browser storage is unavailable. The edit is available in this session.",true);}
}
export function resetDraft(){
 clearTimeout(debounce);selectionId++;S.patch=null;S.preview=null;S.showOriginal=false;
}
export function controls(){
 const locked=!!S.applied;
 for(const id of ["pick-mode","reach","scale","acromion"])$(id).disabled=locked;
 $("scale-out").textContent=$("scale").value+"%";$("reach-out").textContent=$("reach").value+"%";
 $("radius-row").hidden=!["auto","relief"].includes($("pick-mode").value);
 $("acromion").hidden=S.bone!=="scapula";$("applied-actions").hidden=!locked;$("clear").disabled=locked||S.point===null;
 $("preview").disabled=locked||!S.patch;$("apply").disabled=locked||!S.preview;
 $("patch-save").disabled=!S.patch;$("native-save").hidden=!S.preview?.native;
 $("compare").hidden=!active()||!S.preview;$("compare").textContent=S.showOriginal?"Show edited surface":"Show source selection";
 if(!active())$("picked").textContent=locked?"Feature removal applied. Undo to return to the original input.":
  S.preview?"Apply the previewed removal to include it in this sheet.":"Choose Feature surface to pick a point.";
}
export function showFeature(){
 controls();v.clear();const p=S.patch,r=S.preview;
 if(r&&!S.showOriginal)v.body(r.geometry);else{v.source(null,p?.mask);v.borders();}
 v.legend([[r&&!S.showOriginal?"Edited surface":"Source surface","#d8caaa"],...(p&&(!r||S.showOriginal)?[["Selected feature","#ed914a"]]:[])]);
 $("view-state").textContent=S.applied?"Applied removal":r?"Removal preview":"Source surface · feature selection";
 $("picked").textContent=p?`Patches ${p.patches.join(", ")} · region ${p.regions.join(", ")} · ${p.dimensions.map(d=>d+"D "+kinds[d].toLowerCase()).join(", ")}`:"Click the source surface to select a feature.";
 stats(p?{"Selected area":pct(p.share),"Selected faces":num(p.count),"Patches touched":p.patches.length,...(r?{"Volume removed":pct(r.removed)}:{})}:{"Native patches":S.data.info.segments,"Source faces":num(S.data.info.faces)});
 v.draw();
}
export async function selectFeature(autoPreview=false){
 resetDraft();showFeature();if(S.point===null)return note("Click the feature or use the saved example.");
 const id=selectionId,ticket=S.revision,feature=S.applied??pick();
 note("Finding the feature boundary…");
 try{const p=await api("pick",{feature});if(id!==selectionId||ticket!==S.revision||!active())return;
  S.patch={...p,mask:new Set(packed(p.faces,Uint32Array))};showFeature();
  note("Selection ready. Preview removal to run the geometry checks.");
  if(autoPreview||S.applied)await preview();
 }catch(e){if(id===selectionId&&ticket===S.revision)note(e.message,true);}
}
async function preview(){
 const id=selectionId,ticket=S.revision;note("Checking the attachment, mesh topology and proposed removal…");$("preview").disabled=true;
 try{const r=await api("preview",{feature:S.applied??pick()});
  if(ticket!==S.revision||id!==selectionId)return;S.preview=r;S.showOriginal=false;showFeature();
  note(S.applied?"Applied edit loaded.":"Preview ready. Apply to use this removal in subsequent views.");
 }catch(e){if(ticket===S.revision&&id===selectionId){showFeature();note(e.message,true);}}
}
export function enterFeature(){
 if(S.point!==null&&!S.patch)return selectFeature(!!S.applied);
 showFeature();note(S.applied?"Applied feature edit. Undo to select another removal.":"Click a feature on the original bone to choose its extent.");
}
function alter(){
 if(S.applied)return;
 if(!active()){S.mode="feature";resetDraft();signal();return;}
 resetDraft();showFeature();if(S.point!==null)debounce=setTimeout(selectFeature,100);
}
function clear(undo){
 if(undo){store(null);resetCoords();if($("coord-input").value==="edit")$("coord-input").value=S.data.info.extractor==="mattopo"?"sheet":"reduced";}
 S.face=null;S.point=null;resetDraft();if(!active()){signal();return;}showFeature();
 note(undo?"Removal undone. Restored the original feature-edit input.":"Selection cleared.");
}
function applyFeature(){
 if(!S.preview)return;
 store(pick());resetCoords();
 $("coord-input").value=S.data.info.extractor==="mattopo"&&S.preview.native?"sheet":"edit";
 if(!active()){signal();return;}
 showFeature();note(S.preview.native?"Removal applied. The sheet and restored mesh now use the edited support.":"Surface relief applied.");
}
export function bindFeature(){
 $("pick-mode").onchange=alter;$("reach").oninput=alter;$("scale").oninput=alter;
 $("acromion").onclick=async()=>{const ref=await (await fetch("/scapula-example.json")).json();if(S.bone!=="scapula"||S.phase!=="simplify"||S.applied)return;
  S.point=ref.vertex;S.face=null;S.mode="feature";$("pick-mode").value="guided";$("reach").value=0;resetDraft();signal();};
 $("preview").onclick=()=>{if(!active()){S.mode="feature";signal();}preview();};$("compare").onclick=()=>{S.showOriginal=!S.showOriginal;showFeature();};
 $("apply").onclick=applyFeature;
 $("clear").onclick=()=>clear(false);$("undo").onclick=()=>clear(true);
 for(const [id,item,file] of [["patch-save","selection","selected-feature.obj"],["edit-save","edit-obj","feature-edit.obj"],["native-save","edit-ma","feature-edit.ma"]]){
  $(id).onclick=()=>download(item,S.applied??pick(),file);
 }
}
