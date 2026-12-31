import {useEffect,useState} from 'react'
import {Home,Dashboard} from './pages/HomeDashboard'
import Planner from './pages/Planner'
import {DestinationsPage,FinderPage,MapPage,MyTripsPage,AILabPage,AssistantPage,SettingsPage} from './pages/OtherPages'
import {AgentCenterPage,BudgetPage,GroupPage,DocumentsPage,ExpensesPage,AlertsPage,ProfilePage} from './pages/V2Pages'
import {SimulatorPage,ToolsPage,WatchPage,SafetyPage,JournalPage,BookingsPage,OfflinePage,SharedTripPage} from './pages/V3Pages'
import ModulesPage from './pages/ModulesPage'
const NAV:[string,string][]=[['home','🏠 Home'],['dashboard','📊 Dashboard'],['planner','✨ AI Travel Planner'],['agents','🤖 Agent Activity'],['destinations','🌍 Explore'],['finder','🚆 Transport & Hotels'],['map','🗺️ Map'],['budget','💰 Budget'],['simulator','🔮 Simulate & Compare'],['groups','👥 Group Travel'],['documents','📄 Documents'],['expenses','🧾 Expenses'],['alerts','🔔 Alerts'],['watch','👀 Price Watch'],['tools','🎒 Trip Tools'],['safety','🛡️ Safety & Receipts'],['journal','📔 Journal'],['bookings','🎫 Bookings'],['offline','📴 Offline'],['trips','🧳 My Trips'],['modules','🎓 Modules I–IX Lab'],['ailab','🧪 AI Lab'],['assistant','💬 AI Companion'],['profile','👤 Profile & Memory'],['settings','⚙️ Settings']]
export default function App(){
  const shareToken=(window.location.hash.match(/share=([\w-]+)/)||[])[1]||''
  const [page,setPage]=useState('home'); const [dark,setDark]=useState(false)
  const [trip,setTrip]=useState<any>(()=>{try{return JSON.parse(localStorage.getItem('tg_last_trip')||'null')}catch{return null}})
  useEffect(()=>{document.documentElement.classList.toggle('dark',dark)},[dark])
  const handlePlanned=(t:any)=>{ setTrip(t); localStorage.setItem('tg_last_trip',JSON.stringify(t)); if(t?.trip_id) localStorage.setItem('tg_last_trip_id',t.trip_id) }
  if(shareToken) return <div className="min-h-screen bg-slate-50 dark:bg-slate-900 text-slate-900 dark:text-slate-100 px-4"><SharedTripPage token={shareToken}/></div>
  return <div className="min-h-screen bg-slate-50 dark:bg-slate-900 text-slate-900 dark:text-slate-100">
    <header className="sticky top-0 z-[1000] bg-white/85 dark:bg-slate-900/85 backdrop-blur border-b dark:border-slate-800">
      <div className="max-w-7xl mx-auto px-4 py-3 flex items-center gap-3 flex-wrap">
        <button onClick={()=>setPage('home')} className="font-extrabold text-xl">🧞 TravelGenie <span className="text-sky-600">AI</span></button>
        <nav className="flex gap-1 flex-wrap ml-auto">{NAV.map(([k,l])=><button key={k} onClick={()=>setPage(k)} className={`px-2.5 py-1.5 rounded-full text-[13px] font-semibold ${page===k?'bg-sky-600 text-white':'hover:bg-sky-50 dark:hover:bg-slate-800'}`}>{l}</button>)}</nav>
        <button onClick={()=>setDark(!dark)} className="border rounded-full px-3 py-1.5 text-sm dark:border-slate-600">{dark?'☀️ Light':'🌙 Dark'}</button>
      </div>
    </header>
    <main className="max-w-7xl mx-auto px-4 py-8">
      {page==='home'&&<Home go={setPage} onPlanned={handlePlanned}/>}
      {page==='dashboard'&&<Dashboard/>}
      {page==='planner'&&<Planner onPlanned={handlePlanned}/>}
      {page==='agents'&&<AgentCenterPage/>}
      {page==='destinations'&&<DestinationsPage/>}
      {page==='finder'&&<FinderPage/>}
      {page==='map'&&<MapPage trip={trip} setTrip={(t:any)=>{setTrip(t); localStorage.setItem('tg_last_trip',JSON.stringify(t))}}/>}
      {page==='budget'&&<BudgetPage/>}
      {page==='groups'&&<GroupPage/>}
      {page==='documents'&&<DocumentsPage/>}
      {page==='expenses'&&<ExpensesPage/>}
      {page==='alerts'&&<AlertsPage/>}
      {page==='trips'&&<MyTripsPage trip={trip} setTrip={setTrip}/>}
      {page==='modules'&&<ModulesPage/>}
      {page==='ailab'&&<AILabPage/>}
      {page==='assistant'&&<AssistantPage/>}
      {page==='simulator'&&<SimulatorPage/>}
      {page==='watch'&&<WatchPage/>}
      {page==='tools'&&<ToolsPage/>}
      {page==='safety'&&<SafetyPage/>}
      {page==='journal'&&<JournalPage/>}
      {page==='bookings'&&<BookingsPage/>}
      {page==='offline'&&<OfflinePage/>}
      {page==='profile'&&<ProfilePage/>}
      {page==='settings'&&<SettingsPage/>}
    </main>
    <footer className="text-center text-sm text-slate-400 py-8 px-4">TravelGenie AI • Fundamentals of AI Modules I–IX (see 🎓 Modules I–IX Lab) • Agent/PEAS (I) · Uninformed Search (II) · Informed Search (III) · CSP + Minimax (IV) · Inference (V) · Knowledge Representation (VI) · State-Space Planning (VII) · Bayesian Uncertainty (VIII) · Learning Agents (IX)<br/>Weather/currency are live APIs; transport & hotel prices are labelled estimates — verify before booking.</footer>
  </div>
}
