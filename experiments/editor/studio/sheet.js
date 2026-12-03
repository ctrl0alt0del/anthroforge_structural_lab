import {$,S,api,note,pct,saveBlob,sheetReport,stats} from "./state.js";
import * as v from "./scene.js";

const tolerance=()=>Number($("sheet-tolerance").value);
export function sheetControls(){
 const available=S.data?.info.extractor==="mattopo";
 if(S.data&&!available&&S.mode==="sheet")S.mode="feature";
 $("sheet-mode").hidden=!available;
 $("current-sheet-controls").hidden=S.mode!=="sheet";
 $("sheet-comparison").href=sheetReport()+"?specimen="+S.bone;
}
export async function currentSheet(ticket){
 note("Fitting the extracted sheet at "+pct(tolerance())+" tolerance…");
 const model=await api("sheet",{tolerance:tolerance()});
 if(ticket!==S.revision)return;
 v.source(null,null,.12);v.guide(model);v.legend([["Simplified sheet","#67bbae"]]);
 $("view-state").textContent="MATTopo sheet · "+pct(tolerance())+" tolerance";
 stats({"Sheet triangles":model.triangles,"Curve handles":model.controls,
  "Position error":pct(model.quality.position),"Radius error":pct(model.quality.radius)});
 note("Errors are measured against the original extraction in both directions.");
}
export async function saveSheet(){
 const bone=S.bone,level=tolerance();
 try{const blob=await api("download",{item:"sheet",tolerance:level},true);
  saveBlob(blob,bone+"-sheet-"+level+".zip");
 }catch(e){note(e.message,true);}
}
