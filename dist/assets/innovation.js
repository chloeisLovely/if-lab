(() => {
  'use strict';
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const fine = matchMedia('(hover: hover) and (pointer:fine)');
  // The right-hand hero is a real procedural 3D projection, rendered locally.
  const hero = document.querySelector('[data-kinetic-hero]');
  const stage = hero?.querySelector('.kinetic-stage');
  const canvas = stage?.querySelector('.innovation-nexus');
  const ctx = canvas?.getContext('2d', {alpha:true});
  if (ctx && stage && hero) {
    const TAU = 2*Math.PI;
    const N=152, golden=Math.PI*(3-Math.sqrt(5));
    const vertices=Array.from({length:N},(_,i)=>{
      const y=1-2*(i+.5)/N, radius=Math.sqrt(1-y*y), a=i*golden;
      return [radius*Math.cos(a),y,radius*Math.sin(a)];
    });
    const edges=[];
    for(let i=0;i<N;i++)for(let j=i+1;j<N;j++){
      const a=vertices[i],b=vertices[j],d=(a[0]-b[0])**2+(a[1]-b[1])**2+(a[2]-b[2])**2;
      if(d<.105)edges.push([i,j]);
    }
    const rotate=(p,ax,ay,az=0)=>{
      let [x,y,z]=p; let c=Math.cos(ax),s=Math.sin(ax);
      [y,z]=[y*c-z*s,y*s+z*c];c=Math.cos(ay);s=Math.sin(ay);
      [x,z]=[x*c+z*s,-x*s+z*c];c=Math.cos(az);s=Math.sin(az);
      return [x*c-y*s,x*s+y*c,z];
    };
    let w=0,h=0,px=0,py=0,targetX=0,targetY=0,last=0,elapsed=0,raf=0,visible=true;
    const running=()=>visible&&!document.hidden&&!reduced.matches&&hero.dataset.motion!=='off';
    function draw(time){
      if(!w||!h)return;
      ctx.clearRect(0,0,w,h);
      const size=Math.min(w,h), cx=w/2,cy=h/2,scale=size*.265;
      const yaw=time*.34+px*.52,pitch=-.23+Math.sin(time*.22)*.12+py*.34;
      const project=p=>{const [x,y,z]=p,k=4.8/(4.8-z);return {x:cx+x*k*scale,y:cy+y*k*scale,z,k}};
      const base=p=>project(rotate(p,pitch,yaw,.1));
      // a translucent atmospheric core, with a precise luminous lattice
      const glow=ctx.createRadialGradient(cx-size*.065,cy-size*.08,size*.02,cx,cy,size*.38);
      glow.addColorStop(0,'rgba(255,255,248,.90)');glow.addColorStop(.32,'rgba(196,228,210,.42)');
      glow.addColorStop(.65,'rgba(89,163,140,.13)');glow.addColorStop(1,'rgba(89,163,140,0)');
      ctx.fillStyle=glow;ctx.fillRect(0,0,w,h);
      ctx.lineCap='round';ctx.lineJoin='round';
      const ringSpecs=[
        {r:1.45,ax:1.10,ay:.22,az:.30,ink:'39,117,102',accent:'26,103,87',phase:.18},
        {r:1.34,ax:.37,ay:1.03,az:-.58,ink:'192,119,91',accent:'194,105,74',phase:.48},
        {r:1.58,ax:.77,ay:-.84,az:.74,ink:'80,125,120',accent:'54,119,108',phase:.78}
      ];
      const rings=ringSpecs.map((s,index)=>{
        const a=time*.14*(index%2? -1:1),ang=s.az+Math.sin(a)*.21;
        const at=t=>project(rotate(rotate([Math.cos(t)*s.r,Math.sin(t)*s.r,0],s.ax,s.ay,ang),py*.25,px*.35,0));
        return {s,at,points:Array.from({length:145},(_,i)=>at(i/144*TAU))};
      });
      const renderRing=(front)=>{
        for(const {s,points,at} of rings){
          for(let i=0;i<points.length-1;i++){
            const a=points[i],b=points[i+1],z=(a.z+b.z)/2;
            if((z>=0)!==front)continue;
            ctx.strokeStyle='rgba('+s.ink+','+(front?.23:.09)+')';ctx.lineWidth=front?1.2:.9;
            ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);ctx.stroke();
            // short moving highlights carry the impression of data in motion.
            const t=i/(points.length-1),head=(time*.105+s.phase)%1;
            let distance=(head-t+1)%1;
            if(distance<.19){
              const alpha=(1-distance/.19)*(front?.9:.35);
              ctx.strokeStyle='rgba('+s.accent+','+alpha.toFixed(3)+')';ctx.lineWidth=(front?3.4:1.7)*(1-distance/.25)+.5;
              ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);ctx.stroke();
            }
          }
          const head=at(((time*.105+s.phase)%1)*TAU);
          if((head.z>=0)===front){
            ctx.fillStyle='rgba('+s.accent+','+(front?.96:.45)+')';ctx.beginPath();ctx.arc(head.x,head.y,front?4:2.4,0,TAU);ctx.fill();
            ctx.strokeStyle='rgba('+s.ink+',.27)';ctx.lineWidth=1;ctx.beginPath();ctx.arc(head.x,head.y,front?9:5,0,TAU);ctx.stroke();
          }
        }
      };
      renderRing(false);
      const proj=vertices.map(base);
      // Lines are sorted behind-ahead for depth, with realistic fade.
      const sorted=edges.map(([i,j])=>[proj[i],proj[j]]).sort((a,b)=>(a[0].z+a[1].z)-(b[0].z+b[1].z));
      for(const [a,b] of sorted){
        const z=(a.z+b.z)/2,front=(z+1)/2;
        ctx.strokeStyle='rgba(37,110,91,'+(.04+front*.40).toFixed(3)+')';ctx.lineWidth=.65+front*.65;
        ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);ctx.stroke();
      }
      const ordered=proj.map((p,i)=>({p,i})).sort((a,b)=>a.p.z-b.p.z);
      for(const {p,i} of ordered){
        const depth=(p.z+1)/2, pulse=.75+.25*Math.sin(time*1.6+i*.67);
        const isWarm=i%13===0; const r=(.75+depth*1.9)*pulse;
        ctx.fillStyle=isWarm?'rgba(180,109,82,'+(.25+depth*.72)+')':'rgba(23,102,85,'+(.16+depth*.77)+')';
        ctx.beginPath();ctx.arc(p.x,p.y,r,0,TAU);ctx.fill();
        if(i%17===0&&depth>.65){ctx.strokeStyle=isWarm?'#c38d7245':'#408b7140';ctx.lineWidth=1;ctx.beginPath();ctx.arc(p.x,p.y,r+4.5,0,TAU);ctx.stroke();}
      }
      // Fine inner gyroscope traces, offset for technologically precise depth.
      for(let band=0;band<3;band++){
        const angle=time*.33+band*TAU/3;ctx.strokeStyle='rgba(58,118,105,.20)';ctx.lineWidth=.85;ctx.beginPath();
        for(let i=0;i<=64;i++){
          const t=i/64*TAU,p=base(rotate([.67*Math.cos(t),.67*Math.sin(t),0],angle,.8,band));
          if(i===0)ctx.moveTo(p.x,p.y);else ctx.lineTo(p.x,p.y);
        }ctx.stroke();
      }
      renderRing(true);
      // Four slim calibration ticks anchor the shape into the page without text.
      ctx.strokeStyle='#547b6e42';ctx.lineWidth=1;
      for(let i=0;i<4;i++){const a=i*TAU/4;ctx.beginPath();ctx.moveTo(cx+Math.cos(a)*size*.455,cy+Math.sin(a)*size*.455);ctx.lineTo(cx+Math.cos(a)*size*.475,cy+Math.sin(a)*size*.475);ctx.stroke();}
    }
    function step(now){raf=0;if(!running()){last=0;return}const dt=last?Math.min(.05,(now-last)/1000):0;last=now;elapsed+=dt;px+=(targetX-px)*.065;py+=(targetY-py)*.065;draw(elapsed);raf=requestAnimationFrame(step)}
    function sync(){if(running()){if(!raf)raf=requestAnimationFrame(step)}else{if(raf)cancelAnimationFrame(raf);raf=0;last=0;draw(elapsed)}}
    function resize(){
      const rect=stage.getBoundingClientRect();w=rect.width;h=rect.height;if(!w||!h)return;
      const dpr=Math.min(devicePixelRatio||1,1.75);canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);ctx.setTransform(dpr,0,0,dpr,0,0);draw(elapsed);
    }
    stage.classList.add('nexus-ready');resize();
    if('ResizeObserver'in window){new ResizeObserver(resize).observe(stage)}else window.addEventListener('resize',resize,{passive:true});
    if('IntersectionObserver'in window)new IntersectionObserver(e=>{visible=e[0].isIntersecting;sync()},{threshold:.01}).observe(stage);
    hero.addEventListener('pointermove',e=>{if(!fine.matches||!running())return;const r=hero.getBoundingClientRect();targetX=Math.max(-1,Math.min(1,(e.clientX-r.left)/r.width*2-1));targetY=Math.max(-1,Math.min(1,(e.clientY-r.top)/r.height*2-1));},{passive:true});
    hero.addEventListener('pointerleave',()=>{targetX=targetY=0},{passive:true});
    // On a touch screen the globe follows a horizontal drag while normal vertical scrolling remains native.
    let touchPointer=null;
    const field=stage.closest('.kinetic-field')||stage;
    const touchPosition=e=>{
      const r=field.getBoundingClientRect();
      targetX=Math.max(-1,Math.min(1,(e.clientX-r.left)/r.width*2-1));
      targetY=Math.max(-1,Math.min(1,(e.clientY-r.top)/r.height*2-1));
    };
    field.addEventListener('pointerdown',e=>{if(e.pointerType!=='touch'||!running())return;touchPointer=e.pointerId;touchPosition(e)},{passive:true});
    field.addEventListener('pointermove',e=>{if(e.pointerId===touchPointer&&running())touchPosition(e)},{passive:true});
    const endTouch=e=>{if(e.pointerId===touchPointer){touchPointer=null;targetX=targetY=0}};
    field.addEventListener('pointerup',endTouch,{passive:true});field.addEventListener('pointercancel',endTouch,{passive:true});field.addEventListener('pointerleave',endTouch,{passive:true});

    new MutationObserver(sync).observe(hero,{attributes:true,attributeFilter:['data-motion']});
    reduced.addEventListener('change',sync);document.addEventListener('visibilitychange',sync);sync();
  }
  // Accessible continuous institution ribbon. Duplicate is visual-only.
  document.querySelectorAll('[data-trust-window]').forEach(windowEl=>{
    const track=windowEl.querySelector('.trust-track'),list=track?.querySelector('.trust-list'),toggle=windowEl.parentElement.querySelector('[data-trust-motion]');
    if(!track||!list||!toggle)return;
    const duplicate=list.cloneNode(true);duplicate.setAttribute('aria-hidden','true');track.append(duplicate);
    windowEl.classList.add('trust-ready');track.classList.add('is-moving');
    let paused=reduced.matches;
    const sync=()=>{windowEl.dataset.paused=String(paused||reduced.matches);toggle.hidden=reduced.matches;toggle.textContent=paused?toggle.dataset.play:toggle.dataset.pause;toggle.setAttribute('aria-pressed',String(paused))};
    toggle.addEventListener('click',()=>{paused=!paused;sync()});reduced.addEventListener('change',()=>{paused=reduced.matches;sync()});sync();
    windowEl.addEventListener('pointerdown',e=>{if(e.pointerType==='touch'&&!paused&&!reduced.matches){paused=true;sync()}},{passive:true});
  });
  // Real screenshots can switch their visual depth without rebuilding either link.
  document.querySelectorAll('[data-preview-stack]').forEach(stack=>{
    const controls=stack.querySelector('.asnm-switch');
    const buttons=[...stack.querySelectorAll('[data-preview-select]')];
    if(!controls||buttons.length!==2)return;
    const select=front=>{
      stack.dataset.front=front;
      buttons.forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.previewSelect===front)));
    };
    buttons.forEach(button=>button.addEventListener('click',()=>select(button.dataset.previewSelect)));
    controls.hidden=false;
    select(stack.dataset.front||'office');
    stack.addEventListener('pointermove',event=>{
      if(reduced.matches||!fine.matches)return;
      const r=stack.getBoundingClientRect(), x=Math.max(-1,Math.min(1,(event.clientX-r.left)/r.width*2-1)), y=Math.max(-1,Math.min(1,(event.clientY-r.top)/r.height*2-1));
      stack.style.setProperty('--stack-rx',(-y*4).toFixed(2)+'deg');
      stack.style.setProperty('--stack-ry',(x*5).toFixed(2)+'deg');
      stack.style.setProperty('--stack-landing-y',(-y*4).toFixed(1)+'px');
      stack.style.setProperty('--stack-office-y',(y*7).toFixed(1)+'px');
    },{passive:true});
    stack.addEventListener('pointerleave',()=>['--stack-rx','--stack-ry','--stack-landing-y','--stack-office-y'].forEach(name=>stack.style.removeProperty(name)),{passive:true});
  });
  // The reading position is decorative, updated only on scroll in the next frame.
  const header=document.querySelector('.site-header');
  if(header){
    const line=document.createElement('div');line.className='reading-progress';line.setAttribute('aria-hidden','true');header.append(line);
    let pending=false;
    const update=()=>{pending=false;const max=document.documentElement.scrollHeight-innerHeight;line.style.setProperty('--reading-progress',String(max>0?Math.min(1,Math.max(0,scrollY/max)):0));};
    const queue=()=>{if(!pending){pending=true;requestAnimationFrame(update)}};
    addEventListener('scroll',queue,{passive:true});addEventListener('resize',queue,{passive:true});update();
  }
})();
