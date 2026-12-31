document.addEventListener("DOMContentLoaded",()=>{
 const toggle=document.getElementById("mobile-toggle");
 const nav=document.getElementById("main-nav");
 if(toggle&&nav){toggle.addEventListener("click",()=>{const open=nav.classList.toggle("active");toggle.setAttribute("aria-expanded",String(open));});}
 document.querySelectorAll('a[href^="#"]').forEach(link=>link.addEventListener("click",()=>{if(nav){nav.classList.remove("active");toggle?.setAttribute("aria-expanded","false");}}));
 const header=document.getElementById("header");
 const update=()=>{if(header)header.classList.toggle("is-scrolled",window.scrollY>20)};
 update();window.addEventListener("scroll",update,{passive:true});
});