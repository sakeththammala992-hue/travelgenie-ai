import {useEffect,useState} from 'react'
import {api,post,inr,detectMyLocation,getSavedLocation,MyLocation} from '../api'
import {BarChart,Bar,XAxis,YAxis,Tooltip,ResponsiveContainer} from 'recharts'

export const DEST_IMAGES:Record<string,string>={
 jaipur:'https://images.unsplash.com/photo-1524492412937-b28090a5d357?auto=format&fit=crop&w=1100&q=70',
 manali:'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?auto=format&fit=crop&w=1100&q=70',
 goa:'https://images.unsplash.com/photo-1512343879784-a960bf40e7f2?auto=format&fit=crop&w=1100&q=70',
 alleppey:'https://images.unsplash.com/photo-1476514525535-07fb3b4ae5f1?auto=format&fit=crop&w=1100&q=70',
 ladakh:'https://images.unsplash.com/photo-1469474968028-56623f02e3e3?auto=format&fit=crop&w=1100&q=70',
 paris:'https://images.unsplash.com/photo-1502602898657-3e91760cbb34?auto=format&fit=crop&w=1100&q=70',
 bali:'https://images.unsplash.com/photo-1537996194471-e657df975ab4?auto=format&fit=crop&w=1100&q=70',
 dubai:'https://images.unsplash.com/photo-1512453979798-5ea266f8880c?auto=format&fit=crop&w=1100&q=70',
 kyoto:'https://images.unsplash.com/photo-1493976040374-85c8e12f0c0e?auto=format&fit=crop&w=1100&q=70',
 udaipur:'https://images.unsplash.com/photo-1524492412937-b28090a5d357?auto=format&fit=crop&w=1100&q=70',
 maldives:'https://images.unsplash.com/photo-1514282401047-d79a71a590e8?auto=format&fit=crop&w=1100&q=70',
 rishikesh:'https://images.unsplash.com/photo-1470071459604-3b5ec3a7fe05?auto=format&fit=crop&w=1100&q=70',
}
const GRAD=['from-sky-500 to-indigo-600','from-emerald-500 to-teal-600','from-orange-500 to-rose-600','from-violet-500 to-purple-700','from-cyan-500 to-blue-600','from-amber-500 to-orange-600']

export function Home({go,onPlanned}:{go:(p:string)=>void,onPlanned?:(t:any)=>void}){
  const [dests,setDests]=useState<any[]>([])
  const [reviews,setReviews]=useState<any>(null)
  const [nl,setNl]=useState('I want to travel from Hyderabad to Goa for 5 days with 3 friends. Our total budget is ₹40,000. We prefer beaches, adventure activities, affordable hotels, and good restaurants.')
  const [nlBusy,setNlBusy]=useState(false); const [nlMsg,setNlMsg]=useState<any>(null); const [answers,setAnswers]=useState<any>({})
  const [myLoc,setMyLoc]=useState<MyLocation|null>(()=>getSavedLocation()); const [locBusy,setLocBusy]=useState(false)
  async function useMyLoc(){
    setLocBusy(true)
    try{
      const loc=await detectMyLocation(); setMyLoc(loc)
      setNl(prev=>/\bfrom\s+[A-Za-z\s]+?\s+to\b/i.test(prev)?prev.replace(/\bfrom\s+[A-Za-z\s]+?\s+to\b/i,`from ${loc.city} to`):`From ${loc.city}, ${prev}`)
    }catch(e:any){ setNlMsg({error:e?.message||'Could not access your location. Please allow location permission.'}) }
    finally{ setLocBusy(false) }
  }
  useEffect(()=>{api('/api/destinations').then(setDests).catch(()=>{}); api('/api/reviews').then(setReviews).catch(()=>{})},[])
  async function askAI(ans?:any){
    setNlBusy(true); setNlMsg(null)
    try{
      const r=await post('/api/planner/autonomous',{text:nl,answers:ans||answers,user_id:localStorage.getItem('tg_user')||'demo@travelgenie.ai'})
      if(r.needs_info){ setNlMsg(r) }
      else{ localStorage.setItem('tg_last_trip_id',r.trip_id); localStorage.setItem('tg_last_trip',JSON.stringify(r)); onPlanned?.(r); go('planner') }
    }catch(e:any){ setNlMsg({error:String(e.message||e)}) } finally{ setNlBusy(false) }
  }
  const AGENTS=[['Master Planner Agent','Coordinates & validates all specialists'],['Destination Research','KB frames, scoring, seasonality'],['Transport Research','Flight/train/bus/car estimates'],['Hotel Discovery','Tier, rating & location ranking'],['Itinerary Optimizer','A*/hill-climbing, conflict checks'],['Budget Manager','Economy/Balanced/Premium + reserves'],['Weather Intelligence','Live Open-Meteo forecasts'],['Food & Restaurants','Nearest to your hotel'],['Safety Agent','KB advisories + Bayesian risk'],['AI Companion','Ask about your saved trip']]
  return <div>
    <section className="relative rounded-[2rem] overflow-hidden shadow-2xl text-white">
      <div className="absolute inset-0 bg-gradient-to-br from-sky-700 via-indigo-700 to-violet-800"/>
      <img src="https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1800&q=70" alt="" className="absolute inset-0 w-full h-full object-cover opacity-50" onError={(e:any)=>{e.target.style.display='none'}}/>
      <div className="absolute inset-0 bg-gradient-to-t from-slate-900/70 via-transparent to-transparent"/>
      <div className="relative p-8 md:p-14">
        <div className="inline-flex bg-white/15 backdrop-blur px-4 py-1.5 rounded-full text-sm font-semibold">🧞 Multi-Agent AI Travel Platform</div>
        <h1 className="text-4xl md:text-6xl font-extrabold leading-tight mt-4 max-w-3xl">Describe your trip.<br/>Our agents plan everything.</h1>
        <p className="mt-3 max-w-2xl text-sky-100">Ten specialised agents research destinations, transport, hotels, food and weather — then optimise your itinerary and budget into a complete, editable travel plan.</p>
        <div className="mt-6 bg-white/95 dark:bg-slate-900/95 backdrop-blur rounded-3xl p-3 flex flex-col md:flex-row gap-2 max-w-3xl shadow-xl">
          <input value={nl} onChange={e=>setNl(e.target.value)} className="flex-1 text-slate-800 dark:text-slate-100 dark:bg-transparent px-4 py-3 rounded-2xl outline-none" placeholder="e.g. Hyderabad to Goa, 5 days, 3 friends, ₹40,000, beaches & adventure…"/>
          <button type="button" disabled={locBusy} onClick={useMyLoc} title="Detect where you are living" className="bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-slate-800 dark:text-slate-100 font-semibold px-4 py-3 rounded-2xl disabled:opacity-50 text-sm whitespace-nowrap">{locBusy?'Locating…':'📍 My Location'}</button>
          <button disabled={nlBusy} onClick={()=>askAI()} className="bg-gradient-to-r from-sky-600 to-indigo-600 text-white font-bold px-7 py-3 rounded-2xl disabled:opacity-50 shadow">{nlBusy?'Agents working…':'✨ Plan with AI'}</button>
        </div>
        {myLoc&&<div className="mt-2 text-xs text-sky-100">📍 Living location detected: <b>{myLoc.label||myLoc.city}</b> ({myLoc.lat}, {myLoc.lng})</div>}
        {nlMsg?.needs_info&&<div className="mt-4 bg-white/95 text-slate-800 rounded-2xl p-4 max-w-3xl">
          <b>🤖 A few quick questions before I plan:</b>
          {nlMsg.missing.map((m:any)=><label key={m.field} className="block mt-2 text-sm">{m.question}<input value={answers[m.field]||''} onChange={e=>setAnswers({...answers,[m.field]:e.target.value})} className="border rounded-xl px-3 py-2 w-full mt-1 dark:bg-slate-800 dark:border-slate-600" placeholder={m.field==='budget'?'e.g. 50000':m.field==='days'?'e.g. 4':''}/></label>)}
          <button disabled={nlBusy} onClick={()=>askAI()} className="mt-3 bg-sky-600 text-white px-5 py-2 rounded-full font-bold">Continue planning →</button></div>}
        {nlMsg?.error&&<div className="mt-4 bg-rose-100 text-rose-700 rounded-2xl p-3 max-w-3xl text-sm">{nlMsg.error}</div>}
        <div className="mt-8 grid grid-cols-2 md:grid-cols-4 gap-3 max-w-3xl">
          {[['10','Specialist Agents'],['A* + Beam','Route Search (Mod III)'],['Live Weather','Open-Meteo forecasts'],['3','Budget Plans']].map(([v,l])=><div key={l} className="bg-white/10 backdrop-blur rounded-2xl p-4"><div className="text-2xl font-bold">{v}</div><div className="text-xs text-sky-100">{l}</div></div>)}
        </div>
      </div>
    </section>

    <section className="mt-12"><h2 className="text-2xl font-extrabold">How TravelGenie works</h2>
      <div className="grid md:grid-cols-4 gap-4 mt-4">{[['1','Describe','Type your trip in natural language'],['2','Agents research','10 specialists compare options & check weather'],['3','AI optimises','Search + planning + Bayesian risk + budget'],['4','You approve','Edit the plan, track expenses, export PDF']].map(([n,t,d])=><div key={n} className="bg-white dark:bg-slate-800 rounded-3xl p-5 shadow"><div className="w-10 h-10 rounded-full bg-sky-600 text-white grid place-items-center font-extrabold">{n}</div><h3 className="font-bold mt-3">{t}</h3><p className="text-sm text-slate-500">{d}</p></div>)}</div>
    </section>

    <section className="mt-12"><h2 className="text-2xl font-extrabold">Meet your agent team</h2>
      <div className="grid md:grid-cols-5 gap-3 mt-4">{AGENTS.map(([t,d],i)=><button key={t} onClick={()=>go('agents')} className="text-left bg-white dark:bg-slate-800 rounded-2xl p-4 shadow hover:shadow-lg transition"><div className="text-xl">{['🧠','🌍','🚆','🏨','🗓️','💰','🌤️','🍽️','🛡️','💬'][i]}</div><div className="font-bold text-sm mt-1">{t}</div><div className="text-xs text-slate-500">{d}</div></button>)}</div>
    </section>

    <h2 className="text-2xl font-extrabold mt-12 mb-4">Popular destinations</h2>
    <div className="grid md:grid-cols-3 gap-5">
      {dests.map((d,i)=><article key={d.id} className="group bg-white dark:bg-slate-800 rounded-3xl overflow-hidden shadow hover:shadow-2xl transition">
        <div className={`relative h-44 bg-gradient-to-br ${GRAD[i%GRAD.length]} overflow-hidden`}>
          <img src={DEST_IMAGES[d.id]} alt={d.name} className="absolute inset-0 w-full h-full object-cover group-hover:scale-105 transition duration-500" onError={(e:any)=>{e.target.style.display='none'}}/>
          <div className="absolute inset-0 bg-gradient-to-t from-slate-900/70 to-transparent"/>
          <div className="absolute bottom-4 left-5 text-white"><div className="text-2xl font-extrabold">{d.name}</div><div className="text-sm opacity-85">{d.country} • Popularity {d.popularity}</div></div>
        </div>
        <div className="p-5"><p className="text-sm text-slate-600 dark:text-slate-300">{d.description}</p>
        <div className="flex flex-wrap gap-1 mt-3">{d.categories.map((c:string)=><span key={c} className="text-xs bg-sky-50 dark:bg-slate-700 text-sky-700 dark:text-sky-200 px-2 py-1 rounded-full">{c}</span>)}</div>
        <button onClick={()=>go('planner')} className="mt-4 text-sky-600 font-bold">Plan to {d.name} →</button></div></article>)}
    </div>

    <section className="mt-12 bg-white dark:bg-slate-800 rounded-3xl shadow p-6">
      <h2 className="text-xl font-extrabold">Traveller reviews <span className="text-sm font-normal text-slate-400">(live from saved feedback)</span></h2>
      {reviews&&reviews.count>0?<div><div className="text-3xl font-extrabold text-sky-600 mt-2">⭐ {reviews.average_rating} <span className="text-base text-slate-400">/ 5 from {reviews.count} review(s)</span></div>
        <div className="grid md:grid-cols-3 gap-3 mt-3">{reviews.reviews.slice(0,3).map((r:any)=><div key={r._id} className="border rounded-2xl p-4 dark:border-slate-700"><b>{'⭐'.repeat(r.rating)}</b><p className="text-sm mt-1">“{r.comment}”</p><p className="text-xs text-slate-400 mt-1">Destination: {r.destination_id}</p></div>)}</div></div>
      :<p className="text-sm text-slate-500 mt-2">No reviews yet — after a trip, rate it in <b>My Trips &amp; Reports</b> and it will appear here.</p>}
      <div className="flex gap-3 mt-5 flex-wrap"><button onClick={()=>go('planner')} className="bg-sky-600 text-white font-bold px-6 py-3 rounded-full">Start planning</button><button onClick={()=>go('ailab')} className="border dark:border-slate-600 font-bold px-6 py-3 rounded-full">Explore the AI Lab</button></div>
    </section>
  </div>
}
export function Dashboard(){
  const [s,setS]=useState<any>(null); const [err,setErr]=useState('')
  useEffect(()=>{api('/api/dashboard/stats').then(setS).catch(e=>setErr(String(e)))},[])
  if(err) return <div className="bg-rose-50 text-rose-700 p-4 rounded-xl">Backend not reachable: {err} — start it on port 8027 (or 8000).</div>
  if(!s) return <p>Loading live stats…</p>
  const chart=Object.entries(s.destinations_by_category||{}).map(([k,v])=>({category:k,count:v}))
  return <div><h1 className="text-3xl font-extrabold mb-1">Dashboard</h1><p className="text-slate-500 mb-6">All numbers computed live from the KB &amp; stored trips.</p>
    <div className="grid md:grid-cols-4 gap-4">
      {[['Stored trips',s.stored_trips],['Registered users',s.registered_users],['Destinations in KB',s.destinations_in_kb],['Attractions in KB',s.attractions_in_kb],['Total planned budget',inr(s.total_planned_budget_inr)]].map(([l,v]:any)=><div key={l} className="bg-white dark:bg-slate-800 rounded-2xl p-5 shadow"><div className="text-3xl font-extrabold text-sky-600">{v}</div><div className="text-sm text-slate-500">{l}</div></div>)}
    </div>
    <div className="bg-white dark:bg-slate-800 rounded-3xl p-6 shadow mt-6"><h3 className="font-bold mb-3">Destinations by category</h3>
    <ResponsiveContainer width="100%" height={260}><BarChart data={chart}><XAxis dataKey="category"/><YAxis allowDecimals={false}/><Tooltip/><Bar dataKey="count" fill="#0284c7" radius={[8,8,0,0]}/></BarChart></ResponsiveContainer></div>
  </div>
}
