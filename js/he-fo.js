/* Shared site header/footer loader and active navigation state. */
document.addEventListener("DOMContentLoaded",()=>{
 injectComponent("#global-header","/header.html",initializeNavInteractions);
 injectComponent("#global-footer","/footer.html");
 initializeSiteIdentity();
});
async function injectComponent(selector,url,callback){
 const node=document.querySelector(selector);if(!node)return;
 try{const response=await fetch(url);if(!response.ok)throw new Error("HTTP "+response.status);node.innerHTML=await response.text();callback?.();applyResponsiveAssets();}
 catch(error){console.error("Could not load site component:",url,error);}
}
function initializeNavInteractions(){
 const path=window.location.pathname.replace(/\.html$/,"").replace(/\/$/,"")||"/";
 document.querySelectorAll(".nav-links a,.bottom-nav-links a").forEach(link=>{
  const route=new URL(link.href,location.origin).pathname.replace(/\.html$/,"").replace(/\/$/,"")||"/";
  if(route===path)link.classList.add("active-route-token");
 });
}
function initializeSiteIdentity(){
 const icon=document.createElement("link");icon.rel="icon";icon.href="/images/logos/favicon.jpg";document.head.appendChild(icon);
 let theme=document.querySelector('meta[name="theme-color"]');if(!theme){theme=document.createElement("meta");theme.name="theme-color";document.head.appendChild(theme);}theme.content="#ffffff";
}
function applyResponsiveAssets(){
 document.querySelectorAll("img").forEach(img=>{img.style.maxWidth="100%";});
 document.querySelectorAll("iframe,video").forEach(media=>{media.style.maxWidth="100%";});
}