import {useState} from 'react'
import {api,post,inr} from '../api'
import {Card} from './Planner'

// 🎓 Modules I-IX Lab — built for the live presentation (guidelines §5, §6).
// Every card runs the REAL algorithm on the backend and shows its trace.
// Demo order is I -> IX, matching the lecturer's module order.
const inp="border rounded-xl px-3 py-2 dark:bg-slate-800 dark:border-slate-600 text-sm"
const btn="bg-sky-600 text-white px-4 py-2 rounded-full font-bold text-sm disabled:opacity-50"
const CITIES=['Delhi','Jaipur','Agra','Udaipur','Manali','Mumbai','Hyderabad','Kolkata','Ahmedabad','Goa','Pune','Bengaluru','Chennai','Kochi']
const PLAN_REQ={origin:'Delhi',destination_id:'jaipur',days:4,travellers:2,budget:80000,start_date:'2026-12-20',preferred_transport:'Flight',hotel_category:'mid',traveller_type:'family',interests:['heritage','culture']}

function Json({data}:{data:any}){ return data?<details className="mt-3"><summary className="text-xs font-bold text-sky-600 cursor-pointer">Full trace (JSON)</summary><pre className="text-[11px] overflow-auto max-h-80 bg-slate-50 dark:bg-slate-900 rounded-xl p-3 mt-2">{JSON.stringify(data,null,2)}</pre></details>:null }
function Row({k,v}:{k:string,v:any}){ return <div className="flex justify-between gap-4 border-b dark:border-slate-700 py-1 text-sm"><span className="text-slate-500">{k}</span><b className="text-right">{String(v)}</b></div> }

export default function ModulesPage(){
  const [busy,setBusy]=useState('')
  const [I,setI]=useState<any>(null); const [II,setII]=useState<any>(null); const [III,setIII]=useState<any>(null)
  const [IV,setIV]=useState<any>(null); const [V,setV]=useState<any>(null); const [VI,setVI]=useState<any>(null)
  const [VII,setVII]=useState<any>(null); const [VIII,setVIII]=useState<any>(null); const [IX,setIX]=useState<any>(null)
  const [origin,setOrigin]=useState('Pune'); const [destCity,setDestCity]=useState('Jaipur')
  const [budget,setBudget]=useState(80000); const [query,setQuery]=useState('TopRecommendation(?d)')
  const [kbq,setKbq]=useState('Which destinations are suitable for family travel?')
  const [ev,setEv]=useState<any>({SeasonGood:true,TransportReliable:true,PriceVolatile:false,BudgetFlexibility:true})
  async function run(label:string,fn:()=>Promise<any>,setter:(x:any)=>void){ setBusy(label); try{ setter(await fn()) }catch(e:any){ setter({error:String(e.message||e)}) } finally{ setBusy('') } }
  const runI=()=>run('I',()=>api('/api/agent/spec'),setI)
  const runII=()=>run('II',()=>post('/api/search/uninformed',{origin_city:origin,destination_city:destCity,dls_limit:2}),setII)
  const runIII=()=>run('III',()=>post('/api/search/run',{destination_id:'jaipur'}),setIII)
  const runIV=(b=budget)=>run('IV',()=>post('/api/decision/run',{...PLAN_REQ,budget:b}),setIV)
  const runV=()=>run('V',()=>post('/api/inference/run',{...PLAN_REQ,query}),setV)
  const runVI=()=>run('VI',()=>post('/api/kb/query',{question:kbq}),setVI)
  const runVII=()=>run('VII',()=>post('/api/trips/plan',PLAN_REQ),setVII)
  const runVIII=()=>run('VIII',()=>post('/api/bayesian/infer',{evidence:ev}),setVIII)
  const runIX=()=>run('IX',()=>post('/api/ml/recommend',PLAN_REQ),setIX)
  async function runAll(){ await runI(); await runII(); await runIII(); await runIV(); await runV(); await runVI(); await runVIII(); await runIX(); await runVII() }
  const iiC=II?.comparison||{}; const ivC=IV?.csp||{}; const ivG=IV?.game||{}

  return <div>
    <h1 className="text-3xl font-extrabold mb-1">🎓 AI Lab — Modules I–IX (Live Demo Page)</h1>
    <p className="text-slate-500 mb-4">Run in order I → IX during the presentation. Each card executes the real algorithm (search traces, CSP backtracks, proof trees, posteriors, CV scores) — nothing is canned. Full script: <code>docs/PRESENTATION.md</code>.</p>
    <button disabled={!!busy} onClick={runAll} className="bg-emerald-600 text-white px-5 py-2.5 rounded-full font-bold mb-6 disabled:opacity-50">{busy?`Running ${busy}…`:'▶ Run Full Demo Sequence (I → IX)'}</button>

    <div className="space-y-6">
      <Card title="Module I — Introduction to AI: The Intelligent Agent (PEAS)">
        <p className="text-sm text-slate-500 mb-3">Say: “Our agent perceives a travel request + memory + feedback, models the domain in a KB, searches/plans ahead, trades off cost vs comfort vs risk, and learns — then acts by presenting an editable plan.”</p>
        <button disabled={!!busy} onClick={runI} className={btn}>Show Agent Design (PEAS)</button>
        {I&&!I.error&&<div className="mt-3 text-sm space-y-2">
          <p><b>Coordinator goal:</b> {I.agents?.[0]?.goal}</p>
          <p><b>Performance measures:</b> {(I.peas?.P_performance_measures||[]).slice(0,4).join(' • ')}</p>
          <p><b>Environment:</b> {I.peas?.E_environment?.task_environment_properties}</p>
          <p><b>Ethics:</b> {(I.ethics_and_societal_considerations||[])[0]} {I.ethics_and_societal_considerations?.[3]}</p>
        </div>}
        {I?.error&&<p className="text-rose-600 text-sm mt-2">{I.error}</p>}<Json data={I}/>
      </Card>

      <Card title="Module II — Uninformed Search (UCS · BFS · Depth-Limited · Iterative Deepening)">
        <p className="text-sm text-slate-500 mb-3">Demo: <b>Pune → Jaipur</b>. BFS finds fewest hops via Goa–Ahmedabad (₹4,011); UCS explores more but proves the cheapest route via Mumbai–Udaipur (₹3,235). DLS with limit 2 fails (cutoff) — IDS then deepens to 3.</p>
        <div className="flex gap-2 flex-wrap mb-3">
          <select className={inp} value={origin} onChange={e=>setOrigin(e.target.value)}>{CITIES.map(c=><option key={c}>{c}</option>)}</select><span className="self-center">→</span>
          <select className={inp} value={destCity} onChange={e=>setDestCity(e.target.value)}>{CITIES.map(c=><option key={c}>{c}</option>)}</select>
          <button disabled={!!busy} onClick={runII} className={btn}>Run II</button>
        </div>
        {iiC.ucs&&<div><Row k="UCS path (optimal = cheapest)" v={`${iiC.ucs.path.join(' → ')} • ${inr(iiC.ucs.cost_inr)} • explored ${iiC.ucs.nodes_explored}`}/>
          <Row k="BFS path (fewest hops only)" v={`${iiC.bfs.path.join(' → ')} • ${inr(iiC.bfs.cost_inr)} • explored ${iiC.bfs.nodes_explored}`}/>
          <Row k={`DLS(limit=2) found / cutoff`} v={`${iiC.dls.found} / ${iiC.dls.cutoff}`}/>
          <Row k="IDS path" v={`${iiC.ids.path.join(' → ')} • ${inr(iiC.ids.cost_inr||0)}`}/></div>}
        {II?.error&&<p className="text-rose-600 text-sm">{II.error}</p>}<Json data={II}/>
      </Card>

      <Card title="Module III — Informed Search (A* · Best-First · Hill-Climbing · Beam)">
        <p className="text-sm text-slate-500 mb-3">Same Jaipur attraction graph as Module II (see trace): A* uses f=g+h, Best-First uses h only, Hill-Climbing/Beam optimise the full visiting order.</p>
        <button disabled={!!busy} onClick={runIII} className={btn}>Run III</button>
        {III?.comparison&&<div className="mt-2"><Row k="A* path cost" v={`${III.comparison.astar.cost_km} km • explored ${III.comparison.astar.nodes_explored}`}/>
          <Row k="Hill-Climbing tour" v={`${III.comparison.hill_climbing.cost_km} km`}/><Row k="Beam tour" v={`${III.comparison.beam.cost_km} km`}/>
          <Row k="II-UCS on same graph (for comparison)" v={`${III.module_II_on_same_graph?.ucs?.cost_inr} • explored ${III.module_II_on_same_graph?.ucs?.nodes_explored}`}/></div>}
        {III?.error&&<p className="text-rose-600 text-sm mt-2">{III.error}</p>}<Json data={III}/>
      </Card>

      <Card title="Module IV — Optimal Decisions (CSP Backtracking + Alpha–Beta Minimax)">
        <p className="text-sm text-slate-500 mb-3">Try ₹80,000 (Flight+mid accepted) → ₹45,000 (Flight backtracked, Train accepted) → ₹15,000 (UNSAT proof + shortfall). Minimax: traveller chooses plan, hostile Nature picks worst scenario; alpha-beta returns the same value in fewer leaves.</p>
        <div className="flex gap-2 flex-wrap mb-3 items-center"><span className="text-sm">Budget ₹</span>
          <input type="number" className={inp+" w-32"} value={budget} onChange={e=>setBudget(+e.target.value)}/>
          <button disabled={!!busy} onClick={()=>runIV()} className={btn}>Run IV</button>
          {[80000,45000,15000].map(b=><button key={b} disabled={!!busy} onClick={()=>{setBudget(b); runIV(b)}} className="text-xs bg-amber-50 dark:bg-slate-700 border border-amber-200 px-3 py-1.5 rounded-full font-bold">₹{b.toLocaleString('en-IN')}</button>)}
        </div>
        {IV&&!IV.error&&<div>{ivC.feasible?<><Row k="CSP solution" v={`${ivC.solution?.Transport} • ${ivC.solution?.HotelCategory} • pace ${ivC.solution?.Pace}`}/><Row k="CSP total / backtracks" v={`${inr(ivC.total_estimated_inr||0)} • ${ivC.backtracks}`}/></>:
          <><Row k="CSP feasible" v={`NO — UNSAT (shortfall ${inr(ivC.shortfall_inr||0)})`}/><Row k="Cheapest possible" v={inr(ivC.cheapest_possible_inr||0)}/></>}
          <Row k="Minimax robust choice" v={`${ivG.robust_choice_minimax} (worst-case ${ivG.alpha_beta_value})`}/>
          <Row k="Alpha-beta leaves (vs minimax)" v={`${ivG.leaves_evaluated_alpha_beta} / ${ivG.leaves_evaluated_minimax} • same answer: ${ivG.same_answer}`}/></div>}
        {IV?.error&&<p className="text-rose-600 text-sm">{IV.error}</p>}<Json data={IV}/>
      </Card>

      <Card title="Module V — Inference (FOL · Unification · Forward + Backward Chaining)">
        <p className="text-sm text-slate-500 mb-3">Forward chaining derives <code>Recommended/TopRecommendation</code> for all destinations; backward chaining proves one query with a proof tree (R3 → R1/R2 → KB facts). Try <code>TopRecommendation(Jaipur)</code> (proved) vs <code>SuitableFor(Manali, family)</code> (fails).</p>
        <div className="flex gap-2 flex-wrap mb-3"><input className={inp+" flex-1 min-w-[220px]"} value={query} onChange={e=>setQuery(e.target.value)}/>
          <button disabled={!!busy} onClick={runV} className={btn}>Run V</button></div>
        {V&&!V.error&&<div><Row k="Top recommendations (forward)" v={(V.top_recommendations||[]).join(', ')}/>
          <Row k="Backward query proved?" v={`${V.backward_chaining?.proved} • ${JSON.stringify(V.backward_chaining?.proof_tree?.substitution||{})}`}/>
          <Row k="Forward derivations" v={V.forward_chaining?.derived_facts?.length}/></div>}
        {V?.error&&<p className="text-rose-600 text-sm">{V.error}</p>}<Json data={V}/>
      </Card>

      <Card title="Module VI — Knowledge Representation & Reasoning (Frames + Relations)">
        <div className="flex gap-2 flex-wrap mb-3"><input className={inp+" flex-1 min-w-[220px]"} value={kbq} onChange={e=>setKbq(e.target.value)}/>
          <button disabled={!!busy} onClick={runVI} className={btn}>Ask KB</button></div>
        {VI&&<div className="text-sm"><p><b>Reasoning:</b> {(VI.reasoning||[]).join(' ')}</p><p className="mt-1"><b>Answer:</b> {JSON.stringify(VI.answer).slice(0,400)}</p></div>}<Json data={VI}/>
      </Card>

      <Card title="Module VII — State-Space Planning (in every plan)">
        <p className="text-sm text-slate-500 mb-3">Runs the full Coordinator plan; open the trace for Simple greedy planner, State-Space A*, Partial-Order (topological prerequisites) and Hierarchical HTN decomposition.</p>
        <button disabled={!!busy} onClick={runVII} className={btn}>Run Full Plan (VII inside)</button>
        {VII?.planner_analysis&&<div className="mt-2"><Row k="State-space A* found" v={String(VII.planner_analysis.state_space?.found)}/>
          <Row k="Partial-order sequence" v={(VII.planner_analysis.partial_order?.order||[]).join(' → ')}/></div>}
        {VII?.error&&<p className="text-rose-600 text-sm mt-2">{VII.error}</p>}<Json data={VII?{planner_analysis:VII.planner_analysis,uninformed_search:VII.uninformed_search,csp_analysis:VII.csp_analysis,inference_analysis:VII.inference_analysis,agent_performance:VII.agent_performance}:null}/>
      </Card>

      <Card title="Module VIII — Uncertainty (Bayesian Network)">
        <div className="flex flex-wrap gap-3 mb-3">{Object.keys(ev).map(k=><label key={k} className="text-sm flex items-center gap-1"><input type="checkbox" checked={ev[k]} onChange={e=>setEv({...ev,[k]:e.target.checked})}/>{k}</label>)}</div>
        <button disabled={!!busy} onClick={runVIII} className={btn}>Run Inference</button>
        {VIII&&!VIII.error&&<div className="mt-2"><Row k="P(OverallSuccess) exact" v={VIII.exact_posterior?.OverallSuccess}/>
          <Row k="P(DelayRisk) / P(OverrunRisk)" v={`${VIII.delay_risk} / ${VIII.overrun_risk} • level ${VIII.risk_level}`}/>
          <Row k="Sampling cross-check success" v={VIII.approximate_sampling?.OverallSuccess}/></div>}
        {VIII?.error&&<p className="text-rose-600 text-sm mt-2">{VIII.error}</p>}<Json data={VIII}/>
      </Card>

      <Card title="Module IX — General Model of Learning Agents (Decision Tree · kNN · Q-Learning)">
        <p className="text-sm text-slate-500 mb-3">What is learned: traveller profile from budget/days/interests/type. Trained on labelled synthetic seed data + any user feedback stored from rated trips; accuracy is 5-fold cross-validation.</p>
        <button disabled={!!busy} onClick={runIX} className={btn}>Train & Recommend</button>
        {IX&&!IX.error&&<div className="mt-2"><Row k="Predicted profile" v={IX.predicted_profile}/>
          <Row k="Decision-tree CV / kNN CV" v={`${IX.decision_tree?.cv_accuracy} / ${IX.decision_tree?.knn_cv_accuracy}`}/>
          <Row k="kNN dominant profile" v={IX.knn?.dominant_profile}/></div>}
        {IX?.error&&<p className="text-rose-600 text-sm mt-2">{IX.error}</p>}<Json data={IX}/>
      </Card>
    </div>
  </div>
}
