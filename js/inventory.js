/* Best Auto inventory: numbered pagination for the existing vehicle listings. */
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

 const PAGE_SIZE=5;
 let currentPage=1;

 let nav=document.getElementById("inventory-pagination");
 if(!nav){
  nav=document.createElement("nav");
  nav.id="inventory-pagination";
  nav.className="coming-soon-pagination";
  nav.setAttribute("aria-label","Inventory pages");
  grid.insertAdjacentElement("afterend",nav);
 }
 if(more)more.hidden=true;

 function render(){
  const q=(search?.value||"").trim().toLowerCase();
  const type=filter?.value||"all";
  const matches=inventoryVehicles.filter(v=>(v.make+" "+v.model).toLowerCase().includes(q)&&(type==="all"||v.category===type));
  const pageCount=Math.max(1,Math.ceil(matches.length/PAGE_SIZE));
  currentPage=Math.min(currentPage,pageCount);
  const start=(currentPage-1)*PAGE_SIZE;

  grid.innerHTML="";
  matches.slice(start,start+PAGE_SIZE).forEach(v=>{
   const card=document.createElement("article");
   card.className="inv-card";
   const link="/contact?intent="+v.intent+"&vehicle="+encodeURIComponent(v.make+" "+v.model);
   card.innerHTML='<div class="img-placeholder"><img loading="lazy" alt=""></div><div class="inv-details"><h3></h3><p class="inv-meta"></p><span class="inv-status">Confirm availability</span><a class="inv-action">Enquire about this vehicle <span aria-hidden="true">→</span></a></div>';
   const img=card.querySelector("img");
   img.src=v.image;
   img.alt=v.make+" "+v.model;
   card.querySelector("h3").textContent=v.make+" "+v.model;
   card.querySelector(".inv-meta").textContent=v.year+" · "+v.note;
   card.querySelector(".inv-action").href=link;
   grid.appendChild(card);
  });

  count.textContent=matches.length+" listing"+(matches.length===1?"":"s");
  empty.hidden=matches.length!==0;
  renderPagination(pageCount);
 }

 function renderPagination(pageCount){
  nav.innerHTML="";
  nav.hidden=pageCount<=1;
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
    currentPage=page;
    render();
    grid.scrollIntoView({behavior:"smooth",block:"start"});
   });
   nav.appendChild(button);
  };

  addButton("‹",Math.max(1,currentPage-1),"coming-soon-page-arrow","Previous page");
  for(let page=1;page<=pageCount;page++)addButton(String(page),page);
  addButton("›",Math.min(pageCount,currentPage+1),"coming-soon-page-arrow","Next page");
 }

 search?.addEventListener("input",()=>{currentPage=1;render()});
 filter?.addEventListener("change",()=>{currentPage=1;render()});
 render();
});
