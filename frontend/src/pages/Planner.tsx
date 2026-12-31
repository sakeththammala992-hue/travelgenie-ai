import {useEffect,useState} from 'react'
import {api,post,inr,API_BASE} from '../api'
import {PieChart} from '../charts'

export default function Planner({onPlanned}:{onPlanned:(t:any)=>void}){
  const [origins,setOrigins]=useState<string[]>([])
  const [form,setForm]=useState<any>({origin:'Delhi',days:4,travellers:2,budget:80000,start_date:'2026-12-20',traveller_type:'family',interests:['heritage','culture'],hotel_category:'mid',preferred_transport:'Flight'})
  const [plan,setPlan]=useState<any>(null); const [busy,setBusy]=useState(false); const [err,setErr]=useState('')
  useEffect(()=>{api('/api/origins').then(setOrigins).catch(()=>{})},[])
  const set=(k:string,v:any)=>setForm((f:any)=>({...f,[k]:v}))
  async function submit(e:any){e.preventDefault(); setBusy(true); setErr('')
    try{const r=await post('/api/trips/plan',form); setPlan(r); onPlanned(r); localStorage.setItem('tg_last_trip',JSON.stringify(r)); if(r.trip_id) localStorage.setItem('tg_last_trip_id',r.trip_id)}
    catch(ex:any){setErr(String(ex.message||ex))} finally{setBusy(false)}}
  const inp="w-full border rounded-xl px-3 py-2 dark:bg-slate-800 dark:border-slate-600"
  return <div><h1 className="text-3xl font-extrabold">AI Travel Planner</h1><p className="text-slate-500 mb-6">Coordinator → Destination · Transport · Hotel · Budget · Itinerary · Risk · Learning agents</p>
  <form onSubmit={submit} className="bg-white dark:bg-slate-800 rounded-3xl shadow p-6 grid md:grid-cols-3 gap-4">
    <label>Starting city<select className={inp} value={form.origin} onChange={e=>set('origin',e.target.value)}>{origins.map(o=><option key={o}>{o}</option>)}</select></label>
    <label>Start date<input type="date" className={inp} value={form.start_date} onChange={e=>set('start_date',e.target.value)}/></label>
    <label>Destination (optional — leave auto)<input className={inp} placeholder="auto-recommend" onChange={e=>set('destination_id',e.target.value||undefined)}/></label>
    <label>Days<input type="number" min={1} max={30} className={inp} value={form.days} onChange={e=>set('days',+e.target.value)}/></label>
    <label>Travellers<input type="number" min={1} className={inp} value={form.travellers} onChange={e=>set('travellers',+e.target.value)}/></label>
    <label>Total budget (₹)<input type="number" className={inp} value={form.budget} onChange={e=>set('budget',+e.target.value)}/></label>
    <label>Traveller type<select className={inp} value={form.traveller_type} onChange={e=>set('traveller_type',e.target.value)}>{['family','couples','friends','adventure','luxury','budget'].map(x=><option key={x}>{x}</option>)}</select></label>
    <label>Transport<select className={inp} value={form.preferred_transport} onChange={e=>set('preferred_transport',e.target.value)}>{['Flight','Train','Bus','Private Car'].map(x=><option key={x}>{x}</option>)}</select></label>
    <label>Hotel category<select className={inp} value={form.hotel_category} onChange={e=>set('hotel_category',e.target.value)}>{['budget','mid','premium','luxury'].map(x=><option key={x}>{x}</option>)}</select></label>
    <label className="md:col-span-3">Interests (comma separated)<input className={inp} value={(form.interests||[]).join(', ')} onChange={e=>set('interests',e.target.value.split(',').map((s:string)=>s.trim()).filter(Boolean))}/></label>
    <button disabled={busy} className="md:col-span-3 bg-sky-600 hover:bg-sky-700 text-white font-bold py-3 rounded-full disabled:opacity-50">{busy?'Agents collaborating…':'✨ Generate Plan with 7 Agents'}</button>
    {err&&<div className="md:col-span-3 bg-rose-50 text-rose-700 p-3 rounded-xl">{err}</div>}
  </form>
  {plan&&<PlanResult plan={plan}/>}
  </div>
}
export function PlanResult({plan}:{plan:any}){
  const [local,setLocal]=useState<any>(plan)
  const [dragged,setDragged]=useState<any>(null); const [overDay,setOverDay]=useState<number|null>(null); const [shareMsg,setShareMsg]=useState('')
  useEffect(()=>setLocal(plan),[plan])
  if(!local) return null
  const bal=local.budget_plans?.plans?.['Balanced Travel Plan']
  const pie=bal?Object.entries(bal.categories_pct||{}).map(([k,v])=>({name:k,value:v} as any)):[]
  function removeAct(day:number,name:string){ setLocal((p:any)=>({...p,itinerary:p.itinerary.map((d:any)=>d.day!==day?d:{...d,all_attractions:d.all_attractions.filter((a:any)=>a.name!==name)})})) }
  function addAlt(day:number,a:any){ setLocal((p:any)=>({...p,itinerary:p.itinerary.map((d:any)=>d.day!==day?d:{...d,all_attractions:[...d.all_attractions,a]})})) }
  function moveAct(toDay:number){ if(!dragged) return; const {fromDay,attraction}=dragged
    setLocal((p:any)=>{ let moved:any=null; const stripped=p.itinerary.map((d:any)=>{ if(d.day===fromDay){ moved=d.all_attractions.find((a:any)=>a.name===attraction.name); return {...d,all_attractions:d.all_attractions.filter((a:any)=>a.name!==attraction.name)} } return d })
      return {...p,itinerary:stripped.map((d:any)=>d.day===toDay&&moved?{...d,all_attractions:[...d.all_attractions,moved]}:d)} })
    setDragged(null); setOverDay(null) }
  async function doShare(){ try{ const r=await post(`/api/trips/${local.trip_id}/share`,{}); const url=`${location.origin}${r.share_path}`; await navigator.clipboard.writeText(url).catch(()=>{}); setShareMsg(`🔗 Share link copied: ${url}`) }catch(e:any){ setShareMsg(String(e.message||e)) } }
  const enc=encodeURIComponent
  const hotelBookUrl=`https://www.booking.com/searchresults.en.html?ss=${enc((local.destination?.name||'')+' '+(local.selected_hotel?.name||''))}`
  const flightBookUrl=`https://www.google.com/travel/flights?q=${enc(`flights from ${local.request?.origin||'Delhi'} to ${local.destination?.name||''}`)}`
  return <section className="mt-8 space-y-6">
    <div className="bg-gradient-to-r from-indigo-600 to-sky-600 text-white rounded-3xl p-6"><h2 className="text-2xl font-extrabold">{local.selected_transport?.mode} → {local.destination?.name} • {local.selected_hotel?.name}</h2>
      <p className="opacity-90 text-sm mt-1">{local.data_disclaimer}</p>
      <div className="flex flex-wrap gap-2 mt-3">{(local.agents_status||[]).map((a:any)=><span key={a.agent} className="bg-white/15 text-xs px-3 py-1 rounded-full">✓ {a.agent}</span>)}</div></div>

    <div className="grid lg:grid-cols-2 gap-6">
      <Card title="🏆 Ranked Destinations (Destination Agent)">{(local.ranked_destinations||[]).slice(0,5).map((d:any)=><div key={d.id} className="border-b py-2 dark:border-slate-700"><b>{d.name}</b> <span className="text-sky-600 font-bold">score {d.score}</span><div className="text-xs text-slate-500">{d.reasons.join(' · ')}</div></div>)}</Card>
      <Card title="🚌 Transport Comparison (estimates)">{(local.transport_options||[]).map((o:any)=><div key={o.mode} className="flex justify-between border-b py-2 dark:border-slate-700"><span><b>{o.mode}</b> <span className="text-slate-500 text-sm">{o.duration_hours}h • {o.distance_km} km</span></span><span>{inr(o.total_inr)}{o.per_vehicle?' /vehicle':''}</span></div>)}
        <a href={flightBookUrl} target="_blank" rel="noreferrer" className="inline-block mt-3 text-sm font-bold bg-indigo-600 text-white px-4 py-2 rounded-full">✈️ Check live flight prices on Google Flights ↗</a>
        <span className="text-xs text-slate-400 ml-2">Partner link — prices are live on their site, not here.</span></Card>
    </div>

    <Card title="🏨 Hotels (estimated/sample — not live availability)"><div className="grid md:grid-cols-2 gap-3">{(local.hotels||[]).slice(0,8).map((h:any)=><div key={h.id} className="border rounded-2xl p-3 dark:border-slate-700"><b>{h.name}</b> <span className="text-xs uppercase bg-sky-50 dark:bg-slate-700 px-2 py-0.5 rounded-full">{h.category}</span><div className="text-sm text-slate-500">⭐ {h.rating} • {h.distance_to_center_km} km from centre • {h.amenities.join(', ')}</div><div className="font-bold text-sky-600">{inr(h.price_per_night_inr)}/night</div></div>)}</div>
      <a href={hotelBookUrl} target="_blank" rel="noreferrer" className="inline-block mt-3 text-sm font-bold bg-indigo-600 text-white px-4 py-2 rounded-full">🏨 Check live prices for “{local.selected_hotel?.name}” on Booking.com ↗</a></Card>

    <div className="grid lg:grid-cols-5 gap-6">
      <div className="lg:col-span-3"><Card title="🗓️ Day-wise Interactive Itinerary (drag activities between days)">
        <p className="text-xs text-slate-400 mb-2">💡 Drag any activity onto another day to move it. Changes apply instantly in this view (use Replan/Simulate to save variants).</p>
        {(local.itinerary||[]).map((d:any)=><div key={d.day} onDragOver={(e:any)=>{e.preventDefault(); setOverDay(d.day)}} onDragLeave={()=>setOverDay(null)} onDrop={()=>moveAct(d.day)} className={`mb-4 border-2 rounded-2xl p-4 dark:border-slate-700 ${overDay===d.day?'border-sky-500 bg-sky-50 dark:bg-sky-900/30':'border-transparent'}`}><h4 className="font-extrabold">Day {d.day} <span className="text-sm text-slate-500 font-normal">est. tickets {inr(d.day_cost_inr)} • {d.all_attractions.reduce((s:number,a:any)=>s+a.duration_hours,0).toFixed(1)}h planned</span></h4>
          {d.all_attractions.map((a:any)=><div key={a.name} draggable onDragStart={()=>setDragged({fromDay:d.day,attraction:a})} className="flex justify-between items-center py-1.5 border-b dark:border-slate-700 cursor-grab active:cursor-grabbing hover:bg-slate-50 dark:hover:bg-slate-700/50 rounded px-1"><span>⠿ 📍 <b>{a.name}</b> <span className="text-xs text-slate-500">{a.duration_hours}h • opens {a.opens} • {a.tag}</span></span><button onClick={()=>removeAct(d.day,a.name)} className="text-rose-500 text-sm font-bold">Remove</button></div>)}
          <div className="text-xs text-slate-500 mt-2">{d.food_recommendation}</div>
          <div className="mt-2 flex flex-wrap gap-1 items-center"><span className="text-xs font-bold">Add alternative:</span>{(local.alternatives||[]).map((a:any)=><button key={a.name} onClick={()=>addAlt(d.day,a)} className="text-xs bg-emerald-50 dark:bg-slate-700 px-2 py-1 rounded-full">+ {a.name}</button>)}</div>
        </div>)}
      </Card></div>
      <div className="lg:col-span-2 space-y-6">
        <Card title="💰 Budget — Balanced Plan"><PieChart data={pie}/>
          {bal&&<div>{Object.entries(bal).filter(([k])=>k.endsWith('_inr')).map(([k,v]:any)=><div key={k} className="flex justify-between text-sm py-1 border-b dark:border-slate-700"><span className="capitalize">{k.replace(/_inr$/,'')}</span><b>{inr(v)}</b></div>)}
          <div className="flex justify-between font-extrabold mt-2"><span>Total</span><span>{inr(bal.total_inr)} ({bal.budget_utilisation_pct}% of budget)</span></div>
          <div className="text-sm text-slate-500 mt-1">Per person {inr(bal.per_person_inr)} • Per day {inr(bal.per_day_inr)}</div></div>}
          <hr className="my-3 dark:border-slate-700"/>
          {(local.budget_plans?.savings_recommendations||[]).map((s:string)=><p key={s} className="text-sm">💡 {s}</p>)}
          <div className="mt-3">{Object.entries(local.budget_plans?.plans||{}).map(([k,v]:any)=><div key={k} className="flex justify-between text-sm"><span>{k}</span><b>{inr(v.total_inr)}</b></div>)}</div>
        </Card>
        <Card title="⚠️ Bayesian Risk (Module VIII)"><p>Overall success <b>{Math.round((local.risk_analysis?.overall_success_probability||0)*100)}%</b> • Delay risk {Math.round((local.risk_analysis?.delay_risk||0)*100)}% • Overrun {Math.round((local.risk_analysis?.overrun_risk||0)*100)}% • <b>{local.risk_analysis?.risk_level}</b></p>
          {(local.risk_analysis?.recommendations||[]).map((r:string)=><p key={r} className="text-sm mt-1 dark:text-slate-300">• {r}</p>)}</Card>
        <Card title="🤖 Learning Profile (Module IX)"><p className="text-sm">Predicted traveller profile: <b>{local.learning_analysis?.predicted_profile||'—'}</b></p>
          <p className="text-sm">Decision-tree CV accuracy: <b>{local.learning_analysis?.decision_tree?.cv_accuracy}</b> • kNN: <b>{local.learning_analysis?.decision_tree?.knn_cv_accuracy}</b></p>
          <p className="text-sm">RL policy: {JSON.stringify(local.learning_analysis?.reinforcement?.learned_policy||{})}</p></Card>
      </div>
    </div>
    {(local.agent_activity||local.weather||local.budget_v2)&&<div className="grid lg:grid-cols-2 gap-6">
      <Card title="🤖 Agent Activity Center (10 agents)">
        {(local.agent_activity||[]).map((a:any)=><div key={a.agent} className="border-b py-2 dark:border-slate-700 text-sm"><b>{a.agent}</b> <span className="text-emerald-600 font-bold">✓ {a.status}</span><div className="text-slate-500">{a.task}{a.findings?` — ${a.findings}`:''}</div></div>)}
        {(local.itinerary_conflicts||[]).map((c:any)=><p key={c.message} className="text-sm mt-1">⚠️ {c.message}</p>)}
      </Card>
      <div className="space-y-6">
        <Card title={`🌤️ Weather Intelligence — ${local.weather?.destination||''}`}>
          <p className="text-sm"><b>Source:</b> {local.weather?.source} {local.weather?.is_estimated?'(estimated)':'(live)'} • fetched {local.weather?.fetched_at}</p>
          <p className="text-sm mt-1">{local.weather?.current_temperature_c!=null?`${local.weather.current_temperature_c}°C now, ${local.weather.today_min_c}–${local.weather.today_max_c}°C today`:local.weather?.note}</p>
          {local.weather?.precipitation_probability_pct!=null&&<p className="text-sm">Rain probability today: {local.weather.precipitation_probability_pct}%</p>}
        </Card>
        <Card title="🛡️ Safety Agent">{(local.safety?.advisories||[]).map((s:string)=><p key={s} className="text-sm mt-1">• {s}</p>)}</Card>
      </div>
      <Card title="🍽️ Food & Restaurants near your hotel">{(local.food_recommendations||[]).map((r:any)=><div key={r.name} className="flex justify-between border-b py-2 dark:border-slate-700 text-sm"><span><b>{r.name}</b> <span className="text-slate-500">{r.cuisine} • ⭐{r.rating} • {r.distance_from_hotel_km} km</span></span><span>{inr(r.avg_cost_per_person_inr)}/person</span></div>)}</Card>
      <Card title="💰 Budget v2 — Economy / Balanced / Premium">
        {['Economy Plan','Balanced Plan','Premium Plan'].map((p:string)=>local.budget_v2?.[p]&&<div key={p} className="flex justify-between border-b py-2 dark:border-slate-700 text-sm"><span><b>{p}</b> <span className="text-slate-500">pp {inr(local.budget_v2[p].per_person_inr)} • daily limit pp {inr(local.budget_v2[p].daily_spending_limit_per_person_inr)}</span></span><b>{inr(local.budget_v2[p].total_inr)}</b><span className="text-slate-400">{local.budget_v2[p].budget_utilisation_pct}%</span></div>)}
        <p className="text-xs text-slate-400 mt-2">{local.budget_v2?._formula} — full comparison &amp; budget adjuster on the Budget page.</p>
      </Card>
    </div>}
    {(local.uninformed_search||local.csp_analysis)&&<Card title="🎓 Modules I–IX In This Plan (2026 Guidelines)">
      <div className="grid md:grid-cols-2 gap-x-8 text-sm">
        <div><b>Module I — Performance (live)</b>
          <div className="py-1 border-b dark:border-slate-700 flex justify-between"><span>Budget utilisation</span><b>{local.agent_performance?.budget_utilisation_pct}% ({local.agent_performance?.within_budget?'within ✓':'OVER'})</b></div>
          <div className="py-1 border-b dark:border-slate-700 flex justify-between"><span>Days within 8.5h / duplicates</span><b>{local.agent_performance?.itinerary_days_within_8_5h} / {local.agent_performance?.duplicate_attractions}</b></div>
          <div className="py-1 border-b dark:border-slate-700 flex justify-between"><span>Bayesian success prob.</span><b>{local.agent_performance?.bayesian_overall_success_probability}</b></div>
          <div className="py-1 flex justify-between"><span>Learning CV accuracy</span><b>{local.agent_performance?.learning_cv_accuracy}</b></div></div>
        <div><b>Modules II · IV · V</b>
          <div className="py-1 border-b dark:border-slate-700 flex justify-between"><span>II UCS cheapest route</span><b>{(local.uninformed_search?.comparison?.ucs?.path||[]).join(' → ')||'—'} {local.uninformed_search?.comparison?.ucs?.cost_inr?`• ${inr(local.uninformed_search.comparison.ucs.cost_inr)}`:''}</b></div>
          <div className="py-1 border-b dark:border-slate-700 flex justify-between"><span>IV CSP feasible?</span><b>{local.csp_analysis?.feasible?'✓ '+JSON.stringify(local.csp_analysis.solution):'UNSAT (see Budget)'}</b></div>
          <div className="py-1 border-b dark:border-slate-700 flex justify-between"><span>IV Minimax robust choice</span><b>{local.game_analysis?.robust_choice_alpha_beta} (α-β leaves {local.game_analysis?.leaves_evaluated_alpha_beta}/{local.game_analysis?.leaves_evaluated_minimax})</b></div>
          <div className="py-1 flex justify-between"><span>V Top recommendations</span><b>{(local.inference_analysis?.top_recommendations||[]).join(', ')||'—'}</b></div></div>
      </div>
      <p className="text-xs text-slate-400 mt-2">Full live traces for every module: open the <b>🎓 Modules I–IX Lab</b> page. Modules III/VII traces below; VI in KB answers; VIII/IX cards above.</p>
    </Card>}
    <Card title="🔍 Search & Planning Traces (Modules III & VII)"><pre className="text-xs overflow-auto max-h-72">{JSON.stringify({astar:local.search_analysis?.astar,hill:local.search_analysis?.hill_climbing?.cost_km,beam:local.search_analysis?.beam?.cost_km,planner_state_space:local.planner_analysis?.state_space?.found,partial_order:local.planner_analysis?.partial_order?.order},null,2)}</pre>
      <div className="flex flex-wrap gap-2 mt-3 items-center">
        <a className="bg-indigo-600 text-white px-5 py-2 rounded-full font-bold" href={`${API_BASE}/api/reports/${local.trip_id}/pdf`} target="_blank" rel="noreferrer">⬇ Download PDF Report</a>
        <a className="bg-emerald-600 text-white px-5 py-2 rounded-full font-bold" href={`${API_BASE}/api/trips/${local.trip_id}/calendar.ics`}>📅 Add to Calendar (.ics)</a>
        <button onClick={doShare} className="bg-sky-600 text-white px-5 py-2 rounded-full font-bold">🔗 Share trip link</button>
        <a className="bg-green-600 text-white px-5 py-2 rounded-full font-bold" target="_blank" rel="noreferrer" href={`https://wa.me/?text=${enc(`My ${local.destination?.name} trip plan from TravelGenie AI`)}`}>💬 WhatsApp</a>
      </div>
      {shareMsg&&<p className="text-sm mt-2 text-sky-600 break-all">{shareMsg}</p>}</Card>
  </section>
}
export function Card({title,children}:any){return <div className="bg-white dark:bg-slate-800 rounded-3xl shadow p-6"><h3 className="font-extrabold text-lg mb-3">{title}</h3>{children}</div>}
