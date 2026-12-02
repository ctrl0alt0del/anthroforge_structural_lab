const dimensions = ["0D · Point", "1D · Curve", "2D · Sheet"];
const meanings = ["A compact volume organized around one centre.", "A sweep whose cross-sections follow a path.", "A plate with thickness extending over a surface."];
const inspectors = new Map();
const decoded = new WeakMap();

function pixelMap(view) {
  if (decoded.has(view)) return decoded.get(view);
  const bytes = Uint8Array.from(atob(view.runs), char => char.charCodeAt(0));
  const pairs = new DataView(bytes.buffer);
  const pixels = new Uint32Array(view.width * view.height);
  let start = 0;
  for (let i = 0; i < bytes.length; i += 8) {
    const end = pairs.getUint32(i, true);
    pixels.fill(pairs.getUint32(i + 4, true), start, end);
    start = end;
  }
  decoded.set(view, pixels);
  return pixels;
}

function orderedRegions(regions) {
  return regions.map((_, i) => i).sort((a, b) => regions[b].area - regions[a].area || a - b);
}

function regionMenu(select, regions, view) {
  const sorted = orderedRegions(regions);
  const options = sorted.map(i => {
    const r = regions[i], hidden = view.anchors[i] ? "" : " · hidden in this view";
    return new Option((dimensions[r.dimension] || "Unresolved") + " · region " + i + " · " + pct(r.area) + hidden, i);
  });
  select.replaceChildren(...options);
  return sorted.find(i => view.anchors[i]) ?? sorted[0];
}

function borderPixel(pixels, i, width) {
  const value = pixels[i];
  return value !== pixels[i-1] || value !== pixels[i+1] ||
         value !== pixels[i-width] || value !== pixels[i+width];
}

function outline(ctx, state, id) {
  const {width, height} = state.view;
  const image = ctx.createImageData(width, height);
  const rgba = new Uint32Array(image.data.buffer);
  const edge = new Uint32Array(Uint8Array.from([21, 47, 43, 255]).buffer)[0];
  const fade = new Uint32Array(Uint8Array.from([248, 248, 242, 151]).buffer)[0];
  state.pixels.forEach((value, i) => {
    if (value && value !== id + 1) rgba[i] = fade;
    if (value === id + 1 && borderPixel(state.pixels, i, width)) rgba[i] = edge;
  });
  ctx.putImageData(image, 0, 0);
}

function tagLeader(ctx, x, y, endX, endY) {
  ctx.strokeStyle = "#173e36";
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(x, y);
  ctx.lineTo(endX, endY);
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(x, y, 4, 0, 2 * Math.PI);
  ctx.fillStyle = "white";
  ctx.fill();
  ctx.stroke();
}

function drawTag(ctx, [x, y], title) {
  ctx.font = "bold 19px Arial";
  const w = ctx.measureText(title).width + 18, h = 30;
  const left = Math.min(Math.max(4, x + 14), ctx.canvas.width - w - 4);
  const top = y > h + 16 ? y - h - 8 : Math.min(y + 8, ctx.canvas.height - h - 4);
  tagLeader(ctx, x, y, left + w / 2, top + h / 2);
  ctx.fillStyle = "#173e36";
  ctx.fillRect(left, top, w, h);
  ctx.fillStyle = "white";
  ctx.fillText(title, left + 9, top + 21);
}

function describeRegion(side, state, id, point) {
  const region = state.regions[id], title = dimensions[region.dimension] || "Unresolved";
  const mask = state.data.zones.find(z => z.method === "E19" && z.zone === "whole");
  const expected = mask ? " The benchmark expects " + ({compact:"0D", sweep:"1D", plate:"2D"})[mask.expected] + " on this specimen." : "";
  const guide = meanings[region.dimension] || "The method could not determine a guide dimension.";
  el("readout-" + side).textContent = title + ". " + guide + expected + (point ? "" : " This region is hidden in this view.");
  return title;
}

function showRegion(side, id, point) {
  const state = inspectors.get(side);
  state.id = id;
  const anchor = point ?? state.view.anchors[id];
  el("region-" + side).value = id;
  const title = describeRegion(side, state, id, anchor);
  const ctx = el("overlay-" + side).getContext("2d");
  if (anchor) {
    outline(ctx, state, id);
    drawTag(ctx, anchor, title);
  } else ctx.clearRect(0, 0, ctx.canvas.width, ctx.canvas.height);
}

function configureInspector(side, key, data, view) {
  const select = el("region-" + side), canvas = el("overlay-" + side);
  const old = inspectors.get(side);
  const state = {key, data, view, regions:data.regions[key], pixels:pixelMap(view)};
  inspectors.set(side, state);
  canvas.width = view.width;
  canvas.height = view.height;
  const initial = regionMenu(select, state.regions, view);
  showRegion(side, old?.key === key && old.data === data ? old.id : initial);
}

function inspectPanel(side, key, data) {
  const view = data.pick[key]?.[Number(el("camera").value)];
  el("inspect-" + side).hidden = !view;
  el("overlay-" + side).hidden = !view;
  if (view) configureInspector(side, key, data, view);
  else inspectors.delete(side);
}

function pickPoint(event) {
  const canvas = event.currentTarget, bounds = canvas.getBoundingClientRect();
  const x = Math.floor((event.clientX - bounds.left) * canvas.width / bounds.width);
  const y = Math.floor((event.clientY - bounds.top) * canvas.height / bounds.height);
  if (x < 0 || x >= canvas.width || y < 0 || y >= canvas.height) return;
  for (const [side, state] of inspectors) {
    const id = state.pixels[y * state.view.width + x] - 1;
    if (id >= 0) showRegion(side, id, [x, y]);
  }
}

function wireInspector(side) {
  el("overlay-" + side).addEventListener("click", pickPoint);
  el("region-" + side).addEventListener("change", event => showRegion(side, Number(event.target.value)));
}
