<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline';">
<title>清流 W01 Rev D · 机械模型</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#f4f7f8;color:#16384b;font:15px/1.6 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}
main{max-width:1270px;padding:32px 5%;margin:auto}
header,nav,.row,.foot{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px}
header{padding-bottom:20px}
header b{letter-spacing:.12em}
.toggles{display:grid;gap:8px;margin:4px 0 10px}.toggles label{display:flex;align-items:center;gap:4px}
.how{font-size:12px;color:#52737d;margin-top:7px}.drawing{display:flex;gap:8px;flex-wrap:wrap}
#angle{border-left:3px solid #8dcac3;background:#eff7f6;padding:8px 10px;color:#28535c;font-size:12px;display:block}
#angle[hidden],#raiser[hidden]{display:none}
.tag,small{font-size:12px;color:#48697b}
.tag{background:#e1eeec;color:#236c64;padding:5px 12px;border-radius:20px}
nav{justify-content:flex-start;margin-bottom:16px}
button,a{font:inherit;font-size:14px;background:white;color:#315468;border:1px solid #cfdee1;border-radius:7px;padding:6px 15px;cursor:pointer;text-decoration:none}
button:hover,a:hover{background:#eef4f5}
button[aria-pressed=true]{background:#153d51;border-color:#153d51;color:white}
.panel{display:grid;grid-template-columns:minmax(0,1fr) 280px;background:white;border-radius:18px;border:1px solid #d8e3e7;overflow:hidden}
.scene{background:radial-gradient(#d4e2e4 .7px,transparent .9px) 0 0/18px 18px,linear-gradient(180deg,#fcfdfd,#f2f8f8);position:relative}
canvas{display:block;width:100%;height:clamp(400px,68vh,710px);touch-action:none;cursor:grab}
canvas:active{cursor:grabbing}
aside{padding:25px;border-left:1px solid #d8e3e7}
h1{font-size:25px;line-height:1.3;margin:.2em 0}
p{font-size:14px}
hr{border:none;border-top:1px solid #e1ebee;margin:20px 0}
#measure{font-weight:500;color:#007b73;letter-spacing:.01em;font-size:16px}
label{font-size:14px}
input{accent-color:#087f77}
input[type=range]{width:100%;margin:10px 0 15px}
#downloads{display:flex;gap:6px;flex-wrap:wrap}
#downloads a,.row button{font-size:13px;padding:5px 9px}
.row{justify-content:flex-start}
.hint{position:absolute;bottom:10px;left:12px;pointer-events:none}
.foot{margin-top:14px}
@media(max-width:790px){main{padding:15px}.panel{grid-template-columns:1fr}aside{border-left:none;border-top:1px solid #d8e3e7}canvas{height:48vh}button{padding:6px 10px}}
</style>
<main>
<header><b>清流 W01 Rev D　/　机械模型</b><span class="tag">本地预览　·　非医疗教学台架</span></header>
<nav>
<button data-mode="0" aria-pressed="true">主机</button><button data-mode="1">双杯托</button><button data-mode="2">可选调理盒</button><button data-mode="3">整套零件</button>
</nav>
<div class="panel">
<div class="scene"><canvas tabindex="0" aria-label="拖动或使用方向键旋转三维装配图，滚轮缩放"></canvas><small class="hint">拖动旋转　·　滚轮缩放　·　双击复位</small></div>
<aside>
<small id="section"></small><h1 id="name"></h1>
<div id="measure"></div>
<p id="description"></p>
<hr>
<div id="assembly">
<div class="row"><label for="gap">拆分程度</label><small id="value"></small></div>
<input type="range" id="gap" min="0" max="100" step="1" value="76">
<div class="toggles"><div class="row"><label><input type="checkbox" checked id="cap"> 面盖</label><label><input type="checkbox" checked id="board"> 板卡示意</label></div><button id="cable">合盖看出线</button><label id="raiser"><input type="checkbox" id="raised"> 加绝缘套管，灯顶高 23 mm</label></div><small id="angle"></small>
<hr></div>
<div class="row"><button id="reset">复位</button><button id="top">俯视</button><button id="side">右视</button></div>
<hr>
<small>本地 STL 文件　/　毫米</small>
<div id="downloads"></div>
</aside>
</div>
<div class="foot"><small>外壳来自 STL 网格。电子元件和螺钉为示意包络，材料颜色仅供参考。电子盒须与盛水区分开。</small><div class="drawing"><a href="assembly.svg">尺寸与装配图 ↗</a><a href="template.svg">A4 纸模 ↗</a><a href="fit.html">试装测算 ↗</a><a href="labels.svg">面盖标识 ↗</a></div></div>
</main>
<script>
'use strict';
const geometry=/*GEOMETRY*/;
const models=[
['01　/　DRY','采集主机','116 × 88 × 42.4 mm','合盖可看两座 17 mm 宽圆角过线台，三根线以 5.08 mm 间距平行引出。示意颜色不代表线序。端子孔 Ø1.50 大于候选推荐 Ø1.30，需试焊。',['case','lid']],
['02　/　TRAY','双杯定位托','170 × 88 × 12.4 mm','两个内径 74 mm 的定位环，适合底部直径 65–70 mm 的演示杯。凸起的一条和两条短线分别标记两处杯位。托盘不收集溢水。',['cup_tray']],
['03　/　OPTION','调理板盒','68 × 88 × 28.4 mm','两块 42 × 32 mm 板卡的外形示意。需要实测插头位置、焊脚高度和绝缘垫厚度后再定固定方式。',['aux_case','aux_lid']],
['04　/　SET','全套打印件','5 件　·　同一比例','主机与调理盒放在干区。此视图仅用于比较尺寸，实际使用时将电子部件与杯托分开摆放。',['case','lid','cup_tray','aux_case','aux_lid']]];
const $=id=>document.getElementById(id), canvas=document.querySelector('canvas'),cx=canvas.getContext('2d');
let mode=0,az=.52,el=.72,zoom=1,frame=0;
const offsets=[[0,14],[212,0],[128,0]];
function render(){
  frame=0;
  const r=Math.min(2,devicePixelRatio,1900/canvas.clientWidth),W=Math.round(canvas.clientWidth*r),H=Math.round(canvas.clientHeight*r);
  if(!W||!H)return;
  if(canvas.width!==W||canvas.height!==H){canvas.width=W;canvas.height=H}
  const image=cx.createImageData(W,H),rgba=image.data,depth=new Float32Array(W*H).fill(-1e9);
  const gap=+$('gap').value/100;
  $('value').textContent=Math.round(gap*100)+'%';
  const ct=Math.cos(az),st=Math.sin(az),ce=Math.cos(el),se=Math.sin(el);
  const layer=[0,87,167,182,87,87,0];
  $('cable').hidden=mode===2||mode===1;
  const tall=$('raised').checked;
  $('raiser').hidden=$('angle').hidden=mode===2||!$('board').checked;
  $('angle').textContent=tall?'灯顶至盖底 5 mm，中心几何半角约 31°。须实测引脚并逐脚绝缘。':'示意灯顶高 10 mm，观察窗中心几何半角约 12°。低装请从正上方观察。';
  let xmin=Infinity,ymin=Infinity,xmax=-Infinity,ymax=-Infinity;
  const batches=[];
  for(const [k,l,col,pts,faces] of geometry){
    if(l===6&&(gap>0||!$('board').checked))continue;
    if(mode!==3&&k!==mode || (l===1||l===4||l===5)&&!$('board').checked ||
       (l===2||l===3)&&!$('cap').checked || l===4&&tall || l===5&&!tall)continue;
    const [dx,dy]=mode===3?offsets[k]:[0,0];
    const dz=layer[l]*gap, buf=new Float32Array(pts.length);
    for(let i=0;i<pts.length;i+=3){
      const x=pts[i]+dx,y=pts[i+1]+dy,z=pts[i+2]+dz;
      const u=ct*x-st*y,v=(st*x+ct*y)*se-z*ce;
      buf[i]=u;buf[i+1]=v;buf[i+2]=(st*x+ct*y)*ce+z*se;
      xmin=Math.min(xmin,u);xmax=Math.max(xmax,u);ymin=Math.min(ymin,v);ymax=Math.max(ymax,v);
    }
    batches.push([buf,faces,col]);
  }
  const scale=.83*zoom*Math.min(W/(xmax-xmin),H/(ymax-ymin));
  const tx=W/2-scale*(xmin+xmax)/2,ty=H*.49-scale*(ymin+ymax)/2;
  for(const [v,f,color] of batches){
    const red=color>>16,green=(color>>8)&255,blue=color&255;
    for(let i=0;i<v.length;i+=3){v[i]=v[i]*scale+tx;v[i+1]=v[i+1]*scale+ty;v[i+2]*=scale}
    for(let i=0;i<f.length;i+=3){
      const a=f[i]*3,b=f[i+1]*3,c=f[i+2]*3;
      const x=v[a],y=v[a+1],z=v[a+2],bx=v[b]-x,by=v[b+1]-y,bz=v[b+2]-z,ux=v[c]-x,uy=v[c+1]-y,uz=v[c+2]-z;
      const nz=bx*uy-by*ux;
      if(nz<=1e-7)continue;
      const nx=by*uz-bz*uy,ny=bz*ux-bx*uz,inv=1/Math.sqrt(nx*nx+ny*ny+nz*nz);
      const diffuse=Math.max(0,(-.35*nx-.68*ny+.64*nz)*inv);
      const brightness=.61+.43*diffuse;
      const glint=13*Math.pow(Math.max(0,(-.19*nx-.37*ny+.908*nz)*inv),20);
      const R=red*brightness+glint,G=green*brightness+glint,B=blue*brightness+glint;
      const x0=Math.max(0,Math.ceil(Math.min(x,v[b],v[c]))),x1=Math.min(W-1,Math.floor(Math.max(x,v[b],v[c])));
      const y0=Math.max(0,Math.ceil(Math.min(y,v[b+1],v[c+1]))),y1=Math.min(H-1,Math.floor(Math.max(y,v[b+1],v[c+1])));
      for(let py=y0;py<=y1;py++){
        let wa=(x0-x)*uy-(py-y)*ux,wb=(py-y)*bx-(x0-x)*by;
        for(let px=x0,j=py*W+x0;px<=x1;px++,j++,wa+=uy,wb-=by){
          if(wa<-.0001||wb<-.0001||wa+wb>nz+.0001)continue;
          const d=z+(bz*wa+uz*wb)/nz;
          if(d>depth[j]){
            depth[j]=d;const q=j*4;
            rgba[q]=R;rgba[q+1]=G;rgba[q+2]=B;rgba[q+3]=255;
          }
        }
      }
    }
  }
  for(let i=W+1;i<depth.length-W-1;i++){
    const d=depth[i];
    if(d<-1e8)continue;
    const near=Math.max(depth[i-1],depth[i+1],depth[i-W],depth[i+W])-d;
    const far=d-Math.min(depth[i-1],depth[i+1],depth[i-W],depth[i+W]);
    if(near>4||far>4){
      const f=near>4?.78:.88;
      for(let j=i*4;j<i*4+3;j++)rgba[j]*=f;
    }
  }
  cx.putImageData(image,0,0);
}
function draw(){if(!frame)frame=requestAnimationFrame(render)}
function reset(){zoom=1;az=mode===3?.26:.52;el=mode===1?.95:.57;draw()}
function choose(id){
  mode=id;
  const m=models[id];
  for(const [i,field] of ['section','name','measure','description'].entries())$(field).textContent=m[i];
  $('assembly').hidden=id===1;
  $('downloads').replaceChildren(...m[4].map(p=>{
     const link=document.createElement('a');link.textContent=p+'.stl';link.href='parts/'+link.textContent;link.download=link.textContent;return link;
  }));
  document.querySelectorAll('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.mode===id)));
  reset();
}
for(const b of document.querySelectorAll('[data-mode]'))b.onclick=()=>choose(+b.dataset.mode);
for(const el of ['gap','cap','board','raised'])$(el).oninput=draw;
$('reset').onclick=canvas.ondblclick=reset;
$('cable').onclick=()=>{
  mode=0;choose(0);$('gap').value=0;$('board').checked=true;$('cap').checked=true;
  el=.36;az=1.05;zoom=1.1;draw();
};
$('top').onclick=()=>{az=0;el=Math.PI/2;zoom=1;draw()};
$('side').onclick=()=>{az=Math.PI/2;el=0;zoom=1;draw()};
let drag=null;
canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY]};
canvas.onlostpointercapture=()=>drag=null;
function turn(dx,dy){az+=dx;el=Math.max(-Math.PI/2,Math.min(Math.PI/2,el+dy));draw()}
canvas.onpointermove=e=>{if(drag){turn((drag[0]-e.clientX)*.009,(e.clientY-drag[1])*.009);drag=[e.clientX,e.clientY]}};
canvas.onwheel=e=>{e.preventDefault();zoom=Math.max(.48,Math.min(3.5,zoom*Math.exp(-e.deltaY*.0015)));draw()};
canvas.onkeydown=e=>{const d={ArrowUp:[0,.1],ArrowDown:[0,-.1],ArrowLeft:[-.1,0],ArrowRight:[.1,0]}[e.key];if(d){e.preventDefault();turn(...d)}};
window.addEventListener('resize',draw);
choose(0);
</script>
</html>
