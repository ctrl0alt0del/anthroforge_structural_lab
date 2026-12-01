"use strict";
const loftSettings = () => el("loft-density").value+"x"+el("loft-count").value;
const loftVariant = name => D.loft.cases[name].variants.find(v => v.configuration === loftSettings());
const pairCount = variant => variant.self_intersecting_pairs.reduce((sum, n) => sum+n, 0);

function loftPanel(name, title, imageKey) {
    const fig = document.createElement("figure");
    const box = document.createElement("div");
    box.className = "stage-image";
    const img = new Image();
    img.alt = cases[name]+", "+title.toLowerCase()+", "+el("loft-view").value+" view";
    img.src = imageFor(imageKey);
    const caption = document.createElement("figcaption");
    caption.textContent = title;
    box.append(img);
    fig.append(box, caption);
    return fig;
}

function loftTableRow(name) {
    const variant = loftVariant(name);
    const measured = last(variant);
    const medial = last(record(name === "scapula" ? "sensitivity" : "official", "mattopo", name));
    const radii = last(record("official", "cgal", name));
    const row = document.createElement("tr");
    for (const value of [cases[name], percent(radii.iou), percent(measured.iou), percent(medial.iou),
                         format(measured.p95, 4), percent(measured.chord_relative_error_p95), pairCount(variant)]) {
        row.insertCell().textContent = value;
    }
    return row;
}

function loftStats(variant) {
    const fine = last(variant);
    const values = [[variant.rings, "measured profiles"], [percent(fine.iou), "volume overlap"],
                    [format(fine.p95, 4), "surface P95 / diagonal"], [pairCount(variant), "intersecting triangle pairs"]];
    el("loft-stats").replaceChildren(...values.map(([v, label]) => {
        const wrap = document.createElement("div");
        const num = document.createElement("strong"), name = document.createElement("small");
        num.textContent = v;
        name.textContent = label;
        wrap.append(num, name);
        return wrap;
    }));
}

function loftChecks(variant) {
    const counts = variant.measurements.map(m => m.solid_voxel_betti.join("/")).join(" and ");
    const target = last(variant).reference_voxel_betti.join("/");
    return `The component/tunnel/cavity counts are ${counts} at resolutions 144 and 216. The fine-grid reference has ${target}. `+
        `${variant.multiple_loops} stations met multiple closed outlines. At ${variant.center_outside} the guide was outside the selected outline. `+
        `${variant.missing} cuts lacked a closed profile.`;
}

function showLoft() {
    const name = el("loft-case").value, view = el("loft-view").value;
    const variant = loftVariant(name), prefix = "loft-"+name+"-"+loftSettings();
    el("loft-panels").replaceChildren(loftPanel(name,"Input surface", name+"-source-"+view),
        loftPanel(name,"CGAL guide and measured profiles",prefix+"-rings-"+view),
        loftPanel(name,"Reconstructed volume",prefix+"-solid-"+view));
    loftStats(variant);
    el("loft-validity").textContent = loftChecks(variant);
    const download = el("loft-download");
    download.href = D.loft.cases[name].download;
    download.download = name+"-cgal-loft-profiles.zip";
    document.querySelector("#loft-comparison tbody").replaceChildren(...Object.keys(cases).map(loftTableRow));
}

function drawRibProfile(item, original) {
    const xs = original.controls.map(p => Math.abs(p[0])), ys = original.controls.map(p => Math.abs(p[1]));
    const zoom = Math.min(87 / Math.max(...xs), 45 / Math.max(...ys));
    const coords = row => row.controls.map(([x,y]) => [x*zoom, -y*zoom]);
    const path = row => "M"+coords(row).map(p => p.join(",")).join(" L")+" Z";
    el("loft-original").setAttribute("d", path(original));
    el("loft-edited").setAttribute("d", path(item));
    el("loft-control-points").replaceChildren(...coords(item).map(([x,y]) => {
        const dot = document.createElementNS("http://www.w3.org/2000/svg", "circle");
        dot.setAttribute("cx", x); dot.setAttribute("cy", y); dot.setAttribute("r", 1.3);
        return dot;
    }));
}

function showRibEdit() {
    const item = D.loft.edit[Number(el("loft-scale").value)], original = D.loft.edit[1];
    drawRibProfile(item, original);
    const delta = (item.volume/original.volume-1)*100;
    el("loft-scale-value").value = item.scale+"×";
    el("loft-scale").setAttribute("aria-valuetext", item.scale+" times the measured width and height");
    el("loft-edit-readout").textContent = `32 control points · whole-rib occupied volume ${delta >= 0 ? "+" : ""}${delta.toFixed(2)}% relative to the original loft.`;
}

fillSelect("loft-case", Object.entries(cases));
el("loft-case").value = "rib";
for (const id of ["loft-case","loft-density","loft-count","loft-view"]) el(id).addEventListener("change", showLoft);
el("loft-scale").addEventListener("input", showRibEdit);
showLoft();
showRibEdit();
