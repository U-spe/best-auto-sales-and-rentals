/* Best Auto inventory: only render vehicles present in the site's existing listings. */
const inventoryVehicles = [
 {make:"Mitsubishi",model:"Canter",year:"2014",category:"truck",image:"/images/cars/mitsubishi/canter-1d.jpg",intent:"buy",note:"Sales listing"},
 {make:"Toyota",model:"Land Cruiser",year:"2024",category:"suv",image:"https://images.unsplash.com/photo-1594502184342-2e12f877aa73?auto=format&fit=crop&w=1000&q=85",intent:"buy",note:"Inventory listing"},
 {make:"Mercedes-Benz",model:"G-Class",year:"2023",category:"luxury",image:"https://images.unsplash.com/photo-1520050206274-a1ae44613e6d?auto=format&fit=crop&w=1000&q=85",intent:"buy",note:"Inventory listing"},
 {make:"BMW",model:"X5",year:"2025",category:"luxury",image:"https://images.unsplash.com/photo-1555215695-3004980ad54e?auto=format&fit=crop&w=1000&q=85",intent:"buy",note:"Inventory listing"},
 {make:"Audi",model:"RS e-tron GT",year:"2025",category:"luxury",image:"https://images.unsplash.com/photo-1617788138017-80ad40651399?auto=format&fit=crop&w=1000&q=85",intent:"rent",note:"Rental enquiry listing"},
 {make:"Porsche",model:"911 Carrera",year:"2024",category:"luxury",image:"https://images.unsplash.com/photo-1503376712353-81b4f4c3cb3d?auto=format&fit=crop&w=1000&q=85",intent:"rent",note:"Rental enquiry listing"}
];
document.addEventListener("DOMContentLoaded",()=>{
 const grid=document.getElementById("instock-grid");
 const search=document.getElementById("inventory-search");
 const filter=document.getElementById("inventory-filter");
 const count=document.getElementById("inventory-count");
 const empty=document.getElementById("inventory-empty");
 const more=document.getElementById("load-more-instock");
 if(!grid)return;
 let visible=9;
 const render=()=>{
  const q=(search?.value||"").trim().toLowerCase();
  const type=filter?.value||"all";
  const matches=inventoryVehicles.filter(v=>(v.make+" "+v.model).toLowerCase().includes(q)&&(type==="all"||v.category===type));
  grid.innerHTML="";
  matches.slice(0,visible).forEach(v=>{
   const card=document.createElement("article");card.className="inv-card";
   const link="/contact?intent="+v.intent+"&vehicle="+encodeURIComponent(v.make+" "+v.model);
   card.innerHTML='<div class="img-placeholder"><img loading="lazy" alt=""></div><div class="inv-details"><h3></h3><p class="inv-meta"></p><span class="inv-status">Confirm availability</span><a class="inv-action">Enquire about this vehicle <span aria-hidden="true">→</span></a></div>';
   card.querySelector("img").src=v.image;card.querySelector("img").alt=v.make+" "+v.model;
   card.querySelector("h3").textContent=v.make+" "+v.model;
   card.querySelector(".inv-meta").textContent=v.year+" · "+v.note;
   card.querySelector(".inv-action").href=link;
   grid.appendChild(card);
  });
  count.textContent=matches.length+" listing"+(matches.length===1?"":"s");
  empty.hidden=matches.length!==0;
  more.hidden=visible>=matches.length;
 };
 search?.addEventListener("input",()=>{visible=9;render()});
 filter?.addEventListener("change",()=>{visible=9;render()});
 more?.addEventListener("click",()=>{visible+=6;render()});
 render();
});