const canvas=document.querySelector("#cut"),ctx=canvas.getContext("2d");
let frame=null, index=null;
function drawPaths(paths,color,dash,width) {
    ctx.strokeStyle=color;ctx.lineWidth=width;ctx.setLineDash(dash);
    for(const path of paths) {
        ctx.beginPath();
        path.forEach(([x,y],i)=>ctx[i?"lineTo":"moveTo"](x*canvas.width/144,y*canvas.height/64));
        ctx.stroke();
    }
}

function paint() {
    const dpi=Math.min(devicePixelRatio,2);
    canvas.width=Math.round(canvas.clientWidth*dpi);canvas.height=Math.round(canvas.clientHeight*dpi);
    ctx.clearRect(0,0,canvas.width,canvas.height);
    if(!frame) return;
    drawPaths(frame.source,"#636a60",[5*dpi,4*dpi],1.5*dpi);
    drawPaths(frame.applied,"#27868a",[],3.3*dpi);
    drawPaths(index!==null && frame.depths?frame.depths[index/10]:frame.preview,"#c65025",[],1.7*dpi);
}
export function plot(value) { frame=value;index=null;paint(); }
export function depth(value) { index=value;paint(); }
new ResizeObserver(paint).observe(canvas);
