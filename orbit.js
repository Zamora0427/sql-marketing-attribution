'use strict';

// Static seeded particles. A new frame is needed only when the banner changes size.
function orbit(canvas) {
  const ctx = canvas.getContext('2d');
  const {width:w, height:h} = canvas.getBoundingClientRect();
  const scale = Math.min(2,window.devicePixelRatio || 1);
  canvas.width = Math.round(w*scale);
  canvas.height = Math.round(h*scale);
  ctx.scale(scale,scale);
  const narrow = w<700, r=narrow?Math.min(w*.058,34):Math.min(h*.285,w*.065);
  const cx=narrow?w*.854:w*.838, cy=narrow?38:h*.48;
  let seed=817;
  const rand=()=> (seed=seed*16807%2147483647)/2147483647;
  const dot=(x,y,a,s)=>{ctx.fillStyle='rgba(255,207,140,'+a+')';ctx.fillRect(x,y,s,s);};
  for(let i=0;i<1800;i++){
    const t=rand();
    dot(w*(0.4+t*0.6),rand()*h,t*t*rand()*.4,rand()*1.55);
  }
  ctx.translate(cx,cy);
  ctx.rotate(-.32);
  const ring=(front)=>{
    for(let i=0;i<6800;i++){
      const a=rand()*Math.PI+(front?0:Math.PI);
      const d=r*(1.3+rand()*.98);
      if(d>r*1.74 && d<r*1.88) continue;
      dot(Math.cos(a)*d,Math.sin(a)*d*.22+(rand()-.5)*2,rand()*.71,rand()*1.4);
    }
  };
  ring(false);
  const g=ctx.createRadialGradient(-r*.4,-r*.6,1,0,0,r);
  for(const [p,c] of [[0,'#5d4430'],[.48,'#282121'],[.93,'#141317'],[.982,'#604228'],[1,'#fac780']])g.addColorStop(p,c);
  ctx.fillStyle=g;ctx.shadowBlur=24;ctx.shadowColor='#d99b4959';
  ctx.beginPath();ctx.arc(0,0,r,0,Math.PI*2);ctx.fill();ctx.shadowBlur=0;
  for(let i=0;i<7600;i++){
    const a=rand()*Math.PI*2,d=r*Math.sqrt(rand());
    dot(Math.cos(a)*d,Math.sin(a)*d,rand()*(.18-Math.sin(a)*.14),rand()*1.35);
  }
  ring(true);
}
const sky=document.querySelector('canvas');
new ResizeObserver(()=>orbit(sky)).observe(sky);
orbit(sky);
