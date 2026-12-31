document.addEventListener("DOMContentLoaded", async () => {
 const grid=document.getElementById("coming-soon-grid");
 const total=document.getElementById("coming-soon-total");
 if(!grid)return;
 const contactUrl=(v)=>"/contact?intent=custom&vehicle="+encodeURIComponent(v.make+" "+v.model);
 const spec=(label,value)=>'<div class="coming-soon-spec"><span>'+label+'</span><strong>'+escapeHtml(value||"Not listed")+'</strong></div>';
 try{
  const response=await fetch("/data/coming-soon.json",{cache:"no-store"});
  if(!response.ok)throw new Error("Feed not published yet");
  const data=await response.json();
  const vehicles=Array.isArray(data.vehicles)?data.vehicles:[];
  total.textContent=vehicles.length+" upcoming vehicle"+(vehicles.length===1?"":"s");
  if(!vehicles.length)throw new Error("No upcoming vehicles currently listed");
  grid.innerHTML="";
  vehicles.forEach(v=>{
   const card=document.createElement("article");
   card.className="coming-soon-card";
   const image=(Array.isArray(v.images)&&v.images[0])||v.image||"";
   const title=[v.make,v.model].filter(Boolean).join(" ");
   card.innerHTML='<div class="coming-soon-image"><img loading="lazy" alt=""><span class="coming-soon-ribbon">Coming soon</span></div><div class="coming-soon-info"><h3></h3><div class="coming-soon-specs"></div><div class="coming-soon-footer"><span class="coming-soon-price">Price & rental info on request</span><a class="coming-soon-enquire">Contact us →</a></div></div>';
   const img=card.querySelector("img");
   img.src=image;img.alt=title+" vehicle photo";img.referrerPolicy="no-referrer";
   img.addEventListener("error",()=>{img.closest(".coming-soon-image").classList.add("image-unavailable");img.remove();},{once:true});
   card.querySelector("h3").textContent=title||"Upcoming vehicle";
   card.querySelector(".coming-soon-specs").innerHTML=spec("Make",v.make)+spec("Model",v.model)+spec("Mileage",v.mileage)+spec("Year",v.year)+spec("Color",v.color);
   card.querySelector(".coming-soon-enquire").href=contactUrl(v);
   grid.appendChild(card);
  });
 }catch(error){
  total.textContent="Feed awaiting first update";
  grid.innerHTML='<div class="coming-soon-loading">Upcoming vehicle listings will appear here after the inventory feed runs successfully. Check back soon.</div>';
  console.warn("Coming-soon inventory:",error.message);
 }
});
function escapeHtml(value){return String(value??"").replace(/[&<>"']/g,char=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[char]));}
