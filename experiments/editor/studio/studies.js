import {$,S,api,names,sheetReport} from "./state.js";
const tools={
 fit:["Phase 5 primitive fits and controls","/studies/phase5-results.html","specimen"],
 pick:["Point selection and guarded removal","/feature-editor","case"],radius:["Medial reduction, radius and ridge editing","/mesh-editor","case"],
 branch:["Terminal branch removal","/terminal-trial","case"],extract:["Extraction comparison","/studies/phase1-report.html","specimen"],
 loft:["CGAL cross-sections and guided loft","/studies/phase1-report.html","specimen"],classify:["Dimensional classification","/studies/phase3-results.html","specimen"],
 simplify:["Seven simplifiers and the acromion comparison","/studies/structural-simplification.html","specimen"],
 sheet:["Phase 3.1 · Shape-preserving sheet simplification","/studies/phase3-1.html","specimen"],
 coords:["Historical coordinate and bend experiments","/studies/phase4-results.html","specimen"],transfer:["Phase 3 to Phase 4 results","/studies/phase4-transfer.html","specimen"],
 historical:["Unguided simplification benchmark","/studies/phase2-results.html","specimen"],pilot:["Guided-input pilot","/studies/guided-pilot.html","specimen"],
 trial:["Point and ridge marking trial","/guided-input/","specimen"]};
function openTool(){
 const key=$("study").value,[,path,param]=tools[key],url=new URL(key==="sheet"?sheetReport():path,location.origin);
 url.searchParams.set(param,S.bone);url.searchParams.set("method",$("method").value);if(key==="loft")url.hash="loft";
 $("tool-actions").hidden=!["radius","pick","branch"].includes(key);$("tool-note").textContent="";
 $("study-view").src=url.href;
}
export const toolKey=()=>"aflab.studio.tool.v1."+S.bone+"."+S.data.info.surface_sha256;
async function useTool(){
 const kind=$("study").value,name=S.bone;
 try{const doc=$("study-view").contentDocument;if(doc?.getElementById("case")?.value!==name)throw Error("Select "+names[name]+" in the tool first.");
  const ids=await api("bindings");if(name!==S.bone||kind!==$("study").value)return;
  const signature=ids[kind],history=JSON.parse(localStorage.getItem(signature)||"null");
  const recipe=kind==="pick"?history:kind==="radius"?history?.at(-1)?.recipe:history?.at(-1);
  if(recipe==null||(Array.isArray(recipe)&&!recipe.length))throw Error("Apply an edit in this tool first.");
  S.toolEdit={kind,signature,recipe};localStorage.setItem(toolKey(),JSON.stringify(S.toolEdit));
  $("drawer").close();document.dispatchEvent(new Event("lab-tool-edit"));
 }catch(e){$("tool-note").textContent=e.message;}
}
function choose(doc,id,value){
 const box=doc.getElementById(id);
 if(box&&[...box.options].some(o=>o.value===value)&&box.value!==value){box.value=value;box.dispatchEvent(new Event("change",{bubbles:true}));}
}
function attached(){
 const frame=$("study-view"),doc=frame.contentDocument;if(!doc)return;
 const path=new URL(frame.contentWindow.location.href).pathname;
 if(!path.startsWith("/studies/")&&!["/feature-editor","/terminal-trial","/mesh-editor"].includes(path))return;
 if(path.endsWith("phase1-report.html")){choose(doc,"specimen",S.bone);choose(doc,"loft-case",S.bone);}
 if(path.endsWith("phase3-results.html"))choose(doc,"specimen",S.bone);
 if(path.endsWith("structural-simplification.html"))doc.querySelector('a[href="phase3-1.html"]').href=sheetReport()+"?specimen="+S.bone;
 if(path.endsWith("phase4-transfer.html")){choose(doc,"arm",$("arm").value);choose(doc,"policy",$("policy").value);}
 doc.querySelectorAll('a[href="/"]').forEach(a=>{a.onclick=e=>{e.preventDefault();$("drawer").close();};});
}
export function bindStudies(){
 $("study").replaceChildren(...Object.entries(tools).map(([k,[title]])=>new Option(title,k)));
 $("study-view").onload=()=>{try{attached();}catch{/* A separately opened reference can be cross-origin. */}};
 $("library").onclick=()=>{$("study").value=({extract:"extract",classify:"classify",simplify:"pick",coordinates:"transfer",fit:"fit"})[S.phase];$("drawer").showModal();openTool();};
 $("study").onchange=openTool;$("close").onclick=()=>$("drawer").close();$("use-tool").onclick=useTool;
}
