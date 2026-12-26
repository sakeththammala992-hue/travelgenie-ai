import {useEffect,useState} from 'react'
import {api,post,inr} from '../api'
import {Card} from './Planner'
import {BarChart,Bar,XAxis,YAxis,Tooltip,ResponsiveContainer,CartesianGrid} from 'recharts'

function useLastTrip(){
  const [trip,setTrip]=useState<any>(null); const [err,setErr]=useState('')
  useEffect(()=>{(async()=>{
    try{
      const id=localStorage.getItem('tg_last_trip_id')
      if(id){ const t=await api('/api/trips/'+id); setTrip(t.result); return }
      const raw=localStorage.getItem('tg_last_trip'); if(raw){ setTrip(JSON.parse(raw)); return }
      const list=await api('/api/trips'); if(list?.length){ const t=await api('/api/trips/'+list[list.length-1]._id); setTrip(t.result) }
    }catch(e:any){ setErr(String(e.message||e)) }
  })()},[])
  return {trip,err}
}
const inp="w-full border rounded-xl px-3 py-2 dark:bg-slate-800 dark:border-slate-600 mt-1"
const lbl="block text-sm font-semibold"

export function AgentCenterPage(){
  const {trip}=useLastTrip()
  if(!trip) return <div><h1 className="text-3xl font-extrabold mb-3">Agent Activity Center</h1><Card title="No trip yet"><p className="text-sm">Generate a plan in the AI Travel Planner first — the 10 agents' live activity will appear here.</p></Card></div>
  return <div><h1 className="text-3xl font-extrabold mb-1">Agent Activity Center</h1><p className="text-slate-500 mb-6">Master agent delegated, specialists executed, master validated &amp; combined — for <b>{trip.destination?.name}</b>.</p>
    <div className="grid md:grid-cols-2 gap-4">{(trip.agent_activity||[]).map((a:any,i:number)=><div key={a.agent} className="bg-white dark:bg-slate-800 rounded-3xl shadow p-5">
      <div className="flex justify-between"><b>{i+1}. {a.agent}</b><span className="text-xs bg-emerald-100 text-emerald-700 px-2 py-1 rounded-full font-bold">✓ {a.status}</span></div>
      <p className="text-sm text-slate-500 mt-1">{a.task}</p>
      {a.findings&&<p className="text-sm mt-2"><b>Retrieved:</b> {a.findings}</p>}
      {(a.recommendations||[]).map((r:string)=><p key={r} className="text-sm mt-1">💡 {r}</p>)}
    </div>)}</div>
    <div className="mt-4"><Card title="Final combined output"><pre className="text-xs overflow-auto max-h-64">{JSON.stringify({destination:trip.destination?.name,transport:trip.selected_transport?.mode,hotel:trip.selected_hotel?.name,balanced_v1:trip.budget_plans?.plans?.['Balanced Travel Plan']?.total_inr,weather_source:trip.weather?.source,conflicts:trip.itinerary_conflicts},null,2)}</pre></Card></div>
  </div>
}

export function BudgetPage(){
  const {trip}=useLastTrip(); const [target,setTarget]=useState(40000); const [adj,setAdj]=useState<any>(null); const [exps,setExps]=useState<any>(null)
  useEffect(()=>{ const id=localStorage.getItem('tg_last_trip_id'); if(id) api(`/api/expenses?trip_id=${id}`).then(setExps).catch(()=>{}) },[])
  if(!trip?.budget_v2) return <div><h1 className="text-3xl font-extrabold mb-3">Budget Optimization Dashboard</h1><Card title="No planned trip found"><p className="text-sm">Generate a plan first (AI Travel Planner), then compare Economy / Balanced / Premium here.</p></Card></div>
  const b2=trip.budget_v2; const plans=['Economy Plan','Balanced Plan','Premium Plan']
  const keys=['transport_inr','accommodation_inr','food_inr','sightseeing_inr','activities_inr','shopping_inr','emergency_reserve_inr','miscellaneous_inr','total_inr']
  const chart=plans.map(p=>({plan:p.replace(' Plan',''),total:b2[p].total_inr}))
  const byCat=Object.entries(exps?.by_category||{}).map(([k,v])=>({category:k,amount:v}))
  async function adjust(){ const id=localStorage.getItem('tg_last_trip_id'); if(!id){setAdj({error:'No trip_id saved — generate a fresh plan.'});return}
    try{ setAdj(await post('/api/budget/adjust',{trip_id:id,target_budget:+target})) }catch(e:any){ setAdj({error:String(e.message||e)}) } }
  return <div><h1 className="text-3xl font-extrabold mb-1">Budget Optimization Dashboard</h1><p className="text-slate-500 mb-6">{trip.destination?.name} • user budget {trip.request?.budget?inr(trip.request.budget):'-'} • {b2._formula}</p>
    <div className="overflow-x-auto"><table className="w-full bg-white dark:bg-slate-800 rounded-3xl shadow overflow-hidden text-sm">
      <thead><tr className="bg-sky-50 dark:bg-slate-700"><th className="p-3 text-left">Category</th>{plans.map(p=><th key={p} className="p-3 text-right">{p}</th>)}</tr></thead>
      <tbody>{keys.map(k=><tr key={k} className={`border-t dark:border-slate-700 ${k==='total_inr'?'font-extrabold':''}`}><td className="p-3 capitalize">{k.replace(/_inr$/,'').replace(/_/g,' ')}</td>{plans.map(p=><td key={p} className="p-3 text-right">{inr(b2[p][k])}</td>)}</tr>)}
      {['per_person_inr','daily_spending_limit_per_person_inr','budget_utilisation_pct'].map(k=><tr key={k} className="border-t dark:border-slate-700 text-slate-500"><td className="p-3 capitalize">{k.replace(/_inr$/,'').replace(/_/g,' ')}</td>{plans.map(p=><td key={p} className="p-3 text-right">{k.endsWith('pct')?b2[p][k]+'%':inr(b2[p][k])}</td>)}</tr>)}
      </tbody></table></div>
    <div className="grid lg:grid-cols-2 gap-6 mt-6">
      <Card title="Plan totals"><ResponsiveContainer width="100%" height={240}><BarChart data={chart}><CartesianGrid strokeDasharray="3 3"/><XAxis dataKey="plan"/><YAxis/><Tooltip formatter={(v:any)=>inr(v)}/><Bar dataKey="total" fill="#0284c7" radius={[8,8,0,0]}/></BarChart></ResponsiveContainer></Card>
      <Card title="🤖 Intelligent Budget Adjustment"><p className="text-sm text-slate-500">Enter a target budget — the AI computes concrete cheaper-hotel / transport / activity levers with amounts.</p>
        <div className="flex gap-2 mt-3"><input type="number" value={target} onChange={e=>setTarget(+e.target.value)} className="border rounded-xl px-3 py-2 flex-1 dark:bg-slate-800 dark:border-slate-600"/><button onClick={adjust} className="bg-sky-600 text-white px-5 rounded-xl font-bold">Adjust</button></div>
        {adj?.error&&<p className="text-rose-600 text-sm mt-2">{adj.error}</p>}
        {adj?.suggestions&&<div className="mt-3 space-y-1">{adj.suggestions.map((s:string)=><p key={s} className="text-sm">💡 {s}</p>)}</div>}
      </Card>
    </div>
    {exps&&<div className="mt-6"><Card title={`Tracked expenses (actual): ${inr(exps.total_tracked_inr||0)}`}>
      {byCat.length?<ResponsiveContainer width="100%" height={220}><BarChart data={byCat}><XAxis dataKey="category"/><YAxis/><Tooltip formatter={(v:any)=>inr(v)}/><Bar dataKey="amount" fill="#059669" radius={[8,8,0,0]}/></BarChart></ResponsiveContainer>:<p className="text-sm text-slate-500">No expenses tracked yet — add some in Expense Tracker.</p>}
      {exps.planned_balanced&&<p className="text-sm mt-2">Planned (Balanced): {inr(exps.planned_balanced.total_inr)} • Remaining vs plan: {inr(exps.planned_balanced.total_inr-(exps.total_tracked_inr||0))}</p>}
    </Card></div>}
  </div>
}

export function GroupPage(){
  const [groups,setGroups]=useState<any[]>([]); const [gid,setGid]=useState(''); const [group,setGroup]=useState<any>(null)
  const [gname,setGname]=useState('Goa friends trip'); const [mname,setMname]=useState('')
  const [pref,setPref]=useState<any>({member_id:'',interests:'beach, food',budget_share_inr:10000})
  const [vote,setVote]=useState<any>({member_id:'',item_id:'goa',vote:1})
  const [exp,setExp]=useState<any>({title:'Hotel advance',amount_inr:9000,paid_by:'',split_among:''})
  const [msg,setMsg]=useState('')
  const load=async(id?:string)=>{ const list=await api('/api/groups').catch(()=>[]); setGroups(list); const use=id||gid; if(use){ setGroup(await api('/api/groups/'+use)) } }
  useEffect(()=>{load('')},[])
  async function act(fn:()=>Promise<any>,after?:string){ try{ await fn(); setMsg(after||'Done ✓'); load(gid) }catch(e:any){ setMsg(String(e.message||e)) } }
  return <div><h1 className="text-3xl font-extrabold mb-1">Group Travel Workspace</h1><p className="text-slate-500 mb-6">Invite members, collect preferences, vote, split expenses — AI flags conflicts &amp; compromises.</p>
    {msg&&<div className="bg-emerald-50 text-emerald-700 p-3 rounded-xl mb-4 text-sm">{msg}</div>}
    <div className="grid lg:grid-cols-3 gap-5">
      <Card title="1 · Create / open group"><div className="flex gap-2"><input value={gname} onChange={e=>setGname(e.target.value)} className={inp}/><button onClick={()=>act(async()=>{const g=await post('/api/groups',{name:gname,owner_id:localStorage.getItem('tg_user')||'demo@travelgenie.ai'}); setGid(g._id); setGroup(g); load(g._id)},'Group created ✓')} className="bg-sky-600 text-white px-4 rounded-xl font-bold shrink-0">Create</button></div>
        <select value={gid} onChange={e=>{setGid(e.target.value); load(e.target.value)}} className={inp}>{groups.map((g:any)=><option key={g._id} value={g._id}>{g.name}</option>)}</select>
        {group&&<div className="mt-3 text-sm"><b>Members:</b> {(group.members||[]).map((m:any)=>m.name).join(', ')||'none yet'}</div>}</Card>
      <Card title="2 · Add member & preference">{group?<><input value={mname} onChange={e=>setMname(e.target.value)} placeholder="Member name" className={inp}/><button onClick={()=>act(()=>post(`/api/groups/${gid}/members`,{name:mname}))} className="mt-2 bg-slate-700 text-white px-4 py-2 rounded-xl font-bold">Add member</button>
        <select value={pref.member_id} onChange={e=>setPref({...pref,member_id:e.target.value})} className={inp}><option value="">Select member…</option>{(group.members||[]).map((m:any)=><option key={m.id} value={m.id}>{m.name}</option>)}</select>
        <input value={pref.interests} onChange={e=>setPref({...pref,interests:e.target.value})} placeholder="interests comma-separated" className={inp}/>
        <input type="number" value={pref.budget_share_inr} onChange={e=>setPref({...pref,budget_share_inr:+e.target.value})} placeholder="budget share ₹" className={inp}/>
        <button onClick={()=>act(()=>post(`/api/groups/${gid}/preferences`,{member_id:pref.member_id,interests:pref.interests.split(',').map((s:string)=>s.trim()),budget_share_inr:pref.budget_share_inr}))} className="mt-2 bg-sky-600 text-white px-4 py-2 rounded-xl font-bold">Save preference</button></>:<p className="text-sm">Create/open a group first.</p>}</Card>
      <Card title="3 · Vote & split expenses">{group?<><select value={vote.member_id} onChange={e=>setVote({...vote,member_id:e.target.value})} className={inp}><option value="">Member…</option>{(group.members||[]).map((m:any)=><option key={m.id} value={m.id}>{m.name}</option>)}</select>
        <input value={vote.item_id} onChange={e=>setVote({...vote,item_id:e.target.value})} placeholder="destination / hotel / activity id (e.g. goa)" className={inp}/>
        <div className="flex gap-2 mt-2"><button onClick={()=>act(()=>post(`/api/groups/${gid}/votes`,{member_id:vote.member_id,item_type:'destination',item_id:vote.item_id,vote:1}))} className="bg-emerald-600 text-white px-4 py-2 rounded-xl font-bold">👍 Vote</button><button onClick={()=>act(()=>post(`/api/groups/${gid}/votes`,{member_id:vote.member_id,item_type:'destination',item_id:vote.item_id,vote:-1}))} className="bg-rose-500 text-white px-4 py-2 rounded-xl font-bold">👎</button></div>
        <input value={exp.title} onChange={e=>setExp({...exp,title:e.target.value})} placeholder="Expense title" className={inp}/>
        <input type="number" value={exp.amount_inr} onChange={e=>setExp({...exp,amount_inr:+e.target.value})} className={inp}/>
        <input value={exp.paid_by} onChange={e=>setExp({...exp,paid_by:e.target.value})} placeholder="Paid by (name)" className={inp}/>
        <input value={exp.split_among} onChange={e=>setExp({...exp,split_among:e.target.value})} placeholder="Split among names, comma-separated" className={inp}/>
        <button onClick={()=>act(()=>post(`/api/groups/${gid}/expenses`,{title:exp.title,amount_inr:exp.amount_inr,paid_by:exp.paid_by,split_among:exp.split_among.split(',').map((s:string)=>s.trim()).filter(Boolean)}))} className="mt-2 bg-indigo-600 text-white px-4 py-2 rounded-xl font-bold">Add expense</button></>:null}</Card>
    </div>
    {group&&<div className="grid lg:grid-cols-3 gap-5 mt-5">
      <Card title="Vote tally"><pre className="text-sm">{JSON.stringify(group.vote_tally||{},null,2)}</pre></Card>
      <Card title="🤖 Preference conflicts & compromises">{(group.conflicts||[]).map((c:any,i:number)=><div key={i} className="text-sm border-b py-2 dark:border-slate-700"><b>{c.member}</b>: {c.issue}<br/><span className="text-slate-500">💡 {c.compromise}</span></div>)}</Card>
      <Card title="💸 Who owes whom"><pre className="text-sm">{JSON.stringify(group.settlement?.transfers||[],null,2)}</pre><p className="text-xs text-slate-400 mt-1">Balances: {JSON.stringify(group.settlement?.balances_inr||{})}</p></Card>
    </div>}
  </div>
}

export function DocumentsPage(){
  const [docs,setDocs]=useState<any[]>([]); const [file,setFile]=useState<any>(null); const [owner,setOwner]=useState(localStorage.getItem('tg_user')||'demo@travelgenie.ai')
  const [sel,setSel]=useState(''); const [q,setQ]=useState('What are the booking details?'); const [ans,setAns]=useState<any>(null); const [msg,setMsg]=useState('')
  const load=()=>api(`/api/documents?owner_id=${encodeURIComponent(owner)}`).then(setDocs).catch(()=>{})
  useEffect(()=>{load()},[owner])
  async function upload(){ if(!file)return; const fd=new FormData(); fd.append('file',file); fd.append('owner_id',owner)
    const res=await fetch('/api/documents/upload',{method:'POST',body:fd}); const j=await res.json().catch(()=>({}));
    if(!res.ok){ setMsg('Upload failed: '+JSON.stringify(j)); return } setMsg(`Uploaded ${j.filename} — extracted ${j.chars_extracted} chars.`); load() }
  return <div><h1 className="text-3xl font-extrabold mb-1">Travel Document Manager</h1><p className="text-slate-500 mb-6">Upload tickets / hotel confirmations (PDF or text, ≤8 MB). Text is extracted and indexed for RAG Q&amp;A. Documents are access-checked by owner id.</p>
    <Card title="Upload document"><label className={lbl}>Owner id<input value={owner} onChange={e=>{setOwner(e.target.value); localStorage.setItem('tg_user',e.target.value)}} className={inp}/></label>
      <input type="file" accept=".pdf,.txt,.md" onChange={e=>setFile(e.target.files?.[0])} className="mt-3 block"/>
      <button onClick={upload} disabled={!file} className="mt-3 bg-sky-600 disabled:opacity-40 text-white px-5 py-2 rounded-full font-bold">Upload & parse</button>
      {msg&&<p className="text-sm mt-2">{msg}</p>}</Card>
    <div className="mt-5"><Card title="Your documents">{docs.length?docs.map((d:any)=><div key={d._id} className="flex justify-between border-b py-2 dark:border-slate-700 text-sm"><span>📄 <b>{d.filename}</b> <span className="text-slate-400">{d.chars_extracted} chars • {d.created_at}</span></span><button onClick={()=>setSel(d._id)} className="text-sky-600 font-bold">Ask about this</button></div>):<p className="text-sm text-slate-500">None uploaded yet.</p>}</Card></div>
    {sel&&<div className="mt-5"><Card title="Ask your document"><div className="flex gap-2"><input value={q} onChange={e=>setQ(e.target.value)} className="flex-1 border rounded-xl px-3 py-2 dark:bg-slate-800 dark:border-slate-600"/><button onClick={async()=>setAns(await post(`/api/documents/${sel}/ask?owner_id=${encodeURIComponent(owner)}`,{question:q}))} className="bg-indigo-600 text-white px-5 rounded-xl font-bold">Ask</button></div>
      {ans&&<div className="mt-3">{(ans.chunks||[]).map((c:string,i:number)=><p key={i} className="text-sm bg-slate-50 dark:bg-slate-700 rounded-xl p-3 mt-2">{c}</p>)}</div>}</Card></div>}
  </div>
}

export function ExpensesPage(){
  const [rows,setRows]=useState<any>(null); const [form,setForm]=useState<any>({category:'Food',amount_inr:500,note:''})
  const tripId=localStorage.getItem('tg_last_trip_id')
  const load=()=>api(`/api/expenses${tripId?`?trip_id=${tripId}`:''}`).then(setRows).catch(()=>{})
  useEffect(()=>{load()},[])
  return <div><h1 className="text-3xl font-extrabold mb-1">Expense Tracker</h1><p className="text-slate-500 mb-6">Log spending against your current trip; planned-vs-actual is computed live.</p>
    <Card title="Add expense"><div className="grid md:grid-cols-4 gap-3">
      <label className={lbl}>Category<select value={form.category} onChange={e=>setForm({...form,category:e.target.value})} className={inp}>{['Transport','Hotel','Food','Sightseeing','Activities','Shopping','Misc'].map(c=><option key={c}>{c}</option>)}</select></label>
      <label className={lbl}>Amount ₹<input type="number" value={form.amount_inr} onChange={e=>setForm({...form,amount_inr:+e.target.value})} className={inp}/></label>
      <label className={lbl}>Note<input value={form.note} onChange={e=>setForm({...form,note:e.target.value})} className={inp}/></label>
      <button onClick={async()=>{await post('/api/expenses',{...form,trip_id:tripId}); load()}} className="self-end bg-sky-600 text-white px-5 py-2.5 rounded-xl font-bold">Add</button></div></Card>
    {rows&&<div className="mt-5"><Card title={`Total tracked: ${inr(rows.total_tracked_inr||0)}`}>
      {(rows.expenses||[]).map((e:any)=><div key={e._id} className="flex justify-between border-b py-2 dark:border-slate-700 text-sm"><span>{e.category} — {e.note}</span><b>{inr(e.amount_inr)}</b></div>)}
      {rows.planned_balanced&&<p className="text-sm mt-3">Planned Balanced total {inr(rows.planned_balanced.total_inr)} • remaining {inr(rows.planned_balanced.total_inr-(rows.total_tracked_inr||0))}</p>}
    </Card></div>}
  </div>
}

export function AlertsPage(){
  const {trip}=useLastTrip(); const [data,setData]=useState<any>(null); const [jobs,setJobs]=useState<any>(null); const [jobsMsg,setJobsMsg]=useState('')
  const loadJobs=()=>api('/api/jobs/status').then(setJobs).catch(()=>{})
  useEffect(()=>{loadJobs()},[])
  const load=()=>{ const id=localStorage.getItem('tg_last_trip_id'); api(`/api/alerts${id?`?trip_id=${id}`:''}`).then(setData).catch(()=>{}) }
  useEffect(()=>{load()},[])
  const sev:any={high:'border-rose-300 bg-rose-50 text-rose-700',medium:'border-amber-300 bg-amber-50 text-amber-700',low:'border-sky-200 bg-sky-50 text-sky-700',info:'border-slate-200 bg-slate-50 text-slate-600'}
  return <div><h1 className="text-3xl font-extrabold mb-1">Notifications Center</h1><p className="text-slate-500 mb-6">Alerts generated from your saved trip: computed budget/conflicts, Bayesian risks, and weather (source-labelled).</p>
    <button onClick={load} className="bg-sky-600 text-white px-5 py-2 rounded-full font-bold mb-4">↻ Refresh alerts</button>
    <div className="mb-5"><Card title="⏰ Background Monitoring Jobs">
      {jobs?<div className="text-sm"><p>Thread running: <b>{jobs.thread_running?'yes':'no'}</b> • checks every {jobs.interval_sec}s • SMTP configured: <b>{jobs.smtp_configured?'yes':'no (emails queued in-app)'}</b> • alert email: {jobs.alert_email}</p>
      <p className="text-xs text-slate-400 mt-1">{jobs.note}</p>
      <button onClick={async()=>{const r=await post('/api/jobs/run',{}); setJobsMsg(`Ran at ${r.ran_at}: checked ${r.checked_watchers} watchers, ${r.alerts.length} alert(s), ${r.emails.length} email(s) processed.`); loadJobs()}} className="mt-2 bg-emerald-600 text-white px-4 py-2 rounded-full font-bold text-sm">▶ Run background check now</button>
      {jobsMsg&&<p className="mt-2">{jobsMsg}</p>}
      {(jobs.recent_email_log||[]).map((e:any,i:number)=><p key={i} className="text-xs mt-1">✉️ {e.subject} → {e.to}: {e.result?.status}</p>)}</div>:<p className="text-sm">Loading job status…</p>}</Card></div>
    <div className="space-y-3">{(data?.alerts||[]).map((a:any,i:number)=><div key={i} className={`border rounded-2xl p-4 text-sm dark:bg-slate-800 ${sev[a.severity]||''}`}><b className="capitalize">{a.type.replace(/_/g,' ')}</b> <span className="text-xs uppercase font-bold">({a.severity}{a.is_estimated?' • estimated':''})</span><p className="mt-1">{a.message}</p><p className="text-xs opacity-70 mt-1">Source: {a.source}</p></div>)}
    {!data&&<p className="text-sm">Loading… generate a trip first if this stays empty.</p>}</div>
  </div>
}

export function ProfilePage(){
  const [uid,setUid]=useState(localStorage.getItem('tg_user')||'demo@travelgenie.ai')
  const [prefs,setPrefs]=useState<any>({hotel_category:'mid',preferred_transport:'Flight',traveller_type:'family',interests:'heritage, food',budget_category:'balanced'})
  const [msg,setMsg]=useState(''); const [visited,setVisited]=useState<any[]>([])
  useEffect(()=>{ api('/api/preferences/'+encodeURIComponent(uid)).then(r=>{ if(r.preferences?.interests) setPrefs({...r.preferences,interests:(r.preferences.interests||[]).join(', ')}) }).catch(()=>{})
    api('/api/trips').then((t:any)=>setVisited([...new Set((t||[]).map((x:any)=>x.destination).filter(Boolean))])).catch(()=>{}) },[uid])
  async function save(){ localStorage.setItem('tg_user',uid);
    const body={hotel_category:prefs.hotel_category,preferred_transport:prefs.preferred_transport,traveller_type:prefs.traveller_type,budget_category:prefs.budget_category,interests:String(prefs.interests).split(',').map((s:string)=>s.trim()).filter(Boolean)}
    await post('/api/preferences',{user_id:uid,preferences:body}); setMsg('Preferences saved — the autonomous planner will reuse them. ✓') }
  return <div className="max-w-2xl"><h1 className="text-3xl font-extrabold mb-1">Profile &amp; Travel Memory</h1><p className="text-slate-500 mb-6">Your approved preferences are remembered and used to fill gaps in future plans.</p>
    <Card title="Saved preferences"><label className={lbl}>User id / email<input value={uid} onChange={e=>setUid(e.target.value)} className={inp}/></label>
      <div className="grid md:grid-cols-2 gap-3 mt-3">
        <label className={lbl}>Preferred hotel type<select value={prefs.hotel_category} onChange={e=>setPrefs({...prefs,hotel_category:e.target.value})} className={inp}>{['budget','mid','premium','luxury'].map(x=><option key={x}>{x}</option>)}</select></label>
        <label className={lbl}>Transport<select value={prefs.preferred_transport} onChange={e=>setPrefs({...prefs,preferred_transport:e.target.value})} className={inp}>{['Flight','Train','Bus','Private Car'].map(x=><option key={x}>{x}</option>)}</select></label>
        <label className={lbl}>Travel style<select value={prefs.traveller_type} onChange={e=>setPrefs({...prefs,traveller_type:e.target.value})} className={inp}>{['family','couples','friends','adventure','luxury','budget'].map(x=><option key={x}>{x}</option>)}</select></label>
        <label className={lbl}>Budget category<select value={prefs.budget_category} onChange={e=>setPrefs({...prefs,budget_category:e.target.value})} className={inp}>{['economy','balanced','premium'].map(x=><option key={x}>{x}</option>)}</select></label>
      </div>
      <label className={lbl+" mt-3"}>Favourite interests<input value={prefs.interests} onChange={e=>setPrefs({...prefs,interests:e.target.value})} className={inp}/></label>
      <button onClick={save} className="mt-4 bg-sky-600 text-white px-6 py-2.5 rounded-full font-bold">Save preferences</button>
      {msg&&<p className="text-sm mt-2 text-emerald-600">{msg}</p>}</Card>
    <div className="mt-5"><Card title="Previously visited / planned destinations"><div className="flex flex-wrap gap-2">{visited.length?visited.map((v:string)=><span key={v} className="bg-sky-50 dark:bg-slate-700 px-3 py-1 rounded-full text-sm">{v}</span>):<p className="text-sm text-slate-500">No saved trips yet.</p>}</div></Card></div>
  </div>
}
