function selectBone(){
 const name=$("bone").value,b=data.bones[name];
 const prior=$("ref").querySelector('[value="previous"]');
 prior.disabled=!b.meshes.previous;if(prior.disabled)$("ref").value="raw";
 $("focus-label").hidden=!b.sites;$("focus").value="";
 $("editor").hidden=!b.meshes.previous;
 $("editor").href="http://127.0.0.1:63372/?phase=simplify&mode=sheet&specimen="+name;
 yaw=0;pitch=0;refresh();
}
function setFocus(b){
 const site=b.sites?.[$("focus").value];
 focusPoints=site?site.bounds.flat():null;
 if(!site){$("sites").textContent="";return;}
 const before=site.path_before,after=site.path_after;
 $("sites").textContent=after?"On the spatially matched stroke, maximum distance to the old shoulder guide changes from "+
  percent(before.height)+" to "+percent(after.height)+". Excess length over a straight chord changes from "+
  percent(before.excess)+" to "+percent(after.excess)+" of the bone diagonal.":"No continuous stroke matched both shoulders within tolerance.";
}
function refresh(){
 const name=$("bone").value,b=data.bones[name],r=b.scores,q=r.attempts.at(-1),ref=$("ref").value;
 base=shape(name,ref);current=shape(name,"current");setFocus(b);
 $("before").textContent=$("ref").selectedOptions[0].textContent+" · "+pretty(base.f.length/3)+" faces";
 $("after").textContent="Current · "+pretty(r.triangles)+" faces · "+r.controls+" curve handles";
 $("quality").textContent="Maximum sampled position error "+percent(q.position)+" · radius error "+percent(q.radius)+
  " · "+r.crossings+" triangle crossings · Betti numbers ("+r.abstract_betti.join(", ")+").";
 $("coverage").textContent=r.views?"Original sheet footprint missing in broad, side and end views: "+r.views.map(v=>percent(v.missing)).join(" / ")+".":"";
 $("legend").textContent=$("view").value==="overlay"?"Orange shows lost footprint, blue shows added footprint, and green shows overlap.":"Orange lines are open rims. Teal lines are junctions between sheets.";
 schedule();
}
function resetView(){yaw=0;pitch=0;$("focus").value="";refresh();}
const requested=new URLSearchParams(location.search).get("specimen");
if(Object.hasOwn(data.bones,requested))$("bone").value=requested;
$("bone").onchange=selectBone;$("ref").onchange=$("view").onchange=$("focus").onchange=refresh;
$("reset").onclick=resetView;for(const id of ["original","candidate"])orbit($(id));
window.addEventListener("resize",schedule);selectBone();
