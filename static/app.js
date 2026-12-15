/*
 * NEXORA front-end logic.
 * Loads wardrobe, belongings, events and tasks from the Flask API,
 * renders each module, and handles clicks without reloading the page.
 */
'use strict';

let imageSet = [];
async function loadWardrobe(){
  try{ const r = await fetch('/api/wardrobe'); if(r.ok){ imageSet = await r.json(); renderWardrobe(); } }
  catch(e){ document.getElementById('wardrobeGrid').innerHTML = '<div class="empty-state">Could not load the wardrobe from the server. Is the Flask app running?</div>'; }
}
let activeFilter = "all";
function renderWardrobe(){
  const grid=document.getElementById("wardrobeGrid"); if(!grid)return;
  const q=(document.getElementById("wardrobeSearch")?.value||"").toLowerCase();
  const c=document.getElementById("categoryFilter")?.value||"all";
  const col=document.getElementById("colourFilter")?.value||"all";
  // BUG FIX (v2.1): the API returns category/description, not cat/desc — the old
  // code filtered on x.cat, so picking a category showed nothing and cards read "undefined".
  const filtered=imageSet.filter(x=>(activeFilter==="all"||x.category===activeFilter)&&(c==="all"||x.category===c)&&(col==="all"||x.colour===col)&&(x.name+" "+x.category+" "+x.colour).toLowerCase().includes(q));
  document.getElementById("itemCount").textContent=imageSet.length;
  grid.innerHTML=filtered.map(x=>`<article class="item-card"><div class="item-image"><img loading="lazy" src="${x.image_url||x.img||''}" alt="${x.name}"><span class="item-badge">${x.image_url&&x.image_url.startsWith("/uploads/")?"YOUR PHOTO":"CATALOGUE EXAMPLE"}</span></div><div class="item-info"><b>${x.name}</b><small>${x.category} · ${x.colour}</small><small>${x.description||""}</small></div></article>`).join("")||'<div class="empty-state">No matching items. Try another search or category.</div>';
  grid.querySelectorAll("img").forEach(img=>img.addEventListener("error",()=>{img.parentElement.classList.add("image-fallback");img.remove();},{once:true}));
  grid.querySelectorAll(".item-card").forEach((card,index)=>{
    card.setAttribute("tabindex","0");
    card.setAttribute("role","button");
    card.setAttribute("aria-label","Open "+filtered[index].name);
    const open=()=>openWardrobeDetail(filtered[index]);
    card.addEventListener("click",open);
    card.addEventListener("keydown",e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();open();}});
  });
}
function go(page){document.querySelectorAll(".page").forEach(p=>p.classList.remove("active"));document.getElementById("page-"+page)?.classList.add("active");document.querySelectorAll(".nav-item").forEach(n=>n.classList.toggle("active",n.dataset.page===page));const label=document.querySelector(`.nav-item[data-page="${page}"]`)?.textContent.trim()||"Overview";document.getElementById("crumb").textContent=label;window.scrollTo({top:0,behavior:"smooth"});if(page==="wardrobe")renderWardrobe();}
document.querySelectorAll("[data-page]").forEach(b=>b.addEventListener("click",()=>go(b.dataset.page)));
document.querySelectorAll("[data-go]").forEach(b=>b.addEventListener("click",()=>go(b.dataset.go)));
document.querySelectorAll("[data-filter]").forEach(b=>b.addEventListener("click",()=>{activeFilter=b.dataset.filter;document.querySelectorAll(".pill").forEach(p=>p.classList.toggle("active",p===b));renderWardrobe();}));
["wardrobeSearch","categoryFilter","colourFilter"].forEach(id=>document.getElementById(id)?.addEventListener("input",renderWardrobe)); loadWardrobe();
const detailModal=document.getElementById("detailModal");
document.getElementById("closeDetail").onclick=()=>detailModal.classList.remove("open");
detailModal.addEventListener("click",e=>{if(e.target===detailModal)detailModal.classList.remove("open");});
function openWardrobeDetail(item){
  document.getElementById("detailContent").innerHTML=`<div class="detail-product"><img src="${item.image_url||item.img||""}" alt="${item.name}"><div><span class="tag lilac-tag">${item.category}</span><h2>${item.name}</h2><p class="muted">${item.colour} · ${item.description||""}</p><h4>Ways to style it</h4><ul><li>Pair it with one simple complementary piece.</li><li>Choose shoes that match the occasion and comfort needed.</li><li>Add one accessory rather than several competing details.</li></ul><p class="field-hint">${item.image_url&&item.image_url.startsWith("/uploads/")?"This is one of your own Quick Scan photos, saved in the database.":"This is a starter catalogue example. Quick Scan your own clothes to build outfits from them."}</p></div></div>`;
  detailModal.classList.add("open");
}
const modal=document.getElementById("itemModal");
document.getElementById("addItemBtn").onclick=()=>modal.classList.add("open");
document.getElementById("closeModal").onclick=()=>modal.classList.remove("open");
modal.addEventListener("click",e=>{if(e.target===modal)modal.classList.remove("open");});
document.getElementById("itemForm").onsubmit=async e=>{e.preventDefault();
  const body={name:document.getElementById("newName").value,category:document.getElementById("newCategory").value,colour:document.getElementById("newColour").value||"Not set",description:"Added manually"};
  const r=await fetch('/api/wardrobe',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  modal.classList.remove("open"); e.target.reset();
  if(r.ok){ await loadWardrobe(); } else { alert('Could not save the item.'); }};
const outfitIdeas = {
  "Wedding / Celebration": {
    title:"Polished celebration look", pieces:["A well-fitted shirt or elegant top","Tailored trousers or a coordinated traditional outfit","Clean dress shoes or polished flats","A watch and one understated accessory"],
    tip:"Choose one main colour and keep the remaining pieces complementary. Carry a light layer if the event continues into the evening.",
    img:"https://images.unsplash.com/photo-1515886657613-9f3515b0c78f?w=1000&q=85"
  },
  "Office": {
    title:"Smart everyday work look", pieces:["Crisp shirt or simple blouse","Tailored trousers","Loafers or clean formal shoes","Watch and structured bag"],
    tip:"Keep the palette calm and coordinated. Make sure the outfit is comfortable for a full day.",
    img:"https://images.unsplash.com/photo-1487222477894-8943e31ef7b2?w=1000&q=85"
  },
  "Casual outing": {
    title:"Relaxed casual look", pieces:["Plain T-shirt or casual shirt","Straight-fit jeans or relaxed trousers","Clean sneakers","Crossbody bag or simple watch"],
    tip:"Use one accent colour in your shoes or accessory so the outfit feels intentional without looking overdone.",
    img:"https://images.unsplash.com/photo-1529139574466-a303027c1d8b?w=1000&q=85"
  },
  "Formal meeting": {
    title:"Clean formal look", pieces:["Solid-colour shirt","Dark tailored trousers","Blazer if appropriate","Formal shoes and a simple watch"],
    tip:"Keep patterns subtle and check that the layers sit comfortably when seated and moving.",
    img:"https://images.unsplash.com/photo-1507679799987-c73779587ccf?w=1000&q=85"
  },
  "Travel day": {
    title:"Comfort-first travel look", pieces:["Breathable T-shirt or soft shirt","Comfortable trousers","Supportive sneakers","Light jacket and hands-free bag"],
    tip:"Choose easy layers and keep travel documents, phone and charger in an accessible pocket.",
    img:"https://images.unsplash.com/photo-1525507119028-ed4c629a60a3?w=1000&q=85"
  },
  "Outdoor party": {
    title:"Easy outdoor party look", pieces:["Breathable shirt or top","Comfortable chinos, jeans or a relaxed outfit","Walkable shoes","Sunglasses and a light layer"],
    tip:"Check the weather first. Choose shoes that work on grass or uneven ground, and bring a light layer for later.",
    img:"https://images.unsplash.com/photo-1529139574466-a303027c1d8b?w=1000&q=85"
  }
};
document.getElementById("generateLook").onclick=async ()=>{
  const occasion=document.getElementById("occasion").value;
  const style=document.getElementById("stylePreference").value;
  const colour=document.getElementById("colourMood").value;
  const setting=document.getElementById("styleSetting").value;
  const result=document.getElementById("lookResult");
  result.innerHTML='<div class="empty-state">Building your outfit from your saved wardrobe…</div>';
  try{
    const r=await fetch(`/api/style/outfit?occasion=${encodeURIComponent(occasion)}&style=${encodeURIComponent(style)}&colour=${encodeURIComponent(colour)}&setting=${encodeURIComponent(setting)}`);
    const d=await r.json();
    if(d.source==="wardrobe"){
      result.innerHTML=`<div class="outfit-board"><img class="outfit-hero-image" src="${d.img}" alt="Outfit for ${occasion}"><div class="outfit-board-copy"><span class="tag lilac-tag">${occasion} · FROM YOUR WARDROBE</span><h3>${d.title}</h3><p class="muted">Style: ${style} · Palette: ${colour} · Setting: ${setting}</p><h4>Your outfit — real saved items</h4><ul>${d.items.map(x=>`<li><b>${x.slot}:</b> ${x.name} (${x.category} · ${x.colour})</li>`).join("")}</ul>${d.missing.length?`<p class="field-hint">Missing: ${d.missing.join(", ")} — Quick Scan more clothes to complete the look.</p>`:""}<div class="style-tip"><b>Styling tip</b><p>${d.tip}</p></div><p class="field-hint">${d.note}</p></div></div>`;
    } else {
      result.innerHTML=`<div class="outfit-board"><img class="outfit-hero-image" src="${d.img}" alt="Outfit inspiration for ${occasion}"><div class="outfit-board-copy"><span class="tag lilac-tag">${occasion} · INSPIRATION ONLY</span><h3>${d.title}</h3><p class="muted">Style: ${style} · Palette: ${colour} · Setting: ${setting}</p><h4>What to wear</h4><ul>${d.pieces.map(x=>`<li>${x}</li>`).join("")}</ul><div class="style-tip"><b>Styling tip</b><p>${d.tip}</p></div><p class="field-hint">${d.note}</p></div></div>`;
    }
  }catch(e){ result.innerHTML='<div class="empty-state">Could not reach the server. Is the Flask app running?</div>'; }
};
let belongings=[];
async function loadBelongings(){
  try{ const r=await fetch('/api/belongings'); if(r.ok){ belongings=await r.json(); renderBelongings(); populateQuickLog(); } }catch(e){}
}
let belongingsFilter="all";
function renderBelongings(){
  const q=(document.getElementById("belongingSearch")?.value||"").toLowerCase();
  const matches=belongings.filter(x=>(belongingsFilter==="all"||x.room===belongingsFilter)&&(x.name+" "+x.place).toLowerCase().includes(q));
  document.getElementById("belongingResults").innerHTML=matches.length?matches.map((x,i)=>`<div class="location-result"><span class="location-pin">⌖</span><div><b>${x.name}</b><small>${x.place}</small></div><span class="tag blue-tag">Saved</span></div>`).join(""):'<div class="empty-state">No matching item yet. Add its name and storage place below, then search again.</div>';
}
document.getElementById("belongingSearch").addEventListener("input",renderBelongings);
document.querySelectorAll("[data-belonging-filter]").forEach(b=>b.onclick=()=>{
  belongingsFilter=b.dataset.belongingFilter;
  document.querySelectorAll("[data-belonging-filter]").forEach(x=>x.classList.toggle("active",x===b));
  renderBelongings();
});
document.getElementById("saveBelonging").onclick=async ()=>{
  const name=document.getElementById("belongingName").value.trim();
  const place=document.getElementById("belongingPlace").value.trim();
  if(!name||!place){alert("Please enter both the item name and its location.");return;}
  const r=await fetch('/api/belongings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name,place})});
  if(!r.ok){ const d=await r.json().catch(()=>({})); alert(d.error||'Could not save.'); return; }
  document.getElementById("belongingName").value="";
  document.getElementById("belongingPlace").value="";
  belongingsFilter="all";
  document.querySelectorAll("[data-belonging-filter]").forEach(x=>x.classList.toggle("active",x.dataset.belongingFilter==="all"));
  await loadBelongings(); await loadTimeline(); await loadReminders();
};
loadBelongings();

const partyPlanButton=document.getElementById("buildPartyPlan");
partyPlanButton.onclick=()=>{
  const date=document.getElementById("partyDate").value;
  const time=document.getElementById("partyTime").value||"17:00";
  const guests=Math.max(1,Number(document.getElementById("guestCount").value)||15);
  const location=document.getElementById("partyLocation").value.trim()||"your chosen outdoor space";
  const budget=document.getElementById("partyBudget").value;
  const theme=document.getElementById("partyTheme").value;
  const food=document.getElementById("partyFood").value.trim()||"A mix of snacks, main food and drinks";
  const dateText=date?new Date(date+"T12:00:00").toLocaleDateString(undefined,{weekday:"long",day:"numeric",month:"long",year:"numeric"}):"Date to be confirmed";
  const checklist=[
    ["Confirm the venue and a rain backup", "Check access, shade, seating, lighting and whether permission is needed."],
    [`Prepare a guest list for about ${guests} people`, "Add names, contact details, invitations sent and RSVP status."],
    ["Send invitations", "Include date, start time, full location, dress note and RSVP deadline."],
    ["Plan food and drinks", `Plan quantities for ${guests} guests. Notes: ${food}. Ask guests about allergies and dietary needs.`],
    ["Arrange seating and comfort", "Provide enough seats, shade, water, accessible paths and a place for rubbish/recycling."],
    ["Choose decorations and music", `Keep the setup aligned with: ${theme}. Secure decorations safely for outdoor conditions.`],
    ["Check weather and practical details", "Recheck the forecast, lighting, noise rules, transport and the indoor backup."],
    ["Prepare a clean-up plan", "Keep bags, recycling containers and a small clean-up kit ready."]
  ];
  const timeline=[
    ["1 week before","Confirm guest numbers, venue, invitations, menu and supplies."],
    ["2 days before","Buy non-perishable supplies, confirm helpers and check the forecast."],
    ["Party day · 3 hours before","Set up tables, seating, shade, decorations and waste stations."],
    ["Party day · 1 hour before","Arrange food safely, chill drinks, test music and welcome area."],
    ["At the end","Pack leftovers safely, collect belongings and tidy the venue."]
  ];
  const guestRows=Array.from({length:Math.min(guests,12)},(_,i)=>`<tr><td>Guest ${i+1}</td><td><input placeholder="Name"></td><td><select><option>Invite</option><option>Sent</option><option>Confirmed</option><option>Unable</option></select></td></tr>`).join("");
  document.getElementById("partyPlanOutput").innerHTML=`
    <div class="party-summary"><span class="tag lilac-tag">${theme}</span><h3>Your party plan is ready</h3><p><b>${dateText}</b> · ${time} · ${guests} guests · ${location}</p>${budget?`<p>Planning budget: ${Number(budget).toLocaleString()}</p>`:""}<p>Food notes: ${food}</p></div>
    <div class="party-output-grid"><section><h4>Preparation checklist</h4>${checklist.map((x,i)=>`<label class="party-check"><input type="checkbox"><span><b>${i+1}. ${x[0]}</b><small>${x[1]}</small></span></label>`).join("")}</section>
    <section><h4>Event timeline</h4>${timeline.map(x=>`<div class="timeline-step"><b>${x[0]}</b><p>${x[1]}</p></div>`).join("")}<h4>Starter shopping list</h4><ul><li>Food and drinks for ${guests}</li><li>Plates, cups, napkins and serving tools</li><li>Seating, shade and lighting essentials</li><li>Decorations suited to the theme</li><li>Water, first-aid basics and clean-up bags</li></ul></section></div>
    <section class="guest-tracker"><h4>Guest list & RSVP tracker</h4><p class="field-hint">Add names and update each RSVP status. Up to 12 blank rows are shown here; add more by using the guest list in your own notes for larger groups.</p><div class="table-scroll"><table><thead><tr><th>#</th><th>Guest name</th><th>RSVP</th></tr></thead><tbody>${guestRows}</tbody></table></div></section>`;
  document.getElementById("partyPlanOutput").scrollIntoView({behavior:"smooth",block:"start"});
};

document.getElementById("createTrip").onclick=()=>{
  const dest=(document.getElementById("tripDestination")?.value||"").trim()||"your trip";
  const dep=document.getElementById("tripDepart")?.value, ret=document.getElementById("tripReturn")?.value;
  const type=document.getElementById("tripType")?.value||"Leisure";
  let days=1;
  if(dep&&ret){ days=Math.max(1, Math.round((new Date(ret+"T12:00:00")-new Date(dep+"T12:00:00"))/86400000)+1); }
  const tops=Math.max(1, days), bottoms=Math.max(1, Math.ceil(days/2));
  const items=[`Tops — ${tops} (one per day)`, `Bottoms — ${bottoms}`, `Underwear & socks — ${days} sets`, "Nightwear", "Footwear — comfortable pair", "Toiletries", "Phone and charger", "Travel documents & ID", "Medicines / personal essentials"];
  const extras={"Work":["Formal shirt / blazer","Laptop + charger","Work documents","Notebook & pen"],"Adventure":["Hiking / sports shoes","Sunscreen & cap","Water bottle","First-aid kit"],"Family visit":["Gifts for family","Snacks for the journey","Comfortable clothes for home"],"Leisure":["Sunglasses","Swimwear (if needed)","Camera / book for downtime"]};
  (extras[type]||[]).forEach(x=>items.push(x));
  document.getElementById("packingList").innerHTML=`<h3 class="checklist-title">Your packing checklist — ${dest} · ${days} day${days===1?"":"s"} · ${type}</h3>`+items.map(x=>`<label class="task"><input type="checkbox">${x}</label>`).join("");
};
async function loadTasks(){ try{ const r=await fetch('/api/tasks'); if(!r.ok) return; const ts=await r.json();
  document.getElementById("taskList").innerHTML = ts.map(t=>`<label class="task"><input type="checkbox" data-task="${t.id}" ${t.done?'checked':''}> ${t.title} <small>${t.priority||'Normal'} priority${t.done?' · Done':''}</small></label>`).join('') || '<div class="empty-state">No tasks yet.</div>';
  document.querySelectorAll('[data-task]').forEach(cb=>cb.onchange=async ()=>{ await fetch('/api/tasks/'+cb.dataset.task+'/toggle',{method:'POST'}); await loadTasks(); await loadStats(); });
  }catch(e){} }
document.getElementById("addTask").onclick=async ()=>{const input=document.getElementById("taskInput"),v=input.value.trim();if(!v)return;
  await fetch('/api/tasks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({title:v})}); input.value=""; await loadTasks(); await loadStats();};
async function loadStats(){ try{ const r=await fetch('/api/stats'); if(!r.ok) return; const d=await r.json();
  const set=(id,v)=>{const el=document.getElementById(id); if(el) el.textContent=v;};
  set('statWardrobe', d.wardrobe_items+'+'); set('statEvents', String(d.upcoming_events).padStart(2,'0'));
  set('statTasks', String(d.open_tasks).padStart(2,'0')); set('statBelongings', d.belongings);
  }catch(e){} }
loadEvents(); loadTasks(); loadStats();
document.getElementById("addShopping").onclick=()=>{const input=document.getElementById("shoppingInput"),v=input.value.trim();if(!v)return;const d=document.createElement("div");d.className="event-line";d.innerHTML='<div class="stat-icon lavender">♡</div>';const info=document.createElement("div"),b=document.createElement("b"),s=document.createElement("small");b.textContent=v;s.textContent="Added to your demo wishlist";info.append(b,s);const tag=document.createElement("span");tag.className="tag blue-tag";tag.textContent="Planned";d.append(info,tag);document.getElementById("shoppingItems").append(d);input.value="";};
async function loadEvents(){ try{ const r=await fetch('/api/events'); if(!r.ok) return; const ev=await r.json();
  document.getElementById("eventList").innerHTML = ev.map(e=>`<div class="event-line"><div class="date-tile"><b>${(e.event_date||'--').slice(8,10)||'•'}</b><small>${(e.event_date||'').slice(5,7)||'NEW'}</small></div><div><b>${e.title}</b><small>${e.details||e.event_date||'Added just now'}</small></div><span class="tag lilac-tag">${e.tag||'Personal'}</span></div>`).join('') || '<div class="empty-state">No events yet.</div>';
  const dash=document.getElementById("dashboardComingUp");
  if(dash){ const lines=dash.querySelectorAll(".event-line"); lines.forEach((el,i)=>{ if(ev[i]){ el.querySelector("b").textContent=ev[i].title; el.querySelector("small").textContent=(ev[i].details||ev[i].event_date||""); } }); }
  }catch(e){} }
document.getElementById("addEvent").onclick=async ()=>{const title=prompt("What is the event called?");if(!title?.trim())return;
  await fetch('/api/events',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({title:title.trim()})}); await loadEvents(); await loadStats();};
async function sendMessage(message){const box=document.getElementById("chatMessages"),u=document.createElement("div");u.className="user-message";u.textContent=message;box.append(u);const typing=document.createElement("div");typing.className="bot-message typing";typing.textContent="NEXORA is thinking…";box.append(typing);box.scrollTop=box.scrollHeight;try{const response=await fetch("/api/assistant",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message})});if(!response.ok)throw new Error("Assistant endpoint returned "+response.status);const data=await response.json();typing.classList.remove("typing");typing.textContent=data.reply||"I couldn't prepare a reply. Please try again.";}catch(error){typing.classList.remove("typing");typing.textContent="I couldn't connect to NEXORA just now. Check that the website's Python app is running, then refresh the page and try again.";}box.scrollTop=box.scrollHeight;}
document.getElementById("chatForm").onsubmit=e=>{e.preventDefault();const input=document.getElementById("chatInput");if(input.value.trim()){sendMessage(input.value.trim());input.value="";}};
document.querySelectorAll(".suggestions button").forEach(b=>b.onclick=()=>sendMessage(b.textContent));


// Optional browser speech-to-text. The user reviews the transcript before sending.
const voiceBtn = document.getElementById("voiceBtn");
const voiceStatus = document.getElementById("voiceStatus");
const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
let recognition = null;
let isListening = false;
if (voiceBtn) {
  if (!SpeechRecognition) {
    voiceBtn.addEventListener("click", () => {
      voiceStatus.textContent = "Voice input is not supported in this browser. Try a recent version of Chrome or Edge, or type your message.";
    });
  } else {
    recognition = new SpeechRecognition();
    recognition.lang = "en-IN";
    recognition.continuous = false;
    recognition.interimResults = true;
    recognition.onstart = () => {
      isListening = true;
      voiceBtn.classList.add("listening");
      voiceBtn.setAttribute("aria-label", "Stop voice input");
      voiceStatus.textContent = "Listening… speak now. Tap the microphone again to stop.";
    };
    recognition.onresult = event => {
      let transcript = "";
      for (let i = event.resultIndex; i < event.results.length; i++) {
        transcript += event.results[i][0].transcript;
      }
      document.getElementById("chatInput").value = transcript;
      voiceStatus.textContent = "Transcript added. Review it, then press Send.";
    };
    recognition.onerror = event => {
      const messages = {
        "not-allowed": "Microphone permission was blocked. Allow microphone access in your browser settings and try again.",
        "no-speech": "No speech was detected. Tap the microphone and try again.",
        "audio-capture": "No microphone was found. Check your microphone connection."
      };
      voiceStatus.textContent = messages[event.error] || "Voice input stopped. You can type your message instead.";
    };
    recognition.onend = () => {
      isListening = false;
      voiceBtn.classList.remove("listening");
      voiceBtn.setAttribute("aria-label", "Speak to NEXORA");
      if (voiceStatus.textContent.startsWith("Listening")) voiceStatus.textContent = "Voice input finished. Review the text, then press Send.";
    };
    voiceBtn.addEventListener("click", () => {
      if (isListening) recognition.stop();
      else {
        try { recognition.start(); }
        catch (error) { voiceStatus.textContent = "Voice input is already starting. Please wait a moment."; }
      }
    });
  }
}


/* ================= Home Manager (v2.1: now backed by SQLite) ================= */
async function loadHome(){
  try{ const r=await fetch("/api/home"); if(!r.ok) return; const items=await r.json();
    const render=(kind, elId)=>{
      const box=document.getElementById(elId); if(!box) return;
      const list=items.filter(i=>i.kind===kind);
      box.innerHTML=list.length?list.map(i=>`<label class="task"><input type="checkbox" data-home="${i.id}" ${i.done?"checked":""}> ${i.name} <small>${[i.detail, i.due_date?("due "+i.due_date):""].filter(Boolean).join(" · ")||""}${i.done?" · Done":""}</small></label>`).join(""):'<p class="muted">Nothing here yet.</p>';
    };
    render("grocery","homeGrocery"); render("maintenance","homeMaintenance"); render("renewal","homeRenewal");
    document.querySelectorAll("[data-home]").forEach(cb=>cb.onchange=async ()=>{ await fetch("/api/home/"+cb.dataset.home+"/toggle",{method:"POST"}); await loadHome(); });
  }catch(e){}
}
async function addHome(kind, name, detail, due){
  if(!name) return;
  await fetch("/api/home",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({kind, name, detail:detail||"", due_date:due||""})});
  await loadHome();
}
const _g=document.getElementById("addGrocery"); if(_g) _g.onclick=async ()=>{ await addHome("grocery", document.getElementById("homeGroceryName").value.trim(), document.getElementById("homeGroceryDetail").value.trim(), ""); document.getElementById("homeGroceryName").value=""; document.getElementById("homeGroceryDetail").value=""; };
const _m=document.getElementById("addMaintenance"); if(_m) _m.onclick=async ()=>{ await addHome("maintenance", document.getElementById("homeMaintName").value.trim(), "Service / repair", document.getElementById("homeMaintDate").value); document.getElementById("homeMaintName").value=""; document.getElementById("homeMaintDate").value=""; };
const _r=document.getElementById("addRenewal"); if(_r) _r.onclick=async ()=>{ await addHome("renewal", document.getElementById("homeRenewalName").value.trim(), "Renewal", document.getElementById("homeRenewalDate").value); document.getElementById("homeRenewalName").value=""; document.getElementById("homeRenewalDate").value=""; };
loadHome();

/* ================= NEXORA v2: Quick Scan Wardrobe + Smart Finder ================= */
let scanBatch = [];
const CATEGORIES = ["Tops","Bottoms","Outerwear","Dresses","Shoes","Bags","Accessories"];
const COLOURS = ["White","Black","Blue","Brown","Neutral","Green","Red","Grey"];
const RECENT_PLACES = ["Bedroom · Bedside table","Bedroom · Top drawer","Bedroom · Wardrobe shelf","Study room · Desk drawer","Study room · Desk organiser","Home office · Key hook","Home office · Document folder","Living room · Coffee table","Kitchen · Counter","Near the door · Bag"];

function scanStatus(msg, isError){
  const el = document.getElementById("scanStatus"); if(!el) return;
  el.textContent = msg; el.style.color = isError ? "#c34e58" : "#625d78";
}
function renderScanReview(){
  const box = document.getElementById("scanReview"); if(!box) return;
  if(!scanBatch.length){ box.innerHTML = ""; return; }
  const ok = scanBatch.filter(i=>!i.error);
  box.innerHTML = `<div class="scan-review-head"><h3>Review ${ok.length} item${ok.length===1?"":"s"} — fix anything, untick to skip</h3>
    <button class="primary-btn" id="saveAllScan">✓ Save all ${ok.length} items</button></div>
    <div class="scan-grid">` + scanBatch.map((it,i)=> it.error
      ? `<div class="scan-card scan-error"><b>${it.filename}</b><small>${it.error}</small></div>`
      : `<div class="scan-card"><label class="scan-check"><input type="checkbox" data-scan-keep="${i}" checked> Keep</label>
        <img src="${it.image_url}" alt="${it.name}">
        <input data-scan-name="${i}" value="${it.name.replace(/"/g,'&quot;')}">
        <select data-scan-cat="${i}">${CATEGORIES.map(c=>`<option ${c===it.category?'selected':''}>${c}</option>`).join('')}</select>
        <select data-scan-col="${i}">${COLOURS.map(c=>`<option ${c===it.colour?'selected':''}>${c}</option>`).join('')}</select>
        <small>Auto-detected · ${Math.round(it.confidence*100)}% confident · ${it.filename}</small></div>`).join("") + `</div>
    <p class="field-hint">Honest limit: one photo = one item. A shelf photo is tagged as a single item — photograph items separately to add them separately.</p>`;
  document.getElementById("saveAllScan").onclick = saveScanBatch;
}
async function handleScanFiles(fileList){
  const files = [...fileList].filter(f=>f.type.startsWith("image/"));
  if(!files.length){ scanStatus("Please choose image files (JPG / PNG / WebP).", true); return; }
  scanStatus(`Scanning ${files.length} photo${files.length===1?"":"s"} — detecting category and colour…`);
  const fd = new FormData(); files.forEach(f=>fd.append("photos", f));
  try{
    const r = await fetch("/api/wardrobe/bulk-upload", {method:"POST", body:fd});
    const d = await r.json();
    if(!r.ok){ scanStatus(d.error || "Upload failed.", true); return; }
    scanBatch = d.items;
    scanStatus(`Detected ${d.count} item${d.count===1?"":"s"}. Review below, then save them all in one click.`);
    renderScanReview();
    document.getElementById("scanReview").scrollIntoView({behavior:"smooth", block:"nearest"});
  }catch(e){ scanStatus("Could not reach the server. Is the Flask app running?", true); }
}
async function saveScanBatch(){
  const items = scanBatch.map((it,i)=>{
    if(it.error) return null;
    const keep = document.querySelector(`[data-scan-keep="${i}"]`);
    if(keep && !keep.checked) return null;
    return { image_path: it.image_path,
      name: (document.querySelector(`[data-scan-name="${i}"]`)?.value || it.name).trim(),
      category: document.querySelector(`[data-scan-cat="${i}"]`)?.value || it.category,
      colour: document.querySelector(`[data-scan-col="${i}"]`)?.value || it.colour,
      description: "Added by Quick Scan" };
  }).filter(Boolean);
  if(!items.length){ scanStatus("Nothing selected to save.", true); return; }
  const r = await fetch("/api/wardrobe/bulk-save", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({items})});
  const d = await r.json();
  if(r.ok){ scanStatus(`✓ Saved ${d.saved} item${d.saved===1?"":"s"} to your wardrobe. They will still be there after a restart.`); scanBatch=[]; renderScanReview(); await loadWardrobe(); await loadStats(); go("wardrobe"); }
  else scanStatus(d.error || "Save failed.", true);
}
["scanFiles","scanCamera"].forEach(id=>{
  const el=document.getElementById(id); if(el) el.addEventListener("change", ()=>{ if(el.files.length) handleScanFiles(el.files); el.value=""; });
});
const drop = document.getElementById("scanDrop");
if(drop){
  ["dragover","dragenter"].forEach(ev=>drop.addEventListener(ev, e=>{e.preventDefault(); drop.classList.add("drag-over");}));
  ["dragleave","drop"].forEach(ev=>drop.addEventListener(ev, e=>{e.preventDefault(); drop.classList.remove("drag-over");}));
  drop.addEventListener("drop", e=>{ if(e.dataTransfer.files.length) handleScanFiles(e.dataTransfer.files); });
}

/* ---- Smart Belongings Finder ---- */
function populateQuickLog(){
  const sel = document.getElementById("quickLogItem"); if(!sel) return;
  sel.innerHTML = belongings.map(b=>`<option value="${b.name}">${b.name}</option>`).join("") +
    `<option value="__new__">+ A new item…</option>`;
  const chips = document.getElementById("quickLogChips"); if(!chips) return;
  chips.innerHTML = RECENT_PLACES.map(pl=>`<button class="pill place-chip" data-place="${pl}">${pl}</button>`).join("");
  chips.querySelectorAll(".place-chip").forEach(ch=>ch.onclick=()=>{
    chips.querySelectorAll(".place-chip").forEach(x=>x.classList.remove("active"));
    ch.classList.add("active");
    document.getElementById("quickLogPlace").value = ch.dataset.place;
  });
}
async function quickLog(){
  const sel = document.getElementById("quickLogItem");
  let name = sel ? sel.value : "";
  const place = document.getElementById("quickLogPlace").value.trim();
  const context = document.getElementById("quickLogContext").value.trim() || "Put down";
  const status = document.getElementById("quickLogStatus");
  if(name === "__new__"){ name = prompt("What item is this?") || ""; if(!name.trim()) return; }
  if(!name || !place){ if(status) status.textContent = "Pick an item and tap a place chip (or type a place)."; return; }
  const r = await fetch("/api/belongings/log", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({name, place, context})});
  if(r.ok){ if(status) status.textContent = `✓ Logged: ${name} → ${place}. NEXORA will remember this next time you ask.`;
    document.getElementById("quickLogPlace").value=""; document.getElementById("quickLogContext").value="";
    await loadBelongings(); await loadTimeline(); await loadReminders(); }
  else { const d=await r.json().catch(()=>({})); if(status) status.textContent = d.error || "Could not log it."; }
}
const qlBtn = document.getElementById("quickLogBtn"); if(qlBtn) qlBtn.onclick = quickLog;

async function predict(){
  const name = document.getElementById("predictInput").value.trim();
  const box = document.getElementById("predictResults"); if(!box) return;
  if(!name){ box.innerHTML = '<div class="empty-state">Type an item name first — e.g. charger.</div>'; return; }
  box.innerHTML = '<div class="empty-state">Thinking… checking where you usually keep it.</div>';
  try{
    const r = await fetch("/api/belongings/suggest?name=" + encodeURIComponent(name));
    const d = await r.json();
    if(!d.found){ box.innerHTML = `<div class="predict-card"><b>${d.message}</b></div>`; return; }
    box.innerHTML = `<p class="field-hint"><b>${d.item}</b> — last seen ${d.last_seen ? new Date(d.last_seen).toLocaleString() : "unknown"}. Top guesses:</p>` +
      d.suggestions.map((s,i)=>`<div class="predict-card"><span class="predict-rank">${i+1}</span><div><b>${s.place}</b><small>${s.room} · ${s.reason}</small></div><span class="predict-pct">${s.confidence}%</span><div class="predict-bar"><i style="width:${s.confidence}%"></i></div></div>`).join("");
  }catch(e){ box.innerHTML = '<div class="empty-state">Could not reach the server.</div>'; }
}
const predBtn = document.getElementById("predictBtn"); if(predBtn) predBtn.onclick = predict;
const predInput = document.getElementById("predictInput");
if(predInput) predInput.addEventListener("keydown", e=>{ if(e.key==="Enter"){ e.preventDefault(); predict(); }});

async function lostSearch(){
  const name = document.getElementById("lostName").value.trim();
  const when = document.getElementById("lostWhen").value.trim();
  const where = document.getElementById("lostWhere").value.trim();
  const box = document.getElementById("lostResults"); if(!box) return;
  if(!name){ box.innerHTML = '<div class="empty-state">Tell NEXORA what you lost first.</div>'; return; }
  box.innerHTML = '<div class="empty-state">Working out where to look first…</div>';
  try{
    const r = await fetch("/api/belongings/lost", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({name, when_last_used:when, where_last_used:where, activity:where})});
    const d = await r.json();
    box.innerHTML = `<h4>Check these places first — ${d.item}</h4>` +
      d.places.map((p,i)=>`<div class="predict-card"><span class="predict-rank">${i+1}</span><div><b>${p.place}</b><small>${p.reason}</small></div><span class="predict-pct">${p.confidence}%</span></div>`).join("") +
      `<h4>Search checklist</h4><ol class="lost-checklist">` + d.checklist.map(c=>`<li>${c}</li>`).join("") + `</ol>`;
  }catch(e){ box.innerHTML = '<div class="empty-state">Could not reach the server.</div>'; }
}
const lostBtn = document.getElementById("lostBtn"); if(lostBtn) lostBtn.onclick = lostSearch;

async function loadTimeline(){
  const box = document.getElementById("timelineList"); if(!box) return;
  try{ const r=await fetch("/api/belongings/timeline?limit=10"); const logs=await r.json();
    box.innerHTML = logs.length ? logs.map(l=>`<div class="timeline-row"><span>🕘</span><div><b>${l.name}</b><small>${l.place} · ${l.context||""}</small></div><small>${new Date(l.logged_at).toLocaleString()}</small></div>`).join("") : '<p class="muted">No logs yet — use One-tap log above.</p>';
  }catch(e){}
}
async function loadReminders(){
  const box = document.getElementById("remindersList"); if(!box) return;
  try{ const r=await fetch("/api/belongings/reminders"); const items=await r.json();
    box.innerHTML = items.length ? items.map(i=>`<div class="reminder-card">⚠️ ${i.reminder}</div>`).join("") : '<p class="muted">Nothing is out right now.</p>';
  }catch(e){}
}
loadTimeline(); loadReminders();
