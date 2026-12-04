import {$,S,names,phases,saveBlob,note} from "./state.js";
import {cameraState,restoreCamera} from "./scene.js";
import {coordinateState,restoreCoordinates} from "./phase4.js";
import {fitState,validateFitState} from "./fits.js";
const fields=["field","route","method","arm","setting","pick-mode","reach","scale","coord-input","coord-region","policy","solver"];
export function savedWorkspace(){
 return {format:"anthroforge-structural-lab",version:2,specimen:S.bone,source:S.data.info.surface_sha256,
  phase:S.phase,mode:S.mode,sheetTolerance:Number($("sheet-tolerance").value)/100,controls:Object.fromEntries(fields.map(id=>[id,$(id).value])),
  boundaries:$("boundaries").checked,skin:$("skin").checked,point:S.point,face:S.face,
  applied:S.applied,tool:S.toolEdit,camera:cameraState(),coordinates:coordinateState(),primitive:fitState()};
}
function readProject(file){
 return file.text().then(text=>{
  const p=JSON.parse(text);
  if(p.format!=="anthroforge-structural-lab"||![1,2].includes(p.version)||!Object.hasOwn(names,p.specimen)||!Object.hasOwn(phases,p.phase))throw Error("Unsupported Structural Lab workspace.");
  if(p.version===1&&p.mode==="sweep")p.mode=["pelvis","scapula"].includes(p.specimen)?(p.controls?.representation==="solid"?"restored":"sheet"):"feature";
  if(!p.controls||!["feature","restored","sheet"].includes(p.mode)||typeof p.source!=="string")throw Error("Incomplete Structural Lab workspace.");
  return p;
 });
}
export function setControl(id,value){
 const el=$(id);
 if(el.tagName==="SELECT"&&![...el.options].some(o=>o.value===value))throw Error("Unsupported workspace value for "+id+".");
 if(el.type==="range"&&(!Number.isFinite(+value)||+value<+el.min||+value>+el.max))throw Error("Invalid workspace value for "+id+".");
 el.value=value;
}
function validateSource(p,data){
 if((p.mode!=="feature"||p.controls["coord-input"]==="sheet")&&data.info.extractor!=="mattopo")throw Error("This specimen uses the graph route.");
 const level=Number(p.sheetTolerance??.05)*200;
 if(Math.abs(level-Math.round(level))>1e-8||!Number.isFinite(level)||level<0||level>15)throw Error("Invalid saved sheet tolerance.");
 if(p.source!==data.info.surface_sha256)throw Error("The workspace references a different source geometry.");
 for(const [id,max] of [[p.face,data.info.faces],[p.point,data.xyz.length/3]]){
  if(id!==null&&(!Number.isInteger(id)||id<0||id>=max))throw Error("Invalid saved source selection.");
 }
}
export function validateSelection(p,data){
 validateSource(p,data);
 validateFitState(p.primitive,data);
 const c=p.controls;
 if(!data.settings.some(r=>r.arm===c.arm&&r.method===c.method&&r.setting===c.setting))throw Error("Unknown saved simplification.");
 if(!data.regions.some(r=>String(r.id)===c["coord-region"]))throw Error("Unknown saved dimensional region.");
 for(const id of fields.filter(k=>!["coord-region","setting"].includes(k))){
  const el=$(id),value=c[id];
  if(el.tagName==="SELECT"&&![...el.options].some(o=>o.value===value))throw Error("Invalid saved "+id+".");
  if(el.type==="range"&&(!Number.isFinite(+value)||+value<+el.min||+value>+el.max))throw Error("Invalid saved "+id+".");
 }
}
export async function finishOpen(p){
 if(p.phase==="coordinates"&&p.coordinates?.built)await restoreCoordinates(p.coordinates);
 restoreCamera(p.camera);note("Workspace opened. Save workspace to keep further changes in a file.");
}
export function bindProject(open){
 $("save-project").onclick=()=>{if(S.data)saveBlob(new Blob([JSON.stringify(savedWorkspace(),null,2)],{type:"application/json"}),S.bone+"-workspace.json");};
 $("open-project").onclick=()=>$("project-file").click();
 $("project-file").onchange=async e=>{const [file]=e.target.files;e.target.value="";if(!file)return;
  try{if(file.size>1024*1024)throw Error("The workspace file exceeds 1 MB.");await open(await readProject(file));}
  catch(error){note(error.message,true);}};
}
