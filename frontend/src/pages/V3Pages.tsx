import {useEffect,useState} from 'react'
import {api,post,inr} from '../api'
import {Card} from './Planner'
const inp="w-full border rounded-xl px-3 py-2 dark:bg-slate-800 dark:border-slate-600 mt-1"
const lbl="block text-sm font-semibold"
const DESTS=['goa','jaipur','manali','alleppey','ladakh','paris','bali','dubai','kyoto','udaipur','maldives','rishikesh']
function lastTripId(){ return localStorage.getItem('tg_last_trip_id')||'' }

export function SharedTripPage({token}:{token:string}){
  const [trip,setTrip]=useState<any>(null); const [err,setErr]=useState('')
  useEffect(()=>{ api('/api/share/'+token).then(setTrip).catch((e:any)=>setErr(String(e.message||e))) },[token])
  if(err) return <div className="max-w-2xl mx-auto mt-16"><Card title="Shared trip not found"><p className="text-sm">{err}</p><p className="text-xs text-slate-400 mt-1">The link may be wrong — ask the traveller to resend it from TravelGenie AI.</p></Card></div>
  if(!trip) return <p className="text-center mt-16">Loading shared trip…</p>
  return <div className="max-w-3xl mx-auto mt-8 space-y-5">
    <div className="bg-gradient-to-r from-indigo-600 to-sky-600 text-white rounded-3xl p-6"><h1 className="text-2xl font-extrabold">🔗 {trip.title}</h1><p className="opacity-90 text-sm mt-1">Shared read-only view • {trip.destination?.name}, {trip.destination?.country}</p></div>
    <Card title="Transport & hotel">{trip.selected_transport?.mode} ({trip.selected_transport?.duration_hours}h) • 🏨 {trip.selected_hotel?.name} {trip.selected_hotel?.price_per_night_inr?`≈ ₹${trip.selected_hotel.price_per_night_inr}/night (estimate)`:''}</Card>
    <Card title="Itinerary">{(trip.itinerary||[]).map((d:any)=><div key={d.day} className="border-b py-2 dark:border-slate-700 text-sm"><b>Day {d.day}:</b> {(d.all_attractions||[]).map((a:any)=>a.name).join(' → ')||'Free day'}</div>)}</Card>
    <Card title="Budget (Balanced plan)"><p className="text-sm">Estimated total ₹{(trip.budget_plans?.plans?.['Balanced Travel Plan']?.total_inr||0).toLocaleString('en-IN')} — {trip.note}</p></Card>
  </div>
}

export function SimulatorPage(){
  const [changes,setChanges]=useState<any>({days:3,budget:30000,travellers:2,hotel_category:'budget',destination_id:'',preferred_transport:'Train'})
  const [sim,setSim]=useState<any>(null); const [busy,setBusy]=useState('')
  const [compare,setCompare]=useState<any>(null)
  const [solverIn,setSolverIn]=useState<any>({destination_id:'goa',days:3,travellers:2,budget:60000,hotel_category:'mid',accessibility:true,max_hours:6})
  const [solverOut,setSolverOut]=useState<any>(null)
  async function runSim(){ setBusy('simulate'); try{ setSim(await post('/api/simulate',{trip_id:lastTripId(),changes:Object.fromEntries(Object.entries(changes).filter(([k,v])=>v!==''))})) }catch(e:any){ setSim({error:String(e.message||e)}) } finally{setBusy('')} }
  async function runCompare(){ setBusy('compare'); try{ setCompare(await post('/api/plans/compare',{origin:'Hyderabad',destination_id:'goa',days:5,travellers:4,budget:120000})) }catch(e:any){ setCompare({error:String(e.message||e)}) } finally{setBusy('')} }
  async function runSolver(){ setBusy('solver'); try{ setSolverOut(await post('/api/solver/solve',solverIn)) }catch(e:any){ setSolverOut({error:String(e.message||e)}) } finally{setBusy('')} }
  async function autoReplan(trigger:string){ setBusy(trigger); try{ const r=await post(`/api/trips/${lastTripId()}/auto-replan`,{trigger}); setSim(r) }catch(e:any){ setSim({error:String(e.message||e)}) } finally{setBusy('')} }
  if(!lastTripId()) return <div><h1 className="text-3xl font-extrabold mb-3">What-If Travel Simulator</h1><Card title="Generate a trip first"><p className="text-sm">Create a plan in the AI Planner — simulations run against your latest saved trip.</p></Card></div>
  return <div><h1 className="text-3xl font-extrabold mb-1">🔮 What-If Simulator &amp; Plan Comparison</h1><p className="text-slate-500 mb-6">Change days, budget, travellers, destination or hotel class — agents recalculate instantly (simulations are not saved).</p>
    <div className="grid lg:grid-cols-3 gap-5">
      <Card title="1 · Simulate changes"><div className="space-y-3">
        <label className={lbl}>Days<input type="number" value={changes.days} onChange={e=>setChanges({...changes,days:+e.target.value})} className={inp}/></label>
        <label className={lbl}>Budget ₹<input type="number" value={changes.budget} onChange={e=>setChanges({...changes,budget:+e.target.value})} className={inp}/></label>
        <label className={lbl}>Travellers<input type="number" value={changes.travellers} onChange={e=>setChanges({...changes,travellers:+e.target.value})} className={inp}/></label>
        <label className={lbl}>Destination (blank = same)<select value={changes.destination_id} onChange={e=>setChanges({...changes,destination_id:e.target.value})} className={inp}><option value="">Same destination</option>{DESTS.map(d=><option key={d} value={d}>{d}</option>)}</select></label>
        <label className={lbl}>Hotel class<select value={changes.hotel_category} onChange={e=>setChanges({...changes,hotel_category:e.target.value})} className={inp}>{['budget','mid','premium','luxury'].map(x=><option key={x}>{x}</option>)}</select></label>
        <button disabled={busy==='simulate'} onClick={runSim} className="w-full bg-sky-600 disabled:opacity-50 text-white py-2.5 rounded-xl font-bold">{busy==='simulate'?'Simulating…':'▶ Run simulation'}</button>
        <div className="grid grid-cols-3 gap-2"><button onClick={()=>autoReplan('weather')} className="bg-cyan-600 text-white py-2 rounded-xl text-sm font-bold">🌧️ Rain replan</button><button onClick={()=>autoReplan('budget')} className="bg-emerald-600 text-white py-2 rounded-xl text-sm font-bold">💰 Budget replan</button><button onClick={()=>autoReplan('transport')} className="bg-indigo-600 text-white py-2 rounded-xl text-sm font-bold">🚆 Delays replan</button></div>
      </div></Card>
      <Card title="2 · Economy vs Balanced vs Premium">{compare?.plans?<div className="overflow-x-auto"><table className="w-full text-sm"><thead><tr className="text-left"><th className="py-1">Plan</th><th>Hotel</th><th>Transport</th><th className="text-right">Total</th><th className="text-right">Within</th></tr></thead><tbody>{compare.plans.map((p:any)=><tr key={p.plan} className="border-t dark:border-slate-700"><td className="py-2 font-bold">{p.plan}</td><td>{p.hotel}</td><td>{p.transport}</td><td className="text-right">{inr(p.total_inr)}</td><td className="text-right">{p.within_budget?'✅':'❌'}</td></tr>)}</tbody></table></div>:<p className="text-sm text-slate-500">Runs the full agent stack 3× (Economy / Balanced / Premium) and compares.</p>}
        <button disabled={busy==='compare'} onClick={runCompare} className="mt-3 w-full bg-indigo-600 disabled:opacity-50 text-white py-2.5 rounded-xl font-bold">{busy==='compare'?'Comparing…':'Compare all 3 plans'}</button>
        {compare?.error&&<p className="text-rose-600 text-sm mt-2">{compare.error}</p>}</Card>
      <Card title="3 · Smart Constraint Solver"><div className="space-y-2">
        <label className={lbl}>Destination<select value={solverIn.destination_id} onChange={e=>setSolverIn({...solverIn,destination_id:e.target.value})} className={inp}>{DESTS.map(d=><option key={d} value={d}>{d}</option>)}</select></label>
        <label className="flex items-center gap-2 text-sm mt-2"><input type="checkbox" checked={solverIn.accessibility} onChange={e=>setSolverIn({...solverIn,accessibility:e.target.checked})}/> Accessibility-friendly only (step-free likely)</label>
        <label className={lbl}>Max hours/day<input type="number" step="0.5" value={solverIn.max_hours} onChange={e=>setSolverIn({...solverIn,max_hours:+e.target.value})} className={inp}/></label>
        <button disabled={busy==='solver'} onClick={runSolver} className="w-full bg-emerald-600 disabled:opacity-50 text-white py-2.5 rounded-xl font-bold">{busy==='solver'?'Solving…':'Solve itinerary'}</button>
        {solverOut&&<div className="text-sm mt-2"><p><b>Feasible:</b> {String(solverOut.feasible)} • tickets est. {inr(solverOut.estimated_ticket_total_inr||0)}</p><p className="text-slate-500">Excluded: {(solverOut.excluded_attractions||[]).join(', ')||'none'}</p>{(solverOut.conflicts||[]).map((c:any)=><p key={c.message} className="text-amber-600">⚠️ {c.message}</p>)}</div>}
      </div></Card>
    </div>
    {sim?.error&&<div className="bg-rose-50 text-rose-700 p-3 rounded-xl mt-4 text-sm">{sim.error}</div>}
    {sim&&!sim.error&&<div className="mt-5"><Card title={`Simulation result — ${sim.new_destination||sim.destination?.name||''} ${sim.budget_delta_inr!=null?`(budget Δ ${sim.budget_delta_inr>=0?'+':''}${inr(sim.budget_delta_inr)})`:''} ${sim.replan?'(auto-replanned & saved as new trip)':'(not saved)'}`}>
      {sim.replan&&<p className="text-sm mb-2">🔄 {(sim.replan.changes||[]).join(' ')}</p>}
      <div className="grid md:grid-cols-3 gap-3">{Object.entries(sim.budget_plans?.plans||{}).map(([k,v]:any)=><div key={k} className="border rounded-2xl p-3 dark:border-slate-700"><b>{k}</b><div className="text-sky-600 font-extrabold">{inr(v.total_inr)}</div><div className="text-xs text-slate-500">pp {inr(v.per_person_inr)} • {v.budget_utilisation_pct}% of budget</div></div>)}</div>
      <pre className="text-xs overflow-auto max-h-56 mt-3">{JSON.stringify((sim.itinerary||[]).map((d:any)=>({day:d.day,places:(d.all_attractions||[]).map((a:any)=>a.name)})),null,2)}</pre>
    </Card></div>}
  </div>
}

export function ToolsPage(){
  const [dest,setDest]=useState('goa'); const [packing,setPacking]=useState<any>(null); const [ready,setReady]=useState<any>(null)
  const [eco,setEco]=useState<any>(null); const [events,setEvents]=useState<any>(null); const [month,setMonth]=useState('')
  const [checked,setChecked]=useState<Record<string,boolean>>({})
  async function runAll(){ try{
    setPacking(await post('/api/packing',{destination_id:dest,days:5,activity_tags:[]}))
    setReady(await api(`/api/readiness?destination_id=${dest}`))
    setEco(await api(`/api/eco?destination_id=${dest}&origin=Hyderabad`))
    setEvents(await api(`/api/events?destination_id=${dest}${month?`&month=${month}`:''}`))
  }catch(e:any){ setPacking({error:String(e.message||e)}) } }
  const toggle=(k:string)=>setChecked(c=>({...c,[k]:!c[k]}))
  return <div><h1 className="text-3xl font-extrabold mb-1">Trip Tools — Packing · Readiness · Eco · Events</h1><p className="text-slate-500 mb-5">Personalized packing, document readiness, carbon comparison and seasonal local events.</p>
    <div className="flex gap-2 flex-wrap items-end mb-5"><label className={lbl}>Destination<select value={dest} onChange={e=>setDest(e.target.value)} className={inp}>{DESTS.map(d=><option key={d} value={d}>{d}</option>)}</select></label>
    <label className={lbl}>Month (events)<input value={month} onChange={e=>setMonth(e.target.value)} placeholder="1-12 optional" className={inp}/></label>
    <button onClick={runAll} className="bg-sky-600 text-white px-6 py-2.5 rounded-xl font-bold shrink-0">Generate tools</button></div>
    {packing?.error&&<p className="text-rose-600 text-sm">{packing.error}</p>}
    <div className="grid lg:grid-cols-2 gap-5">
      <Card title="🎒 Smart Packing List">{packing?<div>{(packing.sections||[]).map((s:string)=><div key={s} className="mt-2"><b className="text-sm">{s}</b>{packing.items.filter((i:any)=>i.section===s).map((i:any)=><label key={i.item} className="flex gap-2 text-sm py-1"><input type="checkbox" checked={!!checked[i.item]} onChange={()=>toggle(i.item)}/><span className={checked[i.item]?'line-through opacity-50':''}>{i.item} ×{i.quantity}</span></label>)}<span className="text-xs text-slate-400">{packing.items.filter((i:any)=>i.section===s && checked[i.item]).length} packed</span></div>)}<p className="text-xs text-slate-400 mt-2">{packing.note}</p></div>:<p className="text-sm">Choose a destination and press Generate.</p>}</Card>
      <Card title="🪪 Travel Readiness Checker">{ready?<div>{ready.checklist.map((c:any,i:number)=><div key={i} className="border-b py-2 dark:border-slate-700 text-sm"><b>{c.category}</b> — {c.item} {c.required&&<span className="text-rose-500 font-bold">(required)</span>}{c.tip&&<div className="text-xs text-slate-400">{c.tip}</div>}</div>)}<p className="text-xs text-slate-400 mt-2">{ready.verified_note}</p></div>:<p className="text-sm">—</p>}</Card>
      <Card title="🌱 Eco-Friendly Optimizer">{eco?<div>{eco.options.map((o:any)=><div key={o.mode} className="flex justify-between border-b py-2 dark:border-slate-700 text-sm"><span><b>{o.mode}</b> <span className="text-slate-500">{o.duration_hours}h • {inr(o.price_per_person_inr)}</span></span><span>{o.co2_per_person_kg} kg CO₂{eco.greenest.mode===o.mode?' 🏆 greenest':''}</span></div>)}<p className="text-sm mt-2">Offset guide: ~{inr(eco.offset_estimate_inr_per_person)}/person ({eco.offset_note})</p>{eco.tips.map((t:string)=><p key={t} className="text-sm mt-1">🌿 {t}</p>)}</div>:<p className="text-sm">—</p>}</Card>
      <Card title="🎉 Local Events & Festivals">{events?<div>{events.events.length?events.events.map((e:any)=><div key={e.name} className="border-b py-2 dark:border-slate-700 text-sm"><b>{e.name}</b> <span className="text-xs bg-violet-100 text-violet-700 px-2 py-0.5 rounded-full">{e.type}</span><div className="text-slate-500">Months: {e.months.join(', ')} — {e.note}</div></div>):<p className="text-sm">No recurring events listed for this filter.</p>}<p className="text-xs text-slate-400 mt-2">{events.note}</p></div>:<p className="text-sm">—</p>}</Card>
    </div></div>
}

export function WatchPage(){
  const [rows,setRows]=useState<any[]>([]); const [form,setForm]=useState<any>({item_type:'hotel',destination_id:'goa',item_name:'Comfort Heights',target_price_inr:3000})
  const [msg,setMsg]=useState('')
  const load=()=>api('/api/watchers').then(setRows).catch(()=>{})
  useEffect(()=>{load()},[])
  async function check(id:string,price?:number){ const r=await post(`/api/watchers/${id}/check`,price?{price_inr:price,note:'observed'}:{}); setMsg(r.alert||`Current ₹${r.current_inr} (Δ ₹${r.delta_inr}) — ${r.note}`); load() }
  return <div><h1 className="text-3xl font-extrabold mb-1">Travel Price Watcher</h1><p className="text-slate-500 mb-5">Watch a hotel/transport estimate; record a real observed price to get genuine change alerts. KB estimates are static snapshots until live fare APIs are connected.</p>
    <Card title="Watch an item"><div className="grid md:grid-cols-5 gap-3 items-end">
      <label className={lbl}>Type<select value={form.item_type} onChange={e=>setForm({...form,item_type:e.target.value})} className={inp}><option value="hotel">Hotel</option><option value="transport">Transport</option></select></label>
      <label className={lbl}>Destination<select value={form.destination_id} onChange={e=>setForm({...form,destination_id:e.target.value})} className={inp}>{DESTS.map(d=><option key={d} value={d}>{d}</option>)}</select></label>
      <label className={lbl}>Item name<input value={form.item_name} onChange={e=>setForm({...form,item_name:e.target.value})} className={inp}/></label>
      <label className={lbl}>Target ₹ (alert at/below)<input type="number" value={form.target_price_inr} onChange={e=>setForm({...form,target_price_inr:+e.target.value})} className={inp}/></label>
      <button onClick={async()=>{await post('/api/watchers',form); load()}} className="bg-sky-600 text-white py-2.5 rounded-xl font-bold">Watch</button></div></Card>
    {msg&&<div className="bg-amber-50 text-amber-800 p-3 rounded-xl mt-4 text-sm">{msg}</div>}
    <div className="mt-5 space-y-3">{rows.map((w:any)=><div key={w._id} className="bg-white dark:bg-slate-800 rounded-2xl shadow p-4 flex flex-wrap justify-between gap-3 items-center"><span><b>{w.item_name}</b> <span className="text-xs uppercase">{w.item_type}</span><div className="text-sm text-slate-500">Baseline {inr(w.baseline_price_inr)}/{w.unit} • last {w.last_price_inr?inr(w.last_price_inr):'-'} • target {w.target_price_inr?inr(w.target_price_inr):'-'} • {w.history?.length||0} checks</div></span>
      <span className="flex gap-2"><button onClick={()=>check(w._id)} className="bg-slate-700 text-white px-4 py-2 rounded-full text-sm font-bold">Check now</button><button onClick={()=>{const p=prompt('Observed price ₹'); if(p) check(w._id,+p)}} className="bg-emerald-600 text-white px-4 py-2 rounded-full text-sm font-bold">Record observed price</button></span></div>)}</div>
    {!rows.length&&<p className="text-sm mt-4">No watchers yet.</p>}
  </div>
}

export function SafetyPage(){
  const [dest,setDest]=useState('goa'); const [em,setEm]=useState<any>(null)
  const [offer,setOffer]=useState(''); const [price,setPrice]=useState(''); const [scam,setScam]=useState<any>(null)
  const [loc,setLoc]=useState<any>(null); const [consent,setConsent]=useState(false); const [locMsg,setLocMsg]=useState('')
  useEffect(()=>{api(`/api/safety/emergency?destination_id=${dest}`).then(setEm).catch(()=>{})},[dest])
  async function shareLoc(){ setLocMsg('')
    try{ const pos:any=await new Promise((res,rej)=>navigator.geolocation.getCurrentPosition(res,rej))
      const r=await post('/api/safety/location',{user_id:localStorage.getItem('tg_user')||'demo@travelgenie.ai',lat:pos.coords.latitude,lng:pos.coords.longitude,consent})
      setLoc(r); setLocMsg('Location shared with your consent ✓ (stored server-side for this demo).')
    }catch(e:any){ setLocMsg('Could not share: '+String(e.message||e)+' — check consent & browser permission.') } }
  return <div><h1 className="text-3xl font-extrabold mb-1">🛡️ Safety Center</h1><p className="text-slate-500 mb-6">Emergency contacts, suspicious-offer checker, and consent-based location sharing.</p>
    <div className="grid lg:grid-cols-2 gap-5">
      <Card title="🚨 Emergency contacts"><select value={dest} onChange={e=>setDest(e.target.value)} className={inp}>{DESTS.map(d=><option key={d} value={d}>{d}</option>)}</select>
        {em&&<div className="mt-3 text-sm">{Object.entries(em.numbers||{}).map(([k,v]:any)=><div key={k} className="flex justify-between border-b py-2 dark:border-slate-700"><span className="capitalize font-semibold">{k}</span><span>{String(v)}</span></div>)}
        <p className="text-xs text-slate-400 mt-2">{em.universal_note} Save your embassy number before international travel.</p></div>}</Card>
      <Card title="🔎 Suspicious offer checker"><textarea value={offer} onChange={e=>setOffer(e.target.value)} placeholder="Paste the offer message / ad text…" className={inp} rows={3}/>
        <input value={price} onChange={e=>setPrice(e.target.value)} placeholder="Claimed price ₹ (optional)" className={inp}/>
        <button onClick={async()=>setScam(await post('/api/risk/check-offer',{text:offer,claimed_price_inr:price?+price:undefined,destination_id:dest}))} className="mt-3 bg-rose-600 text-white px-5 py-2 rounded-full font-bold">Check offer</button>
        {scam&&<div className="mt-3 text-sm"><b>Risk score: {scam.score}/100 — {scam.level}</b>{scam.indicators.map((i:any)=><p key={i.indicator}>⚠️ {i.indicator} (+{i.points})</p>)}{!scam.indicators.length&&<p>No scam indicators detected by the rules.</p>}<p className="text-slate-500 mt-1">{scam.advice}</p></div>}</Card>
      <Card title="📍 Share my location (consent required)"><label className="flex gap-2 text-sm items-center"><input type="checkbox" checked={consent} onChange={e=>setConsent(e.target.checked)}/> I consent to sharing my current location with TravelGenie for safety</label>
        <button disabled={!consent} onClick={shareLoc} className="mt-3 bg-sky-600 disabled:opacity-40 text-white px-5 py-2 rounded-full font-bold">Share my location</button>
        {loc&&<p className="text-sm mt-2">Shared: {loc.lat?.toFixed(4)}, {loc.lng?.toFixed(4)} at {loc.shared_at}</p>}{locMsg&&<p className="text-sm mt-2">{locMsg}</p>}</Card>
      <Card title="🧾 Receipt Scanner (OCR)"><ReceiptScanner/></Card>
    </div></div>
}
function ReceiptScanner(){
  const [file,setFile]=useState<any>(null); const [res,setRes]=useState<any>(null); const [busy,setBusy]=useState(false)
  async function scan(){ if(!file)return; setBusy(true); const fd=new FormData(); fd.append('file',file); fd.append('trip_id',lastTripId()); fd.append('auto_save','true')
    try{ const r=await fetch('/api/receipts/scan',{method:'POST',body:fd}); setRes(await r.json()) }catch(e:any){ setRes({error:String(e.message||e)}) } finally{setBusy(false)} }
  return <div><p className="text-sm text-slate-500">Upload a receipt photo (RapidOCR) or PDF — amount/date/merchant are extracted, categorised, and saved as an expense. Verify before trusting.</p>
    <input type="file" accept="image/*,.pdf" onChange={e=>setFile(e.target.files?.[0])} className="mt-2 block"/>
    <button disabled={!file||busy} onClick={scan} className="mt-3 bg-emerald-600 disabled:opacity-40 text-white px-5 py-2 rounded-full font-bold">{busy?'Scanning…':'Scan receipt'}</button>
    {res&&<div className="mt-3 text-sm"><b>{res.method}</b><pre className="text-xs bg-slate-50 dark:bg-slate-700 rounded-xl p-2 mt-1 overflow-auto max-h-40">{JSON.stringify(res.parsed||res,null,2)}</pre>{res.saved_expense&&<p className="text-emerald-600 font-bold mt-1">✓ Saved as expense</p>}</div>}</div>
}

export function JournalPage(){
  const [rows,setRows]=useState<any[]>([]); const [form,setForm]=useState<any>({title:'',notes:'',mood:'happy',photo_url:''})
  const load=()=>api('/api/journal').then(setRows).catch(()=>{})
  useEffect(()=>{load()},[])
  return <div><h1 className="text-3xl font-extrabold mb-1">📔 AI Travel Journal</h1><p className="text-slate-500 mb-6">Your trip memory timeline — notes, moods and photos linked to trips and expenses.</p>
    <Card title="New journal entry"><div className="grid md:grid-cols-3 gap-3">
      <label className={lbl}>Title<input value={form.title} onChange={e=>setForm({...form,title:e.target.value})} className={inp}/></label>
      <label className={lbl}>Mood<select value={form.mood} onChange={e=>setForm({...form,mood:e.target.value})} className={inp}>{['happy','relaxed','excited','tired','amazed'].map(x=><option key={x}>{x}</option>)}</select></label>
      <label className={lbl}>Photo URL (optional)<input value={form.photo_url} onChange={e=>setForm({...form,photo_url:e.target.value})} placeholder="https://…" className={inp}/></label></div>
      <textarea value={form.notes} onChange={e=>setForm({...form,notes:e.target.value})} placeholder="What happened today?" className={inp} rows={3}/>
      <button onClick={async()=>{await post('/api/journal',{...form,trip_id:lastTripId()||undefined}); load()}} className="mt-3 bg-sky-600 text-white px-5 py-2 rounded-full font-bold">Add to journal</button></Card>
    <div className="mt-6 space-y-3">{rows.length?rows.map((j:any)=><div key={j._id} className="bg-white dark:bg-slate-800 rounded-3xl shadow p-5 flex gap-4">
      {j.photo_url&&<img src={j.photo_url} alt="" className="w-28 h-28 object-cover rounded-2xl shrink-0" onError={(e:any)=>{e.target.style.display='none'}}/>}
      <div><b>{j.title}</b> <span className="text-xs bg-sky-50 dark:bg-slate-700 px-2 py-0.5 rounded-full">{j.mood}</span><p className="text-sm text-slate-500 mt-1">{j.notes}</p><p className="text-xs text-slate-400 mt-1">{j.created_at}</p></div></div>):<p className="text-sm">No entries yet — write your first memory above.</p>}</div>
  </div>
}

export function BookingsPage(){
  const [rows,setRows]=useState<any[]>([]); const [form,setForm]=useState<any>({booking_type:'Hotel',provider:'',reference:'',amount_inr:5000,cancellation_deadline:'',refund_policy:'',status:'planned'})
  const load=()=>api('/api/bookings').then(setRows).catch(()=>{})
  useEffect(()=>{load()},[])
  async function patch(id:string,body:any){ await api(`/api/bookings/${id}`,{method:'PATCH',body:JSON.stringify(body)}); load() }
  return <div><h1 className="text-3xl font-extrabold mb-1">🎫 Booking Management</h1><p className="text-slate-500 mb-6">Track references, deadlines and refund terms you enter (TravelGenie never fabricates booking confirmations).</p>
    <Card title="Add booking"><div className="grid md:grid-cols-3 gap-3">
      <label className={lbl}>Type<select value={form.booking_type} onChange={e=>setForm({...form,booking_type:e.target.value})} className={inp}>{['Hotel','Flight','Train','Bus','Activity','Other'].map(x=><option key={x}>{x}</option>)}</select></label>
      <label className={lbl}>Provider<input value={form.provider} onChange={e=>setForm({...form,provider:e.target.value})} className={inp}/></label>
      <label className={lbl}>Reference<input value={form.reference} onChange={e=>setForm({...form,reference:e.target.value})} className={inp}/></label>
      <label className={lbl}>Amount ₹<input type="number" value={form.amount_inr} onChange={e=>setForm({...form,amount_inr:+e.target.value})} className={inp}/></label>
      <label className={lbl}>Cancellation deadline<input type="date" value={form.cancellation_deadline} onChange={e=>setForm({...form,cancellation_deadline:e.target.value})} className={inp}/></label>
      <label className={lbl}>Refund policy (as provided)<input value={form.refund_policy} onChange={e=>setForm({...form,refund_policy:e.target.value})} className={inp}/></label></div>
      <button onClick={async()=>{await post('/api/bookings',{...form,trip_id:lastTripId()||undefined}); load()}} className="mt-3 bg-sky-600 text-white px-5 py-2 rounded-full font-bold">Add booking</button></Card>
    <div className="mt-5 space-y-3">{rows.map((b:any)=><div key={b._id} className="bg-white dark:bg-slate-800 rounded-2xl shadow p-4 flex flex-wrap justify-between gap-3 items-center">
      <span><b>{b.booking_type}: {b.provider||'(no provider)'}</b> <span className="text-xs uppercase bg-sky-50 dark:bg-slate-700 px-2 py-0.5 rounded-full">{b.status}</span><div className="text-sm text-slate-500">Ref {b.reference} • {b.amount_inr?inr(b.amount_inr):''} • cancel by {b.cancellation_deadline||'-'} • {b.refund_policy}</div></span>
      <select value={b.status} onChange={e=>patch(b._id,{status:e.target.value})} className="border rounded-xl px-2 py-1.5 dark:bg-slate-800 dark:border-slate-600 text-sm">{['planned','confirmed','cancelled','completed'].map(s=><option key={s}>{s}</option>)}</select></div>)}
    {!rows.length&&<p className="text-sm mt-3">No bookings tracked yet.</p>}</div>
  </div>
}

export function OfflinePage(){
  const [online,setOnline]=useState(navigator.onLine); const [cached,setCached]=useState<any[]>([])
  useEffect(()=>{ const on=()=>setOnline(true),off=()=>setOnline(false); window.addEventListener('online',on); window.addEventListener('offline',off)
    try{ const raw=localStorage.getItem('tg_last_trip'); if(raw) setCached([JSON.parse(raw)]) }catch{}
    return ()=>{window.removeEventListener('online',on); window.removeEventListener('offline',off)} },[])
  function downloadTrip(){ const raw=localStorage.getItem('tg_last_trip'); if(!raw)return; const blob=new Blob([raw],{type:'application/json'}); const a=document.createElement('a'); a.href=URL.createObjectURL(blob); a.download='travelgenie-trip-offline.json'; a.click() }
  return <div><h1 className="text-3xl font-extrabold mb-1">📴 Offline Travel Mode</h1><p className="text-slate-500 mb-6">Your latest trip is cached on this device (localStorage + service worker in production builds). Everything below works offline.</p>
    <div className={`p-4 rounded-2xl font-bold mb-5 ${online?'bg-emerald-50 text-emerald-700':'bg-rose-50 text-rose-700'}`}>{online?'🟢 You are ONLINE':'🔴 You are OFFLINE — cached trip data below is available'}</div>
    <div className="grid md:grid-cols-2 gap-5">
      <Card title="Cached trip">{cached.length?<div><b>{cached[0].destination?.name}</b><p className="text-sm text-slate-500 mt-1">{cached[0].selected_transport?.mode} • {cached[0].selected_hotel?.name}</p>
        <ol className="text-sm mt-2 list-decimal ml-5">{(cached[0].itinerary||[]).flatMap((d:any)=>d.all_attractions||[]).slice(0,8).map((a:any)=><li key={a.name}>{a.name}</li>)}</ol>
        <button onClick={downloadTrip} className="mt-3 bg-sky-600 text-white px-5 py-2 rounded-full font-bold">⬇ Download trip JSON</button></div>:<p className="text-sm">No cached trip — generate a plan in the Planner (it caches automatically).</p>}</Card>
      <Card title="How offline works"><ul className="text-sm space-y-1 list-disc ml-5"><li>App shell is cached by the service worker (`sw.js`, production builds).</li><li>Your last trip is saved in localStorage and shown above without network.</li><li>Download the JSON as a portable backup to open anywhere.</li><li>Live weather/prices need connection — they are labelled when fetched.</li></ul></Card>
    </div></div>
}
