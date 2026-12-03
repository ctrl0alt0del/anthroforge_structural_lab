import {$,S,api,note,pct,saveBlob,signal,stats} from "./state.js";
import * as v from "./scene.js";
import {controls} from "./feature.js";
import {resetCoords} from "./phase4.js";

export const tolerance=()=>Number($("sheet-tolerance").value)/100;
const parameters=()=>({tolerance:tolerance(),feature:S.applied});
function label(){
 const level=Number($("sheet-tolerance").value);
 $("sheet-level").textContent=level?level+"% tolerance":"Full · original detail";
 $("sheet-tolerance").setAttribute("aria-valuetext",level?level+" percent of bone diagonal":"Full resolution");
}
function description(model,solid){
 if(model.input_kind==="relief radius transfer")return "Surface relief is approximated by shrinking medial radii at the existing centres.";
 return solid?"Surface reconstructed from the selected sheet and its interpolated medial radii.":"Choose Restored mesh to inspect the surface implied by this sheet.";
}
export function sheetControls(){
 const available=S.data?.info.extractor==="mattopo";
 if(S.data&&!available)S.mode="feature";
 $("sheet-views").hidden=!available;label();
 document.querySelectorAll("[data-mode]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.mode===S.mode)));
 if(S.data&&S.phase==="simplify")controls();
}
export function bindSheet(){
 $("sheet-tolerance").oninput=label;
 $("sheet-tolerance").onchange=()=>{if(S.mode==="feature")S.mode="sheet";resetCoords();signal();};
 $("save-sheet").onclick=saveSheet;
}
export async function currentSheet(ticket){
 const solid=S.mode==="restored",args=parameters(),title=solid?"Restored mesh":"Medial sheet";
 note(solid?"Restoring the surface from the selected sheet and radii…":"Loading the selected sheet…");
 const model=await api("sheet",{...args,solid});
 if(ticket!==S.revision)return;
 v.clear();
 if(solid)v.body(model.geometry);else{v.source(null,null,.10);v.guide(model);}
 v.legend([[title,solid?"#d6c7a5":"#67bbae"]]);
 const source=model.input_kind==="relief radius transfer"?" · relief-adjusted radii":args.feature?" · feature removed":"";
 $("view-state").textContent=title+" · "+(args.tolerance?pct(args.tolerance)+" tolerance":"full resolution")+source;
 stats({"Sheet faces":model.triangles,...(solid?{"Restored faces":model.surface_faces}:model.controls!==null?{"Curve handles":model.controls}:{}),
  "Position error":pct(model.quality.position),"Radius error":pct(model.quality.radius)});
 note(description(model,solid));
}
async function saveSheet(){
 const bone=S.bone,args=parameters();
 try{const blob=await api("download",{item:"sheet",...args},true);saveBlob(blob,bone+"-sheet-"+args.tolerance+".zip");}
 catch(e){note(e.message,true);}
}
