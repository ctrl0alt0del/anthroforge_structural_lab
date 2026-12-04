export const $=id=>document.getElementById(id);
export const names={scapula:"Right scapula",pelvis:"Right hip bone",rib:"Rib",femur:"Right femur"};
export const phases={extract:"Structural extraction",classify:"Dimensional classification",simplify:"Structural simplification",coordinates:"Intrinsic coordinates",fit:"Primitive fitting"};
export const kinds=["Compact","Curve","Sheet"];
export const S={bone:"scapula",phase:"classify",mode:"feature",data:null,point:null,face:null,patch:null,preview:null,applied:null,coord:null,revision:0};
export const sheetReport=()=>S.data?.sheet_report || "/studies/current-sheet.html";
export const pct=n=>(Number(n)*100).toFixed(2)+"%";
export const num=n=>n==null?"—":Number(n).toLocaleString();
export const packed=(s,T)=>new T(Uint8Array.from(atob(s),v=>v.charCodeAt(0)).buffer);
export const sweep=()=>({arm:$("arm").value,method:$("method").value,setting:$("setting").value});
export const pick=()=>({vertex:S.point,mode:$("pick-mode").value,reach:+$("reach").value,scale:+$("scale").value});
export const note=(s,bad=false)=>{$("status").textContent=s;$("status").classList.toggle("error",bad);};
export function stats(values){
 $("metrics").replaceChildren(...Object.entries(values).map(([k,v])=>{
  const d=document.createElement("div"),key=document.createElement("small"),val=document.createElement("strong");
  key.textContent=k;val.textContent=v;d.append(key,val);return d;
 }));
}
export async function api(action,params={},binary=false){
 const response=await fetch("/api/lab/"+action,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({case:S.bone,...params})});
 if(!response.ok)throw Error(await response.text());
 return binary?response.blob():response.json();
}
export function saveBlob(blob,name){
 const a=document.createElement("a"),url=URL.createObjectURL(blob);
 a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1200);
}
export async function download(item,feature,suffix){
 const bone=S.bone;
 try{saveBlob(await api("download",{item,feature,...sweep()},true),bone+"-"+suffix);}
 catch(e){note(e.message,true);}
}
export function signal(){document.dispatchEvent(new Event("lab-render"));}
export function settings(preferred){
 const a=$("setting"),old=preferred??null;
 const list=S.data.settings.filter(r=>r.arm===$("arm").value&&r.method===$("method").value);
 a.replaceChildren(...list.map(r=>new Option(settingName(r),r.setting)));
 a.value=list.some(r=>r.setting===old)?old:list.find(r=>r.primary==="True").setting;
}
function settingName(r){
 if(r.method==="E07")return 100*r.setting+"% length cutoff";
 if(r.method==="E10")return r.setting.replace("-"," grid · scale ");
 return 100*r.setting+"% of centres retained";
}
