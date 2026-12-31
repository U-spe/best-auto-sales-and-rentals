document.addEventListener("DOMContentLoaded", async () => {
 const grid=document.getElementById("coming-soon-grid");
 const total=document.getElementById("coming-soon-total");
 if(!grid)return;

 const PAGE_SIZE=20;
 let currentPage=1;
 let vehicles=[];

 const contactUrl=(v)=>"/contact?intent=custom&vehicle="+encodeURIComponent([v.make,v.model].filter(Boolean).join(" "));
 const spec=(label,value)=>'<div class="coming-soon-spec"><span>'+label+'</span><strong>'+escapeHtml(value||"Not listed")+'</strong></div>';

 function renderPage(page){
  const pageCount=Math.max(1,Math.ceil(vehicles.length/PAGE_SIZE));
  currentPage=Math.min(Math.max(1,page),pageCount);
  const start=(currentPage-1)*PAGE_SIZE;
  const visible=vehicles.slice(start,start+PAGE_SIZE);
  grid.innerHTML="";

  visible.forEach(v=>{
   const card=document.createElement("article");
   card.className="coming-soon-card";
   const image=(Array.isArray(v.images)&&v.images[0])||v.image||"";
   const title=[v.make,v.model].filter(Boolean).join(" ");
   card.innerHTML='<div class="coming-soon-image"><img loading="lazy" alt=""><span class="coming-soon-ribbon">Coming soon</span></div><div class="coming-soon-info"><h3></h3><div class="coming-soon-specs"></div><div class="coming-soon-footer"><span class="coming-soon-price">Price & rental info on request</span><a class="coming-soon-enquire">Contact us →</a></div></div>';
   const img=card.querySelector("img");
   if(image){
    img.src=image;
    img.alt=title+" vehicle photo";
    img.referrerPolicy="no-referrer";
    img.addEventListener("error",()=>{img.closest(".coming-soon-image").classList.add("image-unavailable");img.remove();},{once:true});
   }else{
    img.remove();
    card.querySelector(".coming-soon-image").classList.add("image-unavailable");
   }
   card.querySelector("h3").textContent=title||"Upcoming vehicle";
   card.querySelector(".coming-soon-specs").innerHTML=
    spec("Make",v.make)+
    spec("Model",v.model)+
    spec("Mileage",v.mileage)+
    spec("Year",v.year)+
    spec("Color",v.color);
   card.querySelector(".coming-soon-enquire").href=contactUrl(v);
   grid.appendChild(card);
  });

  renderPagination(pageCount);
 }

 function renderPagination(pageCount){
  let nav=document.getElementById("coming-soon-pagination");
  if(!nav){
   nav=document.createElement("nav");
   nav.id="coming-soon-pagination";
   nav.className="coming-soon-pagination";
   nav.setAttribute("aria-label","Upcoming vehicle pages");
   grid.insertAdjacentElement("afterend",nav);
  }
  nav.innerHTML="";
  if(pageCount<=1)return;

  const addButton=(label,page,extraClass="",ariaLabel="")=>{
   const button=document.createElement("button");
   button.type="button";
   button.className="coming-soon-page"+(extraClass?" "+extraClass:"");
   button.textContent=label;
   if(ariaLabel)button.setAttribute("aria-label",ariaLabel);
   if(page===currentPage){
    button.classList.add("is-active");
    button.setAttribute("aria-current","page");
   }
   button.addEventListener("click",()=>{
    if(page===currentPage)return;
    renderPage(page);
    const section=document.getElementById("coming-soon");
    if(section)section.scrollIntoView({behavior:"smooth",block:"start"});
   });
   nav.appendChild(button);
  };

  addButton("‹",Math.max(1,currentPage-1),"coming-soon-page-arrow","Previous page");
  for(let page=1;page<=pageCount;page++)addButton(String(page),page);
  addButton("›",Math.min(pageCount,currentPage+1),"coming-soon-page-arrow","Next page");
 }

 try{
  const response=await fetch("/data/coming-soon.json",{cache:"no-store"});
  if(!response.ok)throw new Error("Feed not published yet");
  const data=await response.json();
  vehicles=Array.isArray(data.vehicles)?data.vehicles:[];
  total.textContent=vehicles.length+" upcoming vehicle"+(vehicles.length===1?"":"s");
  if(!vehicles.length)throw new Error("No upcoming vehicles currently listed");
  renderPage(1);
 }catch(error){
  total.textContent="Feed awaiting first update";
  grid.innerHTML='<div class="coming-soon-loading">Upcoming vehicle listings will appear here after the inventory feed runs successfully. Check back soon.</div>';
  const nav=document.getElementById("coming-soon-pagination");
  if(nav)nav.remove();
  console.warn("Coming-soon inventory:",error.message);
 }
});

function escapeHtml(value){
 return String(value??"").replace(/[&<>"']/g,char=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[char]));
}
