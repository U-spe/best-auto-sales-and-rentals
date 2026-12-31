document.addEventListener("DOMContentLoaded",()=>{
 document.addEventListener("click",event=>{
  const toggle=event.target.closest("#mobile-toggle");
  if(toggle){const nav=document.getElementById("main-nav");if(nav){const open=nav.classList.toggle("active");toggle.setAttribute("aria-expanded",String(open));}return;}
  const navLink=event.target.closest("#main-nav a");
  if(navLink){document.getElementById("main-nav")?.classList.remove("active");document.getElementById("mobile-toggle")?.setAttribute("aria-expanded","false");}
 });
 const header=document.getElementById("header");
 const update=()=>{if(header)header.classList.toggle("is-scrolled",window.scrollY>20)};
 update();window.addEventListener("scroll",update,{passive:true});


 const brandViewport=document.getElementById("brand-carousel-viewport");
 if(brandViewport){
  const track=brandViewport.querySelector(".brand-logo-track");
  const originals=Array.from(track?.children||[]);
  if(track&&originals.length){
   originals.forEach(card=>{const clone=card.cloneNode(true);clone.setAttribute("aria-hidden","true");clone.querySelectorAll("a,button").forEach(el=>el.setAttribute("tabindex","-1"));track.appendChild(clone);});
   let lastTime=0,paused=false,raf=0;
   const reducedMotion=window.matchMedia("(prefers-reduced-motion: reduce)").matches;
   const tick=time=>{
    if(!lastTime)lastTime=time;
    const delta=Math.min(time-lastTime,40);lastTime=time;
    if(!paused&&!reducedMotion){
     brandViewport.scrollLeft+=delta*.032;
     const loopPoint=track.scrollWidth/2;
     if(brandViewport.scrollLeft>=loopPoint)brandViewport.scrollLeft-=loopPoint;
    }
    raf=window.requestAnimationFrame(tick);
   };
   if(!reducedMotion)raf=window.requestAnimationFrame(tick);
   brandViewport.addEventListener("mouseenter",()=>paused=true);
   brandViewport.addEventListener("mouseleave",()=>paused=false);
   brandViewport.addEventListener("focusin",()=>paused=true);
   brandViewport.addEventListener("focusout",event=>{if(!brandViewport.contains(event.relatedTarget))paused=false;});
   const moveBrands=direction=>{const card=track.querySelector(".brand-logo-card");const step=card?card.getBoundingClientRect().width+14:180;brandViewport.scrollLeft+=direction*step*2;};
   document.querySelector(".brand-carousel-prev")?.addEventListener("click",()=>moveBrands(-1));
   document.querySelector(".brand-carousel-next")?.addEventListener("click",()=>moveBrands(1));
  }
 }

});