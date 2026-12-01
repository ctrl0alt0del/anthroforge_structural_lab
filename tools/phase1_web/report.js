"use strict";
const D = JSON.parse(document.getElementById("data").textContent);
const el = id => document.getElementById(id);
const cases = {pelvis:"Right hip bone",scapula:"Scapula",femur:"Femur",rib:"Rib",curved_tube:"Curved tube",bent_plate:"Bent plate",branch:"Branch",ring:"Ring"};
const methodNames = {mattopo:"MATTopo","mattopo-raw":"MATTopo · raw",matfp:"MATFP","matfp-raw":"MATFP · raw",cgal:"CGAL graph",qmat:"Q-MAT",voronoi:"Sampled Voronoi",cmcf:"cMCF graph"};
const groupNames = {official:"Upstream",baseline:"Historical baseline",sampling:"Site controls",remesh:"Remeshed inputs",repeat:"Ring replay",sensitivity:"Scapula sensitivity"};
const exhibit = [["official","mattopo","MATTopo · thinned"],["official","mattopo-raw","MATTopo · raw"],["sensitivity","mattopo","MATTopo · alternative thinned"],["sensitivity","mattopo-raw","MATTopo · alternative raw"],["official","cgal","CGAL · final graph"],["official","qmat","Q-MAT · simplified"],["official","matfp","MATFP · thinned"],["official","matfp-raw","MATFP · raw"],["baseline","voronoi","Interior sampled Voronoi"],["baseline","cmcf","cMCF · final graph"]];
const comparison = ["mattopo","qmat","voronoi","cgal","matfp","cmcf"];
const state = {specimen:"pelvis", selection:"official:mattopo", view:"broad", hero:"medial"};
const rows = [...D.records,...D.failures.map(r => ({...r,path:"benchmarks/phase1-comparison/failures.json"}))];
const groupOf = m => ["cmcf","voronoi"].includes(m) ? "baseline" : "official";
const last = r => r?.measurements?.at(-1);
const format = (v,n) => Number.isFinite(v) ? v.toFixed(n) : "—";
const percent = (v,n=1) => Number.isFinite(v) ? (v*100).toFixed(n)+"%" : "—";
const label = k => methodNames[k] || k.replace(/-/g," ");
const link = path => D.source+path;
const record = (g,m,s) => rows.find(r => r.group===g && r.method===m && r.specimen===s);
const meta = (g,m,s) => D.summary.find(r => r.group===g && r.method===m && r.specimen===s);
const wanted = name => [1,Number(["pelvis","ring"].includes(name)),0];
const matches = (a,b) => JSON.stringify(a)===JSON.stringify(b);
function imageFor(key) {
    const image=D.media[key];
    if(!image) return "";
    return image.startsWith("images/") ? image : "data:image/webp;base64,"+image;
}
const option = (value,text) => new Option(text,value);
const fillSelect = (id,items) => el(id).replaceChildren(...items.map(([v,t]) => option(v,t)));

function hero() {
    const isMesh = state.hero==="medial";
    el("hero-img").src = imageFor(isMesh ? "official-mattopo-pelvis-medial-broad" : "pelvis-source-broad");
    el("hero-img").alt = isMesh ? "Thinned MATTopo sheets across the right hip bone, with an open obturator foramen" : "Reference surface of the right hip bone in the same view";
    el("hero-label").textContent = isMesh ? "Thinned MATTopo" : "Input surface";
    el("hero-switch").textContent = isMesh ? "Show input surface" : "Show medial mesh";
}

function available() {
    return exhibit.filter(([g,m]) => record(g,m,state.specimen));
}

function chooseCase(name, selection) {
    state.specimen=name;
    const items=available().map(([g,m,title]) => [g+":"+m,title]);
    state.selection=items.some(([v])=>v===selection) ? selection : items[0][0];
    fillSelect("method",items);
    el("specimen").value=name;
    el("method").value=state.selection;
    atlas();
}

function panel(caption,key,why) {
    const figure=document.createElement("figure");
    const box=document.createElement("div");
    const src=imageFor(key);
    box.className="stage-image";
    if(src){const img=new Image(); img.src=src; img.alt=cases[state.specimen]+", "+caption.toLowerCase()+", "+state.view+" view"; box.append(img);}
    else{const note=document.createElement("p");note.className="missing";note.textContent=why;box.append(note);}
    const title=document.createElement("figcaption");
    title.textContent=caption;
    figure.append(box,title);
    return figure;
}

function gallery(row) {
    const key=row.group+"-"+row.method+"-"+row.specimen;
    const rejected=last(row)?.status?.startsWith("domain_exceeds");
    const why = !row.measurements ? "Primary thinning ended before export." : rejected ? "Reconstruction domain exceeded the grid limit." : "No occupied voxels on this grid.";
    el("atlas-gallery").replaceChildren(panel("Input surface",row.specimen+"-source-"+state.view),
        panel("Medial complex",key+"-medial-"+state.view,why),panel("Reconstructed solid",key+"-solid-"+state.view,why));
}

function statistic(value,title) {
    const box=document.createElement("div");
    const number=document.createElement("strong");
    const caption=document.createElement("small");
    number.textContent=value;
    caption.textContent=title;
    box.append(number,caption);
    return box;
}

function insight(r) {
    if(!r.measurements) return "The primary scapula run reached raw export and stopped during thinning. Select the raw mesh or alternative thinned mesh above to inspect the recovered geometry.";
    if(last(r).status) return "One Q-MAT branch centre lay roughly 1.43 million input diagonals away. The medial panel uses the input frame. The full reconstruction exceeded the evaluator’s domain limit.";
    const components=r.topology.betti_z2[0];
    if(r.group==="sensitivity") return "This is the separate 190,123-tetrahedron run on the identical scapular boundary. Its processed result retains one component and meets the fine surface gate.";
    if(r.method.endsWith("-raw")) return "This is the pre-thinning export. Closed triangle shells around filled tetrahedra can increase the 2-complex cycle count. The blue panel uses the recorded radii to evaluate the represented solid.";
    const relation=matches(r.topology.betti_z2,wanted(r.specimen)) ? "matches" : "differs from";
    return "The medial mesh has "+components+" component"+(components===1?"":"s")+" and "+r.topology.betti_z2[1]+" independent loop(s). Its topology "+relation+" the specimen target. The medium surface P95 limit is "+format(D.gates[r.specimen].medium_surface_p95_normalized,4)+" input diagonals.";
}

function atlas() {
    const [g,m]=state.selection.split(":");
    const row=record(g,m,state.specimen), value=last(row);
    gallery(row);
    el("atlas-stats").replaceChildren(statistic(percent(value?.iou),"Volume overlap (IoU)"),statistic(format(value?.p95,4),"Surface error · P95"),
        statistic(percent(value?.chord_relative_error_p95),"Local chord error · P95"),statistic(row.topology?.vertices.toLocaleString()||"—","Medial vertices"));
    el("atlas-note").textContent=insight(row);
    el("atlas-source").href=link(row.path);
    for(const id of ["broad","oblique"]) el(id).setAttribute("aria-pressed",String(id===state.view));
}

function outcome(row) {
    if(!row || row.status==="thinning_failed_after_raw_export" || row.status?.startsWith("domain_exceeds")) return "na";
    return row.topology_ok==="True" && row.medium_ok==="True" ? "pass" : "miss";
}

function median(values) {
    const numbers=values.slice().sort((a,b)=>a-b);
    const mid=Math.floor(numbers.length/2);
    return numbers.length%2 ? numbers[mid] : (numbers[mid-1]+numbers[mid])/2;
}

function rankValue(m,metric) {
    const subset=D.summary.filter(r=>r.group===groupOf(m)&&r.method===m);
    if(metric==="iou") return median(subset.filter(r=>r.iou!=="").map(r=>Number(r.iou)));
    if(metric==="both") return subset.filter(r=>outcome(r)==="pass").length;
    return subset.filter(r=>r[metric==="surface"?"medium_ok":"topology_ok"]==="True").length;
}

function ranking() {
    const metric=el("rank-by").value, isIoU=metric==="iou";
    const values=comparison.map(m=>[m,rankValue(m,metric)]).sort((a,b)=>b[1]-a[1]);
    el("ranking").innerHTML=values.map(([m,v])=>'<div class="rank-line"><span>'+label(m)+'</span><div class="track"><i style="width:'+100*v/(isIoU?1:8)+'%"></i></div><b>'+(isIoU?percent(v):v+" / 8")+'</b></div>').join("");
    el("rank-foot").textContent=isIoU?"Median across available volume measurements. MATTopo and Q-MAT each have seven measurable primary reconstructions.":"Counts use all eight primary specimens. Failed and missing results remain in the denominator.";
}

function inspect(name, selection) {
    chooseCase(name,selection);
    document.getElementById("atlas").scrollIntoView();
    el("method").focus({preventScroll:true});
}

function matrixCell(m,s) {
    const result=outcome(meta(groupOf(m),m,s)), text={pass:"Pass",miss:"Miss",na:"—"}[result];
    const cell=document.createElement("td"), button=document.createElement("button");
    button.textContent=text;
    button.className=result;
    button.setAttribute("aria-label",label(m)+", "+cases[s]+": "+(result==="na"?"unavailable":text)+". Inspect geometry.");
    button.onclick=()=>inspect(s,groupOf(m)+":"+m);
    cell.append(button);
    return cell;
}

function matrix() {
    const table=el("matrix"), names=Object.keys(cases);
    table.createTHead().innerHTML="<tr><th>Method</th>"+names.map(s=>"<th>"+cases[s]+"</th>").join("")+"</tr>";
    const body=table.createTBody();
    for(const m of comparison){
        const tr=body.insertRow(), name=document.createElement("th");
        name.scope="row";name.textContent=label(m);tr.append(name,...names.map(s=>matrixCell(m,s)));
    }
}

function sampling() {
    const values=["area-1024","area-2048","face-1024","face-2048"].map(m=>{
        const group=D.summary.filter(r=>r.group==="sampling"&&r.method===m);
        const policy=m.startsWith("area")?"Area-weighted":"Equal face";
        return "<tr><td>"+policy+"</td><td>"+Number(m.split("-")[1]).toLocaleString()+"</td><td>"+percent(median(group.map(r=>Number(r.iou))))+"</td><td>"+group.filter(r=>r.topology_ok==="True").length+"/8</td></tr>";
    });
    el("sampling").innerHTML="<table><thead><tr><th>Sampling</th><th>Sites</th><th>IoU</th><th>Topology</th></tr></thead><tbody>"+values.join("")+"</tbody></table>";
}

function stage() {
    const list=D.stages[el("stage-case").value], n=Number(el("step").value);
    const s=list[n-1];
    el("step-number").textContent=n+" / "+list.length;
    const fields=[["Retained extent ≥80%",s.extent],["Thin-pair separation ≤20%",s.thin_chord_ratio],["Outside midpoints ≤5%",s.midpoint_outside]];
    el("stage-stats").innerHTML=fields.map(([title,v])=>"<div><span>"+title+"</span><b>"+percent(v)+"</b></div>").join("");
    el("stage-status").textContent=s.passes?"This stage meets all three checks.":"This stage falls outside at least one limit.";
}

function changeStageCase() {
    el("step").max=D.stages[el("stage-case").value].length;
    el("step").value=1;
    stage();
}

function filtered() {
    const g=el("group").value,s=el("filter-case").value;
    return rows.filter(r=>(g==="all"||g===r.group)&&(s==="all"||s===r.specimen));
}

function evidence() {
    const list=filtered();
    el("record-count").textContent=list.length+" of "+rows.length+" entries";
    el("rows").innerHTML=list.map(r=>"<tr><td>"+groupNames[r.group]+"</td><td>"+cases[r.specimen]+"</td><td>"+label(r.method)+"</td><td>"+percent(last(r)?.iou)+"</td><td>"+format(last(r)?.p95,4)+"</td><td>"+(r.topology?.betti_z2.join(", ")||"—")+'</td><td><a href="'+link(r.path)+'">'+(r.measurements?"JSON":"Failure log record")+"</a></td></tr>").join("");
}

function download() {
    const headings=["group","specimen","method","status","iou","surface_p95","chord_error_p95","medial_betti","source"];
    const fields=filtered().map(r=>[r.group,r.specimen,r.method,last(r)?.status||r.status||"measured",last(r)?.iou,last(r)?.p95,last(r)?.chord_relative_error_p95,r.topology?.betti_z2.join(" "),link(r.path)]);
    const csv=[headings,...fields].map(row=>row.map(v=>'"'+String(v??"").replaceAll('"','""')+'"').join(",")).join("\r\n");
    const a=document.createElement("a"), url=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));
    a.href=url;a.download="anthroforge-phase1-"+el("group").value+"-"+el("filter-case").value+".csv";a.click();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
}

function choices() {
    fillSelect("specimen",Object.entries(cases));fillSelect("stage-case",Object.entries(cases));
    fillSelect("group",[["all","All run groups"],...Object.entries(groupNames)]);
    fillSelect("filter-case",[["all","All specimens"],...Object.entries(cases)]);
    document.querySelectorAll("[data-file]").forEach(a=>a.href=link(a.dataset.file));
    document.querySelectorAll("[data-view]").forEach(b=>b.onclick=()=>inspect("scapula",b.dataset.view));
}

function bind() {
    el("hero-switch").onclick=()=>{state.hero=state.hero==="medial"?"source":"medial";hero();};
    el("specimen").onchange=e=>chooseCase(e.target.value,state.selection);
    el("method").onchange=e=>{state.selection=e.target.value;atlas();};
    for(const id of ["broad","oblique"]) el(id).onclick=()=>{state.view=id;atlas();};
    el("rank-by").onchange=ranking;el("stage-case").onchange=changeStageCase;el("step").oninput=stage;
    el("group").onchange=evidence;el("filter-case").onchange=evidence;el("export").onclick=download;
}

choices();bind();hero();chooseCase(state.specimen,state.selection);ranking();matrix();sampling();changeStageCase();evidence();
