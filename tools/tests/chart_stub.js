window.Chart=class{constructor(el,cfg){this.canvas=el;this.cfg=cfg;this.options=cfg.options;this.data=cfg.data;const dpr=2;if(!el.dataset.h0)el.dataset.h0=el.getAttribute('height')||470;const W=el.clientWidth||360,H=+el.dataset.h0;el.width=W*dpr;el.height=H*dpr;el.style.width=W+'px';el.style.height=H+'px';this.ctx=el.getContext('2d');this.ctx.scale(dpr,dpr);this.W=W;this.H=H;this.layout();this.draw();}
 layout(){const W=this.W,H=this.H,o=this.options.scales,ca={left:44,right:W-6,top:8,bottom:H-22};this.chartArea=ca;const n=this.data.labels.length;
  const st=['y','yv','ym','yf','yx'].filter(k=>o[k]&&(k==='y'||o[k].display));const tot=st.reduce((s,k)=>s+(o[k].stackWeight||1),0);let top=ca.top;this.scales={};
  const xmin=o.x&&o.x.min!=null?o.x.min:0,xmax=o.x&&o.x.max!=null?o.x.max:n-1,nn=xmax-xmin+1;
  this.scales.x={min:xmin,max:xmax,left:ca.left,right:ca.right,getPixelForValue:i=>ca.left+(i-xmin+0.5)*(ca.right-ca.left)/nn,getValueForPixel:px=>(px-ca.left)/((ca.right-ca.left)/nn)-0.5+xmin};
  st.forEach(k=>{const h=(ca.bottom-ca.top)*(o[k].stackWeight||1)/tot,t=top,b=top+h-4;top+=h;const vals=this.data.datasets.filter(d=>(d.yAxisID||'y')===k).flatMap(d=>d.data.slice(xmin,xmax+1)).filter(v=>v!=null&&isFinite(v));
   let mn=o[k].min??Math.min(...vals),mx=o[k].max??Math.max(...vals);if(k!=='y'){mn=Math.min(mn,0);mx=Math.max(mx,0);}const lg=k==='y'&&o.y.type==='logarithmic';
   const f=v=>lg?Math.log(v):v,fi=u=>lg?Math.exp(u):u;this.scales[k]={top:t,bottom:b,getPixelForValue:v=>b-(f(v)-f(mn))/(f(mx)-f(mn))*(b-t),getValueForPixel:py=>fi(f(mn)+(b-py)/(b-t)*(f(mx)-f(mn)))};});}
 draw(){const c=this.ctx;c.clearRect(0,0,this.W,this.H);const x=this.scales.x;const P=this.cfg.plugins||[];P.forEach(p=>p.beforeDatasetsDraw&&p.beforeDatasetsDraw(this));
  this.data.datasets.forEach(d=>{const ax=this.scales[d.yAxisID||'y'];if(!ax||!d.label||d.label.startsWith('_'))return;
   if(d.type==='bar'){d.data.forEach((v,i)=>{if(v==null||i<x.min||i>x.max)return;const z=ax.getPixelForValue(0),py=ax.getPixelForValue(v);c.fillStyle=Array.isArray(d.backgroundColor)?d.backgroundColor[i]:d.backgroundColor;const w=Math.max(1,(x.right-x.left)/(x.max-x.min+1)*0.8);c.fillRect(x.getPixelForValue(i)-w/2,Math.min(z,py),w,Math.abs(py-z));});return;}
   c.strokeStyle=d.borderColor;c.lineWidth=d.borderWidth||1;c.setLineDash(d.borderDash||[]);c.beginPath();let on=false;d.data.forEach((v,i)=>{if(v==null||i<x.min||i>x.max){on=false;return;}const px=x.getPixelForValue(i),py=ax.getPixelForValue(v);if(!(py>=ax.top-2&&py<=ax.bottom+2)){on=false;return;}on?c.lineTo(px,py):c.moveTo(px,py);on=true;});c.stroke();c.setLineDash([]);});
  P.forEach(p=>p.afterDatasetsDraw&&p.afterDatasetsDraw(this));P.forEach(p=>p.afterDraw&&p.afterDraw(this));}
 update(){this.layout();this.draw();}destroy(){}resize(){}};
