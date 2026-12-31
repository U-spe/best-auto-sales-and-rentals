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
  const moveBrands=direction=>{const card=brandViewport.querySelector(".brand-logo-card");const step=card?card.getBoundingClientRect().width+16:240;brandViewport.scrollBy({left:direction*step*2,behavior:"smooth"});};
  document.querySelector(".brand-carousel-prev")?.addEventListener("click",()=>moveBrands(-1));
  document.querySelector(".brand-carousel-next")?.addEventListener("click",()=>moveBrands(1));
 }

});