import {useEffect,useState} from 'react'
import {MapContainer,TileLayer,Marker,Popup,Polyline} from 'react-leaflet'
import L from 'leaflet'
import {api,post,inr,API_BASE,detectMyLocation,getSavedLocation} from '../api'
import {Card} from './Planner'
const icon=L.icon({iconUrl:'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',iconSize:[25,41],iconAnchor:[12,41],shadowUrl:'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png'})

export function DestinationsPage(){
  const [list,setList]=useState<any[]>([]); const [q,setQ]=useState('')
  useEffect(()=>{api('/api/destinations'+(q?`?q=${encodeURIComponent(q)}`:'' ).replace('?q=','?q=')).then(setList).catch(()=>{})},[q])
  return <div><h1 className="text-3xl font-extrabold mb-4">Explore Destinations</h1>
    <input value={q} onChange={e=>setQ(e.target.value)} placeholder="Search beach, heritage, adventure…" className="border rounded-full px-5 py-3 w-full max-w-md dark:bg-slate-800 dark:border-slate-600 mb-6"/>
    <div className="grid md:grid-cols-3 gap-5">{list.map(d=><div key={d.id} className="bg-white dark:bg-slate-800 rounded-3xl shadow p-5"><h3 className="text-xl font-extrabold">{d.name}</h3><p className="text-sm text-slate-500">{d.country} • best months {d.best_months.join(', ')}</p><p className="text-sm mt-2">{d.description}</p><div className="flex gap-1 flex-wrap mt-3">{d.suitable_for.map((s:string)=><span key={s} className="text-xs bg-sky-50 dark:bg-slate-700 px-2 py-1 rounded-full">{s}</span>)}</div></div>)}</div></div>
}

export function FinderPage(){
  const savedLoc=getSavedLocation()
  const [dest,setDest]=useState('jaipur'); const [origin,setOrigin]=useState(savedLoc?.city||'Delhi'); const [origins,setOrigins]=useState<string[]>([])
  const [hotels,setHotels]=useState<any[]>([]); const [trans,setTrans]=useState<any[]>([])
  const [live,setLive]=useState<any>(null); const [liveBusy,setLiveBusy]=useState(false); const [locBusy,setLocBusy]=useState(false)
  useEffect(()=>{api('/api/origins').then((list:string[])=>setOrigins(savedLoc?.city && !list.includes(savedLoc.city)?[savedLoc.city,...list]:list)).catch(()=>{})},[])
  useEffect(()=>{api(`/api/hotels?destination_id=${dest}`).then(setHotels).catch(()=>{}); api(`/api/transport?destination_id=${dest}&origin=${encodeURIComponent(origin)}`).then(setTrans).catch(()=>{})},[dest,origin])
  async function useMyLoc(){ setLocBusy(true); try{ const loc=await detectMyLocation(); setOrigins(p=>p.includes(loc.city)?p:[loc.city,...p]); setOrigin(loc.city) }catch{} finally{ setLocBusy(false) } }
  const inp="border rounded-xl px-3 py-2 dark:bg-slate-800 dark:border-slate-600"
  return <div><h1 className="text-3xl font-extrabold mb-4">Transportation &amp; Hotel Finder</h1>
    <p className="text-sm text-amber-600 mb-4">⚠️ Prices are distance/tier-based estimates/sample data (is_estimated) — not live availability. Verify before booking.</p>
    <div className="flex gap-3 mb-6 flex-wrap"><select className={inp} value={dest} onChange={e=>setDest(e.target.value)}>{['jaipur','manali','goa','alleppey','ladakh','paris','bali','dubai','kyoto','udaipur','maldives','rishikesh'].map(x=><option key={x} value={x}>{x}</option>)}</select>
    <select className={inp} value={origin} onChange={e=>setOrigin(e.target.value)}>{origins.map(o=><option key={o}>{o}</option>)}</select>
    <button type="button" disabled={locBusy} onClick={useMyLoc} className="bg-slate-100 hover:bg-slate-200 dark:bg-slate-700 px-4 py-2 rounded-xl text-sm font-bold">{locBusy?'Locating…':'📍 My Location'}</button>
    <button disabled={liveBusy} onClick={async()=>{setLiveBusy(true); try{setLive(await api(`/api/live/check?destination_id=${dest}&origin=${encodeURIComponent(origin)}`))}catch(e:any){setLive({error:String(e.message||e)})} finally{setLiveBusy(false)}}} className="bg-emerald-600 disabled:opacity-50 text-white px-5 py-2 rounded-xl font-bold">{liveBusy?'Fetching live…':'🔴 Check LIVE prices & hotels'}</button></div>
    {live&&<div className="mb-6"><Card title="🔴 Live check results">
      {live.error?<p className="text-rose-600 text-sm">{live.error}</p>:<>
      <p className="text-sm"><b>Hotels source:</b> {live.hotels_live?.source} • fetched {live.hotels_live?.fetched_at}</p>
      <div className="grid md:grid-cols-3 gap-2 mt-2">{(live.hotels_live?.hotels||[]).slice(0,6).map((h:any)=><div key={h.name} className="border rounded-xl p-3 dark:border-slate-700 text-sm"><b>{h.name}</b><div className="text-xs text-slate-500">{h.distance_from_destination_center_km} km from centre{h.stars?` • ⭐${h.stars}`:''}{h.internet?` • internet: ${h.internet}`:''}</div>{h.website&&<a className="text-sky-600 text-xs font-bold" href={h.website} target="_blank" rel="noreferrer">Official website ↗</a>}</div>)}</div>
      {!live.hotels_live?.hotels?.length&&<p className="text-sm text-slate-500 mt-1">{live.hotels_live?.note}</p>}
      <p className="text-sm mt-3"><b>Flights source:</b> {live.flights?.source} {live.flights?.is_estimated?'(estimate — live fares on partner links below)':''}</p>
      {live.flights?.offers?.length>0&&live.flights.offers.map((o:any,i:number)=><p key={i} className="text-sm">✈️ {o.price||o.price_total} {o.currency||''} — {o.airline||o.validating_airline||''}</p>)}
      <div className="flex flex-wrap gap-2 mt-3">{(live.booking_links?.links||[]).map((l:any)=><a key={l.provider} href={l.url} target="_blank" rel="noreferrer" title={l.note} className="text-xs bg-sky-600 text-white px-3 py-2 rounded-full font-bold">{l.provider} ↗</a>)}</div>
      <p className="text-xs text-slate-400 mt-1">{live.booking_links?.note}</p></>}</Card></div>}
    <div className="grid lg:grid-cols-2 gap-6">
      <Card title="🚆 Flight / Train / Bus / Car">{trans.map((t:any)=><div key={t.mode} className="flex justify-between border-b py-3 dark:border-slate-700"><span><b>{t.mode}</b><div className="text-xs text-slate-500">{t.duration_hours}h • {t.distance_km} km • {t.departure}</div></span><b>{inr(t.price_per_person_inr)}/person</b></div>)}</Card>
      <Card title="🏨 Hotels">{hotels.slice(0,8).map((h:any)=><div key={h.id} className="flex justify-between border-b py-3 dark:border-slate-700"><span><b>{h.name}</b> <span className="text-xs uppercase">{h.category}</span><div className="text-xs text-slate-500">⭐ {h.rating} • {h.amenities.join(', ')}</div></span><b>{inr(h.price_per_night_inr)}/night</b></div>)}</Card>
    </div></div>
}

export function MapPage({trip,setTrip}:{trip:any,setTrip?:(t:any)=>void}){
  const [list,setList]=useState<any[]>([]); const [day,setDay]=useState(1); const [msg,setMsg]=useState(''); const [realRoute,setRealRoute]=useState<any>(null)
  useEffect(()=>{api('/api/destinations').then(setList).catch(()=>{})},[])
  const dest=trip?.destination||list[0]
  const center=dest?[dest.lat,dest.lng]:[26.9,75.78]
  const points=trip?.itinerary?.flatMap((d:any)=>d.all_attractions||[])||[]
  const dayObj=(trip?.itinerary||[]).find((d:any)=>d.day===day)
  const dayPoints=dayObj?dayObj.all_attractions||[]:[]
  const hotel=trip?.selected_hotel
  const line:[number,number][]=[]
  if(hotel) line.push([hotel.lat,hotel.lng])
  dayPoints.forEach((p:any)=>line.push([p.lat,p.lng]))
  const fallbackLine=list.slice(0,6).map((d:any)=>[d.lat,d.lng] as [number,number])
  function addToDay(a:any){
    if(!trip||!setTrip) return
    const updated={...trip,itinerary:trip.itinerary.map((d:any)=>d.day!==day?d:{...d,all_attractions:[...d.all_attractions,a]})}
    setTrip(updated); localStorage.setItem('tg_last_trip',JSON.stringify(updated)); setMsg(`${a.name} added to Day ${day} ✓`)
  }
  function distFromHotel(a:any){ if(!hotel) return null; const R=6371,rad=(x:number)=>x*Math.PI/180; const dLat=rad(a.lat-hotel.lat),dLon=rad(a.lng-hotel.lng); const h=Math.sin(dLat/2)**2+Math.cos(rad(hotel.lat))*Math.cos(rad(a.lat))*Math.sin(dLon/2)**2; return (2*R*Math.asin(Math.sqrt(h))).toFixed(1) }
  useEffect(()=>{ setRealRoute(null); if(line.length<2) return;
    const pts=line.map((p:any)=>`${p[0]},${p[1]}`).join(';');
    api(`/api/routes/route?points=${encodeURIComponent(pts)}`).then(setRealRoute).catch(()=>{})
  },[day, JSON.stringify(points.map((p:any)=>p.name))])
  return <div><h1 className="text-3xl font-extrabold mb-2">Interactive Travel Map</h1><p className="text-slate-500 mb-4">OpenStreetMap via Leaflet • hotel &amp; attractions from your plan, day-wise route polyline, click a nearby place to add it to a day.</p>
    {trip&&<div className="flex gap-2 mb-3 flex-wrap items-center"><span className="font-bold text-sm">Route day:</span>{(trip.itinerary||[]).map((d:any)=><button key={d.day} onClick={()=>setDay(d.day)} className={`px-3 py-1.5 rounded-full text-sm font-bold ${day===d.day?'bg-sky-600 text-white':'bg-white dark:bg-slate-800 border dark:border-slate-600'}`}>Day {d.day}</button>)}
    <span className="text-sm text-slate-500">{(dayObj?.legs||[]).map((l:any)=>`${l.from_} → ${l.to}: ${l.distance_km} km`).join('  •  ')}</span></div>}
    {msg&&<div className="bg-emerald-50 text-emerald-700 p-2 rounded-xl mb-3 text-sm">{msg}</div>}
    <div className="h-[520px]"><MapContainer center={center as any} zoom={trip?11:3} scrollWheelZoom className="h-full w-full">
      <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" attribution="© OpenStreetMap contributors"/>
      {hotel&&<Marker position={[hotel.lat,hotel.lng]} icon={icon}><Popup>🏨 {hotel.name}<br/>{hotel.category} • ⭐ {hotel.rating}</Popup></Marker>}
      {(trip?.food_recommendations||[]).map((r:any)=><Marker key={r.name} position={[r.lat,r.lng]} icon={icon}><Popup>🍽️ {r.name}<br/>{r.cuisine} • ~₹{r.avg_cost_per_person_inr}/person</Popup></Marker>)}
      {points.map((p:any)=><Marker key={p.name} position={[p.lat,p.lng]} icon={icon}><Popup>📍 {p.name}<br/>{p.duration_hours}h • ticket ₹{p.ticket_cost_inr}{distFromHotel(p)?<><br/>{distFromHotel(p)} km from hotel</>:null}</Popup></Marker>)}
      {!trip&&list.map((d:any)=><Marker key={d.id} position={[d.lat,d.lng]} icon={icon}><Popup>{d.name}</Popup></Marker>)}
      {realRoute?.geometry_latlng?.length>1?<Polyline positions={realRoute.geometry_latlng} color="#0284c7"/>:line.length>1&&<Polyline positions={line} color="#0284c7" dashArray="6 8"/>}
      {!trip&&fallbackLine.length>1&&<Polyline positions={fallbackLine} color="#94a3b8"/>}
    </MapContainer></div>
    {trip&&<div className="mt-5 bg-white dark:bg-slate-800 rounded-3xl shadow p-5"><h3 className="font-extrabold mb-2">Nearby places — add directly to Day {day}</h3>
      <div className="grid md:grid-cols-3 gap-2">{points.map((p:any)=><div key={p.name} className="flex justify-between items-center border rounded-xl p-3 dark:border-slate-700 text-sm"><span><b>{p.name}</b><div className="text-xs text-slate-500">{distFromHotel(p)} km from hotel • ₹{p.ticket_cost_inr}</div></span><button onClick={()=>addToDay(p)} className="bg-sky-600 text-white px-3 py-1.5 rounded-full font-bold text-xs">+ Day {day}</button></div>)}</div>
      <p className="text-xs text-slate-400 mt-2">Adding appends to that day in your saved plan view (Planner page shows the updated itinerary). Route legs recompute in the Planner's search engine.</p></div>}
    {realRoute&&<div className="mt-3 bg-sky-50 dark:bg-slate-800 rounded-2xl p-3 text-sm">🧭 <b>Real road route (OSRM):</b> {realRoute.distance_km} km • driving ~{realRoute.duration_hours}h • source: {realRoute.source}{realRoute.is_estimated?' (straight-line fallback)':''}</div>}
    <div className="mt-4 text-sm text-slate-500">Solid blue = real road route from OSRM • dashed = straight-line fallback. Distances use haversine on real coordinates; travel times are in the day legs above.</div></div>
}

export function MyTripsPage({trip,setTrip}:{trip:any,setTrip:(t:any)=>void}){
  const [trips,setTrips]=useState<any[]>([]); const [msg,setMsg]=useState('')
  const load=()=>api('/api/trips').then(setTrips).catch(()=>{})
  useEffect(()=>{load()},[])
  async function open(id:string){const t=await api('/api/trips/'+id); setTrip(t.result); setMsg('Loaded "'+t.title+'" — see Planner/Map pages.')}
  async function del(id:string){await api('/api/trips/'+id,{method:'DELETE'}); load()}
  async function rate(id:string){await post(`/api/trips/${id}/feedback`,{trip_id:id,rating:5,comment:'Great plan'}); setMsg('Thanks! Feedback stored — learning models retrain on next plan.')}
  return <div><h1 className="text-3xl font-extrabold mb-4">My Trips &amp; Reports</h1>{msg&&<div className="bg-emerald-50 text-emerald-700 p-3 rounded-xl mb-4">{msg}</div>}
    <div className="space-y-3">{trips.length?trips.map((t:any)=><div key={t._id} className="bg-white dark:bg-slate-800 rounded-2xl shadow p-4 flex flex-wrap gap-3 justify-between items-center"><span><b>{t.title}</b><div className="text-xs text-slate-500">{t.destination} • budget {t.budget?inr(t.budget):'-'} • {t.created_at}</div></span>
      <span className="flex gap-2"><button onClick={()=>open(t._id)} className="bg-sky-600 text-white px-4 py-2 rounded-full text-sm">Open</button><button onClick={()=>rate(t._id)} className="bg-amber-500 text-white px-4 py-2 rounded-full text-sm">⭐ Rate 5</button><a className="bg-indigo-600 text-white px-4 py-2 rounded-full text-sm" href={`${API_BASE}/api/reports/${t._id}/pdf`}>PDF</a><button onClick={()=>del(t._id)} className="bg-rose-100 text-rose-600 px-4 py-2 rounded-full text-sm">Delete</button></span></div>):<p>No saved trips yet — generate one in the Planner.</p>}</div></div>
}

export function AILabPage(){
  const [out,setOut]=useState<any>(null); const [busy,setBusy]=useState('')
  async function run(label:string,fn:()=>Promise<any>){setBusy(label); try{setOut(await fn())}catch(e:any){setOut({error:String(e.message||e)})} finally{setBusy('')}}
  const [q,setQ]=useState('Which destinations are suitable for family travel?')
  const [ev,setEv]=useState<any>({SeasonGood:true,TransportReliable:true,PriceVolatile:false,BudgetFlexibility:true})
  return <div><h1 className="text-3xl font-extrabold mb-1">AI Lab — Fundamentals of AI</h1><p className="text-slate-500 mb-6">Live demos of Modules III, VI, VII, VIII, IX — results come from the real algorithms, not canned text.</p>
    <div className="grid md:grid-cols-2 gap-5">
      <Card title="Module III — Informed Search"><p className="text-sm mb-3">A* vs Best-First pathfinding + Hill-Climbing vs Beam tour ordering over the Jaipur attraction graph.</p><button disabled={!!busy} onClick={()=>run('search',()=>post('/api/search/run',{destination_id:'jaipur'}))} className="bg-sky-600 text-white px-5 py-2 rounded-full font-bold">Run Search Comparison</button></Card>
      <Card title="Module VI — Knowledge Base"><input value={q} onChange={e=>setQ(e.target.value)} className="border rounded-xl px-3 py-2 w-full dark:bg-slate-800 dark:border-slate-600 mb-3"/><button disabled={!!busy} onClick={()=>run('kb',()=>post('/api/kb/query',{question:q}))} className="bg-sky-600 text-white px-5 py-2 rounded-full font-bold">Ask KB</button><div className="text-xs mt-2 text-slate-500">Try: “…family travel?”, “adventure attractions”, “hotels near Amber Fort”, “destinations within budget”</div></Card>
      <Card title="Module VIII — Bayesian Network"><div className="flex flex-wrap gap-3 mb-3">{Object.keys(ev).map(k=><label key={k} className="text-sm flex items-center gap-1"><input type="checkbox" checked={ev[k]} onChange={e=>setEv({...ev,[k]:e.target.checked})}/>{k}</label>)}</div><button disabled={!!busy} onClick={()=>run('bayes',()=>post('/api/bayesian/infer',{evidence:ev}))} className="bg-sky-600 text-white px-5 py-2 rounded-full font-bold">Run Exact + Sampling Inference</button></Card>
      <Card title="Module IX — Learning Agents"><p className="text-sm mb-3">Decision tree (entropy/info-gain), kNN instance-based, Q-learning bandit — trained on seed preferences + your feedback.</p><button disabled={!!busy} onClick={()=>run('ml',()=>post('/api/ml/recommend',{origin:'Delhi',days:4,travellers:2,budget:80000,traveller_type:'family',interests:['heritage']}))} className="bg-sky-600 text-white px-5 py-2 rounded-full font-bold">Train &amp; Recommend</button></Card>
    </div>
    {busy&&<p className="mt-4">Running {busy}…</p>}
    {out&&<Card title="Result"><pre className="text-xs overflow-auto max-h-[560px]">{JSON.stringify(out,null,2)}</pre></Card>}
  </div>
}

export function AssistantPage(){
  const [msgs,setMsgs]=useState<any[]>([{role:'bot',text:'Hi! I\'m your AI Travel Companion. I know your saved trip — ask: “What should I visit tomorrow?”, “How much budget is remaining?”, “Which restaurant is near my hotel?”, “What if it rains?”, “Suggest places within ₹1,000”, “What should I pack?”'}])
  const [inp,setInp]=useState(''); const [busy,setBusy]=useState(false)
  const tripId=localStorage.getItem('tg_last_trip_id')
  async function ask(m:string){
    setBusy(true)
    try{
      const r=await post('/api/companion/ask',{message:m,trip_id:tripId||undefined})
      let text=r.answer||''
      if(r.intent==='general'||r.intent==='no_trip'){
        try{ const c=await post('/api/chat',{message:m}); text+=`\n\n🔎 KB/RAG: top match ${c.rag_context?.[0]?.title||'-'} — ${JSON.stringify(c.kb_reasoning?.answer).slice(0,300)}` }catch{}
      }
      setMsgs(s=>[...s,{role:'bot',text}])
    }catch(ex:any){ setMsgs(s=>[...s,{role:'bot',text:String(ex.message||ex)}]) } finally{ setBusy(false) }
  }
  async function send(e:any){e.preventDefault(); if(!inp.trim())return; const m=inp; setMsgs(s=>[...s,{role:'user',text:m}]); setInp(''); await ask(m)}
  const [listening,setListening]=useState(false); const [lang,setLang]=useState('en-IN')
  function speak(text:string){ try{ const u=new SpeechSynthesisUtterance(text.slice(0,600)); u.lang=lang; window.speechSynthesis.cancel(); window.speechSynthesis.speak(u) }catch{} }
  function startMic(){
    const SR=(window as any).SpeechRecognition||(window as any).webkitSpeechRecognition
    if(!SR){ setMsgs(s=>[...s,{role:'bot',text:'Voice input is not supported in this browser. Please type — or use Chrome/Edge for voice.'}]); return }
    const rec=new SR(); rec.lang=lang; rec.interimResults=false; setListening(true)
    rec.onresult=(ev:any)=>{ const t=ev.results[0][0].transcript; setMsgs(s=>[...s,{role:'user',text:'🎙️ '+t}]); ask(t) }
    rec.onend=()=>setListening(false); rec.onerror=()=>setListening(false); rec.start()
  }
  function speakTripSummary(){
    try{ const raw=localStorage.getItem('tg_last_trip'); if(!raw){ speak('No trip generated yet.'); return }
      const t=JSON.parse(raw); const days=(t.itinerary||[]).map((d:any)=>`Day ${d.day}: ${(d.all_attractions||[]).map((a:any)=>a.name).join(', ')}`).join('. ')
      speak(`Your trip to ${t.destination?.name||'your destination'}. ${t.selected_transport?.mode||''}, staying at ${t.selected_hotel?.name||'your hotel'}. ${days}`)
    }catch{ speak('Could not read the saved trip.') }
  }
  return <div><h1 className="text-3xl font-extrabold mb-1">AI Travel Companion</h1><p className="text-slate-500 mb-4">Trip-aware assistant{tripId?' (using your latest saved trip)':' — generate a plan first for trip-aware answers, general KB questions still work'}.</p>
    <div className="flex flex-wrap gap-2 mb-3">{['What should I visit tomorrow?','How much budget is remaining?','Which restaurant is near my hotel?','What if it rains tomorrow?','What should I pack?','Suggest places within ₹1,000','Is there a better route?'].map(q=><button key={q} onClick={()=>{setMsgs(s=>[...s,{role:'user',text:q}]); ask(q)}} className="text-xs bg-sky-50 dark:bg-slate-800 border border-sky-200 dark:border-slate-600 px-3 py-1.5 rounded-full font-semibold">{q}</button>)}</div>
    <div className="bg-white dark:bg-slate-800 rounded-3xl shadow p-5 space-y-3 min-h-[320px]">{msgs.map((m,i)=><div key={i} className={m.role==='user'?'text-right':''}><span className={`inline-block px-4 py-2 rounded-2xl text-sm whitespace-pre-line ${m.role==='user'?'bg-sky-600 text-white':'bg-slate-100 dark:bg-slate-700'}`}>{m.text}</span></div>)}{busy&&<p className="text-sm text-slate-400">Companion thinking with your trip context…</p>}</div>
    <div className="flex gap-2 mt-4 items-center flex-wrap">
      <select value={lang} onChange={e=>setLang(e.target.value)} className="border rounded-full px-3 py-2 dark:bg-slate-800 dark:border-slate-600 text-sm"><option value="en-IN">English (India)</option><option value="hi-IN">हिन्दी</option><option value="te-IN">తెలుగు</option><option value="en-US">English (US)</option></select>
      <button type="button" onClick={startMic} className={`px-4 py-2.5 rounded-full font-bold text-white ${listening?'bg-rose-500':'bg-purple-600'}`}>{listening?'🔴 Listening…':'🎙️ Voice'}</button>
      <button type="button" onClick={speakTripSummary} className="px-4 py-2.5 rounded-full font-bold bg-slate-700 text-white">🔊 Speak my itinerary</button>
      <button type="button" onClick={()=>{const last=[...msgs].reverse().find(m=>m.role==='bot'); if(last) speak(last.text)}} className="px-4 py-2.5 rounded-full font-bold border dark:border-slate-600">🔊 Read last reply</button>
    </div>
    <form onSubmit={send} className="flex gap-2 mt-3"><input value={inp} onChange={e=>setInp(e.target.value)} placeholder="Ask (or use 🎙️ voice) about your trip…" className="flex-1 border rounded-full px-5 py-3 dark:bg-slate-800 dark:border-slate-600"/><button className="bg-sky-600 text-white px-6 rounded-full font-bold">Send</button></form></div>
}

export function SettingsPage(){
  const [email,setEmail]=useState('demo@travelgenie.ai'); const [pw,setPw]=useState('demo1234'); const [name,setName]=useState('Demo Traveller'); const [msg,setMsg]=useState('')
  async function auth(mode:string){try{const r=await post(mode==='login'?'/api/auth/login':'/api/auth/register', mode==='login'?{email,password:pw}:{name,email,password:pw}); localStorage.setItem('tg_token',r.token); setMsg('Signed in as '+r.user.email+' ('+mode+')')}catch(e:any){setMsg(String(e.message||e))}}
  return <div className="max-w-lg"><h1 className="text-3xl font-extrabold mb-4">Settings &amp; Account</h1>
    <Card title="Account (JWT auth)"><div className="space-y-3">
      <input value={name} onChange={e=>setName(e.target.value)} placeholder="Name" className="w-full border rounded-xl px-3 py-2 dark:bg-slate-800 dark:border-slate-600"/>
      <input value={email} onChange={e=>setEmail(e.target.value)} placeholder="Email" className="w-full border rounded-xl px-3 py-2 dark:bg-slate-800 dark:border-slate-600"/>
      <input type="password" value={pw} onChange={e=>setPw(e.target.value)} placeholder="Password" className="w-full border rounded-xl px-3 py-2 dark:bg-slate-800 dark:border-slate-600"/>
      <div className="flex gap-2"><button onClick={()=>auth('register')} className="bg-sky-600 text-white px-5 py-2 rounded-full font-bold">Register</button><button onClick={()=>auth('login')} className="bg-slate-700 text-white px-5 py-2 rounded-full font-bold">Login</button><button onClick={()=>{localStorage.removeItem('tg_token');setMsg('Signed out')}} className="border px-5 py-2 rounded-full">Sign out</button></div>
      {msg&&<p className="text-sm">{msg}</p>}</div></Card>
    <Card title="Configuration"><pre className="text-xs">{`Frontend: VITE_API_URL (default: Vite proxy → :8000)\nBackend env: MONGODB_URI, JWT_SECRET, OPENAI_API_KEY (optional)\nWithout Mongo/OpenAI the app runs on local JSON store + template answers — same API.`}</pre></Card>
  </div>
}
