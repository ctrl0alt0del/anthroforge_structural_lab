import {$,S,api,note,stats,num,pct,kinds,sweep,sheetReport} from "./state.js";
import * as v from "./scene.js";
const dimensions=[["0D · compact",v.colors[0]],["1D · curve",v.colors[1]],["2D · sheet",v.colors[2]]];
export function classification(){
 const field=$("field").value,n=S.data.info;
 v.source(field);if($("boundaries").checked)v.borders();v.legend(field==="dimension"||field==="initial"?dimensions:[["Candidate patch edge","#123e35"]]);
 stats({"Source faces":num(n.faces),"CGAL patches":n.segments,"Final regions":S.data.regions.length,"Structural input":n.extractor==="cgal"?"CGAL":"MATTopo"});
 $("view-state").textContent="Original surface · "+$("field").selectedOptions[0].textContent;
 inspect();note("Click a surface point to inspect it or carry it into a feature edit.");
}
export function inspect(){
 const f=S.face,d=S.data.fields;$("to-feature").disabled=S.point===null;
 v.mark(S.point);
 $("face-info").textContent=f===null?"No surface point selected.":`Patch ${d.segments[f]} · region ${d.region[f]} · ${d.dimension[f]}D ${kinds[d.dimension[f]].toLowerCase()} · initial E17 ${d.initial[f]}D`;
}
export async function extraction(ticket){
 const route=$("route").value,p=await api("extract",{route});if(ticket!==S.revision)return;
 if($("skin").checked)v.source(null,null,.13);v.guide(p);v.legend([["Medial geometry","#72bcac"],["Guide sites","#f1bf69"]]);
 const actual=route==="routed"?S.data.info.extractor:route,method=actual==="cgal"?"CGAL graph":"MATTopo medial mesh";
 $("route-note").textContent="The final classification and published sweeps use "+(S.data.info.extractor==="cgal"?"the CGAL graph.":"the MATTopo medial mesh.");
 $("view-state").textContent=method;stats({"Centres":num(p.centres),"Free edges":num(p.links),"Sheet triangles":num(p.triangles)});
 note("Showing the archived extraction in the original bone coordinate system.");
}
export async function simplification(ticket){
 $("sheet-report").hidden=S.data.info.extractor!=="mattopo";
 $("sheet-report").href=sheetReport()+"?specimen="+S.bone;
 const params=sweep(),solid=$("representation").value==="solid";
 const p=await api("model",{...params,solid});if(ticket!==S.revision)return;
 const r=S.data.settings.find(r=>r.arm===params.arm&&r.method===params.method&&r.setting===params.setting);
 if(solid)v.body(p);else{v.source(null,null,.12);v.guide(p);}
 v.legend([[solid?"Represented solid":"Reduced medial structure",solid?"#d6c7a5":"#67bbae"]]);
 $("view-state").textContent=params.method+" · "+$("setting").selectedOptions[0].textContent;
 stats({"Centres":num(r.centres),"Sheet triangles":num(r.triangles),"Volume IoU":pct(r.iou),"Medial crossings":num(r.crossings)});
 note("The displayed model and its Phase 4 measurements use the same archived geometry.");
}
