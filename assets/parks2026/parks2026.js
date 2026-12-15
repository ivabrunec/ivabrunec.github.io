{
const src=document.currentScript.dataset.src;
const $=id=>document.getElementById(id),cv=$('c'),cx=cv.getContext('2d'),tip=$('tip');
let D,P,L,view={x:0,y:0,s:.02},W=0,H=0,hot=null,sel=null,showRuns=true,been=true,queued=false,home=null,C={};
const path=(rings,close)=>{const p=new Path2D();for(const r of rings){p.moveTo(r[0],r[1]);for(let i=2;i<r.length;i+=2)p.lineTo(r[i],r[i+1]);if(close)p.closePath()}return p};
const box=rings=>{let a=1e9,b=1e9,c=-1e9,d=-1e9;for(const r of rings)for(let i=0;i<r.length;i+=2){a=Math.min(a,r[i]);c=Math.max(c,r[i]);b=Math.min(b,r[i+1]);d=Math.max(d,r[i+1])}return[a,b,c,d]};
const day=s=>{const[y,m,d]=s.split('-');return['jan','feb','mar','apr','may','jun','jul','aug','sep','oct','nov','dec'][m-1]+' '+ +d+' '+y};
const colours=()=>{const e=document.createElement('i');document.body.append(e);for(const k of['bg','ink','park','faded','run','road','water']){e.style.color=`var(--${k})`;C[k]=getComputedStyle(e).color}e.remove()};
const ask=()=>{if(!queued){queued=true;requestAnimationFrame(draw)}};
function draw(){queued=false;if(!D)return;const r=devicePixelRatio||1,k=1/view.s;
 cx.setTransform(1,0,0,1,0,0);cx.fillStyle=C.bg;cx.fillRect(0,0,cv.width,cv.height);
 cx.setTransform(view.s*r,0,0,view.s*r,(W/2-view.x*view.s)*r,(H/2-view.y*view.s)*r);
 cx.lineJoin=cx.lineCap='round';
 const st=(p,c,w,a=1)=>{cx.globalAlpha=a;cx.strokeStyle=c;cx.lineWidth=w*k;cx.stroke(p);cx.globalAlpha=1};
 st(L.streets,C.road,.7);st(L.roads,C.road,1.4);st(L.city,C.water,1,.6);st(L.lake,C.water,1.2);
 const vis=P.filter(p=>p.b[2]>view.x-W/2*k&&p.b[0]<view.x+W/2*k&&p.b[3]>view.y-H/2*k&&p.b[1]<view.y+H/2*k);
 cx.fillStyle=C.faded;for(const p of vis)if(!p.v)cx.fill(p.path,'evenodd');
 cx.fillStyle=C.park;for(const p of vis)if(p.v){cx.fill(p.path,'evenodd');st(p.path,C.park,.8)}
 if(showRuns)st(L.traces,C.run,view.s>.12?1.3:.8,.55);
 for(const p of[sel,hot])if(p)st(p.path,C.ink,2);}
function fit(b,pad=24,max=.6){home=[b,pad,max];const w=b[2]-b[0]||1,h=b[3]-b[1]||1;view={x:(b[0]+b[2])/2,y:(b[1]+b[3])/2,s:Math.min(max,(W-2*pad)/w,(H-2*pad)/h)};ask()}
const world=(x,y)=>[(x-W/2)/view.s+view.x,(y-H/2)/view.s+view.y];
function zoom(f,x=W/2,y=H/2){home=null;const[a,b]=world(x,y);view.s=Math.max(.004,Math.min(2,view.s*f));view.x=a-(x-W/2)/view.s;view.y=b-(y-H/2)/view.s;tip.style.display='none';ask()}
function pick(x,y){const[a,b]=world(x,y);cx.save();cx.setTransform(1,0,0,1,0,0);let hit=null;
 for(let i=P.length;i--;){const p=P[i];if(a>=p.b[0]&&a<=p.b[2]&&b>=p.b[1]&&b<=p.b[3]&&cx.isPointInPath(p.path,a,b,'evenodd')){hit=p;break}}cx.restore();return hit}
function label(p,x,y){tip.style.display=p?'block':'none';if(!p)return;tip.textContent='';const b=document.createElement('b');b.textContent=p.n||'unnamed park';
 tip.append(b,p.v?`${p.i?'through':'along the edge'}, ${p.v} run${p.v>1?'s':''}. ${p.v>1?'first '+day(p.f)+', last '+day(p.l):day(p.f)}`:'not yet');
 tip.style.left=Math.max(8,Math.min(W-tip.offsetWidth-8,x+14))+'px';tip.style.top=(y+14+tip.offsetHeight>H?Math.max(8,y-tip.offsetHeight-12):y+14)+'px'}
const pts=new Map();let moved=0;
cv.onpointerdown=e=>{cv.setPointerCapture(e.pointerId);pts.set(e.pointerId,[e.offsetX,e.offsetY]);if(pts.size===1)moved=0;else moved=99;cv.classList.add('drag')};
cv.onpointermove=e=>{const n=[e.offsetX,e.offsetY],o=pts.get(e.pointerId);if(!D)return;
 if(!o){const p=pick(...n);if(p!==hot){hot=p;ask()}label(p,...n);return}
 if(pts.size===1){moved+=Math.hypot(n[0]-o[0],n[1]-o[1]);if(moved>4)home=null;view.x-=(n[0]-o[0])/view.s;view.y-=(n[1]-o[1])/view.s;if(moved>4)tip.style.display='none';ask()}
 else{const q=[...pts].find(([i])=>i!==e.pointerId)[1];const f=Math.hypot(n[0]-q[0],n[1]-q[1])/(Math.hypot(o[0]-q[0],o[1]-q[1])||1);zoom(f,(n[0]+q[0])/2,(n[1]+q[1])/2)}
 pts.set(e.pointerId,n)};
cv.onpointerup=cv.onpointercancel=e=>{pts.delete(e.pointerId);cv.classList.remove('drag');if(D&&e.type==='pointerup'&&moved<6){sel=hot=pick(e.offsetX,e.offsetY);label(sel,e.offsetX,e.offsetY);ask()}};
cv.onpointerleave=e=>{if(e.pointerType==='mouse'){hot=null;tip.style.display='none';ask()}};
cv.addEventListener('wheel',e=>{e.preventDefault();zoom(Math.exp(-e.deltaY*(e.ctrlKey?.01:.002)),e.offsetX,e.offsetY)},{passive:false});
function list(){const q=$('q').value.trim().toLowerCase(),u=$('list');u.textContent='';
 const m=P.filter(p=>p.n&&!!p.v===been&&p.n.toLowerCase().includes(q)).sort((a,b)=>been?b.v-a.v||a.n.localeCompare(b.n):a.n.localeCompare(b.n));
 for(const p of m){const l=document.createElement('li'),b=document.createElement('button');for(const t of[p.n,been?p.v+(p.v>1?' runs':' run'):p.a+' ha']){const s=document.createElement('span');s.textContent=t;b.append(s)}
  b.onclick=()=>{sel=p;hot=null;fit(p.b,90,.35);label(p,W/2,H/2)};l.append(b);u.append(l)}
 if(!m.length){const l=document.createElement('li');l.textContent='no match here';l.style.padding='12px 8px';u.append(l)}}
const tab=v=>{been=v;$('yes').setAttribute('aria-pressed',v);$('no').setAttribute('aria-pressed',!v);list()};
$('yes').onclick=()=>D&&tab(true);$('no').onclick=()=>D&&tab(false);$('q').oninput=()=>D&&list();
$('in').onclick=()=>zoom(1.6);$('out').onclick=()=>zoom(1/1.6);$('fit').onclick=()=>{sel=null;tip.style.display='none';if(D)fit(box(D.city))};
$('runs').onclick=()=>{showRuns=!showRuns;$('runs').setAttribute('aria-pressed',showRuns);ask()};
const setTheme=t=>{const o=t==='light'?'dark':'light';document.documentElement.dataset.theme=t;$('theme').textContent=o;$('theme').setAttribute('aria-label',`Switch to ${o} theme`);document.querySelector('meta[name=theme-color]').content=t==='light'?'#f0efe9':'#0e0f12'};
$('theme').onclick=()=>{const t=$('theme').textContent;setTheme(t);try{localStorage.setItem('parks2026-theme',t)}catch(e){}};
try{if(localStorage.getItem('parks2026-theme')==='dark')setTheme('dark')}catch(e){}
const ro=new ResizeObserver(()=>{const r=devicePixelRatio||1;W=cv.clientWidth;H=cv.clientHeight;cv.width=W*r;cv.height=H*r;if(W&&home)fit(...home);draw()});ro.observe(cv);
const recolour=()=>{colours();ask()};matchMedia('(prefers-color-scheme:dark)').addEventListener('change',recolour);
const mo=new MutationObserver(recolour);mo.observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});
fetch(src).then(r=>r.json()).then(d=>{D=d;P=d.parks;for(const p of P){p.path=path(p.p,true);p.b=box(p.p)}
 L={};for(const k of['city','lake','roads','streets','traces'])L[k]=path(d[k]);
 const n=P.filter(p=>p.n),v=n.filter(p=>p.v).length;$('big').textContent=v+' parks';
 $('sub').textContent=`of ${n.length.toLocaleString('en')} in toronto, so far`;
 $('when').textContent=`${d.runs} runs, ${day(d.first)} to ${day(d.last)}. a park counts if i ran through it or along its edge.`;
 colours();list();fit(box(d.city))}).catch(()=>{$('big').textContent='map data did not load'});
}
