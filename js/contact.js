document.addEventListener("DOMContentLoaded",()=>{
 const form=document.getElementById("premium-contact-form");
 const intent=document.getElementById("form-intent");
 const status=document.getElementById("form-status");
 if(!form)return;
 const params=new URLSearchParams(location.search);
 const requested=params.get("intent");
 if(requested&&intent&&["buy","rent","custom"].includes(requested.toLowerCase()))intent.value=requested.toLowerCase();
 const vehicle=params.get("vehicle");
 const message=document.getElementById("form-message");
 if(vehicle&&message)message.value="I'm interested in: "+vehicle+". Please share more information and current availability.";
 form.addEventListener("submit",event=>{
  event.preventDefault();
  const data=new FormData(form);
  const subject="Vehicle enquiry · "+String(data.get("intent")||"general");
  const body=["Name: "+data.get("name"),"Email: "+data.get("email"),"Phone: "+(data.get("phone")||"Not provided"),"Enquiry: "+data.get("intent"),"",data.get("message")].join("\n");
  const url="mailto:bestautosalesandrentals@gmail.com?subject="+encodeURIComponent(subject)+"&body="+encodeURIComponent(body);
  if(status){status.textContent="Opening your email app with the enquiry details. Review the message and send it from there.";status.classList.remove("is-hidden");}
  window.location.href=url;
 });
});