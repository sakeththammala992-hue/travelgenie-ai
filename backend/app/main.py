import os, hashlib, hmac, base64, json, time, io
from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime, timedelta, timezone
from .data import DESTINATIONS, ORIGINS, hotels_for, transport_options
from .database import DB, DB_KIND
from .models import *
from .ai.agents import CoordinatorAgent
from .ai.knowledge_base import KB
from .ai.bayesian import risk_report
from .ai.search_algorithms import build_graph, compare_all
from .ai.learning import learn
from .ai.rag_llm import rag_search, llm_answer
from .ai.v2 import (parse_natural_language, merge_answers, weather_for, budget_adjustment,
                    companion_answer, settle, group_conflicts, currency_convert, detect_conflicts)
from .ai.planner import replan_demo
from fastapi import UploadFile, File, Form, Request
from fastapi.responses import JSONResponse
from collections import defaultdict, deque

app=FastAPI(title="TravelGenie AI", version="1.1.0",
            description="Multi-agent travel planning covering ALL Fundamentals-of-AI Modules I-IX: I Agent/PEAS+performance measures (GET /api/agent/spec), II Uninformed Search UCS/BFS/DLS/IDS (/api/search/uninformed), III Informed Search A*/Best-First/Hill-Climbing/Beam (/api/search/run), IV Optimal Decisions CSP-backtracking + alpha-beta minimax (/api/decision/run), V FOL Inference forward/backward chaining (/api/inference/run), VI Knowledge Representation (/api/kb/query), VII State-Space Planning (in every plan), VIII Bayesian Uncertainty (/api/bayesian/infer), IX Learning Agents (/api/ml/recommend). Prices are estimates unless marked live.")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
SECRET=os.getenv("JWT_SECRET","travelgenie-dev-secret-change-me")

# --- Rate limiting (per-IP sliding window) + request logging ---
_rate=defaultdict(deque)
@app.middleware("http")
async def rate_limit_and_log(request: Request, call_next):
    ip=request.client.host if request.client else "unknown"; now=time.time()
    q=_rate[ip]
    while q and q[0]<now-60: q.popleft()
    if len(q)>=180:
        return JSONResponse(status_code=429, content={"detail":"Rate limit exceeded (180 req/min). Please slow down."})
    q.append(now)
    resp=await call_next(request)
    print(f"{request.method} {request.url.path} -> {resp.status_code}")
    return resp

# --- simple HS256 JWT (no extra dep needed) ---
def _b64(b): return base64.urlsafe_b64encode(b).rstrip(b"=")
def make_token(user):
    head=_b64(json.dumps({"alg":"HS256","typ":"JWT"}).encode())
    payload=_b64(json.dumps({"sub":user["_id"],"email":user["email"],"name":user.get("name"),"exp":int(time.time())+7*86400}).encode())
    sig=_b64(hmac.new(SECRET.encode(),head+b"."+payload,hashlib.sha256).digest())
    return (head+b"."+payload+b"."+sig).decode()
def hash_pw(pw,salt="tg"): return hashlib.sha256((salt+pw).encode()).hexdigest()
def current_user(authorization: str|None=Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "): return None
    try:
        head,payload,sig=authorization[7:].split(".")
        exp_sig=_b64(hmac.new(SECRET.encode(),f"{head}.{payload}".encode(),hashlib.sha256).digest()).decode()
        if not hmac.compare_digest(exp_sig,sig): return None
        data=json.loads(base64.urlsafe_b64decode(payload+"=="))
        if data["exp"]<time.time(): return None
        return data
    except Exception: return None

def parse_month(start_date):
    if start_date:
        try: return int(start_date[5:7])
        except Exception: pass
    return None

def run_plan(req: TripRequest):
    d=req.model_dump(); d["_month"]=parse_month(req.start_date)
    if req.destination_type and not req.destination_id:
        # map type word to interest
        if req.destination_type.lower() not in [x.lower() for x in d["interests"]]: d["interests"].append(req.destination_type)
    return CoordinatorAgent().run(d), d

MODULE_MAP={
  "I":"Agent design PEAS + ethics + live performance measures (GET /api/agent/spec)",
  "II":"Uninformed Search UCS/BFS/DLS/IDS on city graph (POST /api/search/uninformed)",
  "III":"Informed Search A*/BestFirst/HillClimbing/Beam (POST /api/search/run)",
  "IV":"Optimal Decisions: CSP backtracking (MRV) + alpha-beta minimax (POST /api/decision/run)",
  "V":"Inference: FOL unification, forward + backward chaining (POST /api/inference/run)",
  "VI":"Knowledge Representation frames+relations (POST /api/kb/query)",
  "VII":"State-Space Planning (in every plan response: planner_analysis)",
  "VIII":"Bayesian Network uncertainty (POST /api/bayesian/infer)",
  "IX":"Learning Agents DecisionTree/kNN/Q-learning (POST /api/ml/recommend)"}
@app.get("/")
def root(): return {"service":"TravelGenie AI","version":"1.1.0","db":DB_KIND,"docs":"/docs","modules":MODULE_MAP}
@app.get("/api/modules")
def modules_map(): return {"modules":MODULE_MAP,
  "demo_sequence":["GET /api/agent/spec","POST /api/search/uninformed {Pune->Jaipur}","POST /api/search/run {jaipur}",
                   "POST /api/decision/run {Delhi,jaipur,4d,2trav,80000,Flight,mid} then budget=45000 (backtrack) and 15000 (UNSAT)",
                   "POST /api/inference/run {family, heritage, query TopRecommendation(?d)}","POST /api/kb/query {family travel?}",
                   "POST /api/trips/plan (planner_analysis in response)","POST /api/bayesian/infer","POST /api/ml/recommend"],
  "note":"Every module is also integrated into POST /api/trips/plan output (uninformed_search, csp_analysis, game_analysis, inference_analysis, agent_performance)."}
@app.get("/api/health")
def health(): return {"status":"ok","db":DB_KIND,"time":datetime.now(timezone.utc).isoformat()}

@app.post("/api/auth/register")
def register(body: RegisterIn):
    if DB.find_one("users",lambda u:u["email"]==body.email): raise HTTPException(400,"Email already registered")
    user=DB.insert("users",{"name":body.name,"email":body.email,"password_hash":hash_pw(body.password)})
    return {"token":make_token(user),"user":{"id":user["_id"],"name":user["name"],"email":user["email"]}}
@app.post("/api/auth/login")
def login(body: LoginIn):
    user=DB.find_one("users",lambda u:u["email"]==body.email)
    if not user or user["password_hash"]!=hash_pw(body.password): raise HTTPException(401,"Invalid credentials")
    return {"token":make_token(user),"user":{"id":user["_id"],"name":user["name"],"email":user["email"]}}
@app.get("/api/auth/me")
def me(user=Depends(current_user)):
    if not user: raise HTTPException(401,"Not authenticated")
    return user

@app.get("/api/dashboard/stats")
def stats():
    trips=DB.find("trips"); users=DB.find("users")
    total_budget=sum(t.get("request",{}).get("budget",0) for t in trips)
    return {"stored_trips":len(trips),"registered_users":len(users),"destinations_in_kb":len(DESTINATIONS),
            "attractions_in_kb":sum(len(d["attractions"]) for d in DESTINATIONS),
            "total_planned_budget_inr":total_budget,
            "destinations_by_category":{c:sum(1 for d in DESTINATIONS if c in d["categories"]) for c in ["beach","mountains","heritage","adventure","luxury","culture"]},
            "note":"Computed live from KB + stored trips (not hardcoded)."}
@app.get("/api/destinations")
def destinations(q: str|None=None):
    out=[]
    for d in DESTINATIONS:
        if q and q.lower() not in (d["name"]+" "+d["country"]+" "+" ".join(d["categories"])).lower(): continue
        out.append({k:d[k] for k in ("id","name","country","lat","lng","categories","suitable_for","best_months","popularity","description","tier")})
    return out
@app.get("/api/destinations/{dest_id}")
def destination(dest_id:str):
    d=next((x for x in DESTINATIONS if x["id"]==dest_id),None)
    if not d: raise HTTPException(404,"Destination not found")
    return d
@app.get("/api/origins")
def origins(): return list(ORIGINS.keys())
@app.get("/api/hotels")
def hotels(destination_id:str="jaipur", category:str|None=None):
    d=next((x for x in DESTINATIONS if x["id"]==destination_id),None)
    if not d: raise HTTPException(404,"Destination not found")
    hs=hotels_for(d)
    return [h for h in hs if not category or h["category"]==category]
@app.get("/api/transport")
def transport(destination_id:str="jaipur", origin:str="Delhi"):
    d=next((x for x in DESTINATIONS if x["id"]==destination_id),None)
    if not d: raise HTTPException(404,"Destination not found")
    return transport_options(origin,d)
@app.get("/api/attractions")
def attractions(destination_id:str|None=None):
    out=[]
    for d in DESTINATIONS:
        if destination_id and d["id"]!=destination_id: continue
        for a in d["attractions"]: out.append(dict(destination=d["name"],destination_id=d["id"],name=a[0],lat=a[1],lng=a[2],duration_hours=a[3],ticket_cost_inr=a[4],opens=a[5],tag=a[6]))
    return out

@app.post("/api/trips/plan")
def plan_trip(body: TripRequest, user=Depends(current_user)):
    result,reqd=run_plan(body)
    saved=DB.insert("trips",{"title":body.title or f"{body.origin} → {result['destination']['name']}","request":reqd,"result":result,"owner_id":user["sub"] if user else None})
    return {"trip_id":saved["_id"], **result}
@app.get("/api/trips")
def list_trips(user=Depends(current_user)):
    trips=DB.find("trips")
    if user: trips=[t for t in trips if not t.get("owner_id") or t.get("owner_id")==user["sub"]]
    return [{"_id":t["_id"],"title":t.get("title"),"created_at":t.get("created_at"),"destination":t.get("result",{}).get("destination",{}).get("name"),"budget":t.get("request",{}).get("budget")} for t in trips]
@app.get("/api/trips/{trip_id}")
def get_trip(trip_id:str):
    t=DB.find_one("trips",lambda x:x["_id"]==trip_id)
    if not t: raise HTTPException(404,"Trip not found")
    return t
@app.delete("/api/trips/{trip_id}")
def delete_trip(trip_id:str):
    if not DB.delete("trips",trip_id): raise HTTPException(404,"Trip not found")
    return {"deleted":True}
@app.post("/api/trips/{trip_id}/feedback")
def feedback(trip_id:str, body: FeedbackIn):
    t=DB.find_one("trips",lambda x:x["_id"]==trip_id)
    if not t: raise HTTPException(404,"Trip not found")
    fb=DB.insert("feedback",{"trip_id":trip_id,"rating":body.rating,"comment":body.comment,
        "budget_per_person":t["request"]["budget"]//max(1,t["request"]["travellers"]),"days":t["request"]["days"],"travellers":t["request"]["travellers"],
        "interest_adventure":1 if "adventure" in str(t["request"].get("interests")).lower() else 0,
        "interest_beach":1 if "beach" in str(t["request"].get("interests")).lower() else 0,
        "interest_heritage":1 if "heritage" in str(t["request"].get("interests")).lower() else 0,
        "interest_luxury":1 if "luxury" in str(t["request"].get("interests")).lower() else 0,
        "family":1 if t["request"].get("traveller_type")=="family" else 0,
        "label":"Family Vacationer" if t["request"].get("traveller_type")=="family" else "Budget Explorer","source":"user_feedback"})
    return {"feedback_id":fb["_id"],"message":"Feedback stored - retrains learning models on next plan."}

@app.post("/api/search/run")
def search_run(body: SearchIn):
    d=next((x for x in DESTINATIONS if x["id"]==body.destination_id),None)
    if not d: raise HTTPException(404,"Destination not found")
    points=[dict(id="HOTEL",name="Hotel",lat=d["lat"],lng=d["lng"])]+[dict(id=a[0].replace(" ","_"),name=a[0],lat=a[1],lng=a[2]) for a in d["attractions"]]
    g=build_graph(points); coords={p["id"]:(p["lat"],p["lng"]) for p in points}
    ids=[p["id"] for p in points[1:]]
    from .ai.uninformed_search import compare_uninformed
    return {"module":"III - Informed Search (+ II uninformed on same graph)","destination":d["name"],"graph_nodes":len(points),
            "comparison":compare_all(g,"HOTEL",ids[-1],ids,coords),
            "module_II_on_same_graph":compare_uninformed(g,"HOTEL",ids[-1],dls_limit=2),
            "lesson":"Same nodes/edges: UCS (g only) vs A* (g+h) - the heuristic's saving in nodes explored is the Module II->III story."}

@app.post("/api/kb/query")
def kb_query(body: KBQuery): return {"module":"VI - Knowledge Representation & Reasoning", **KB.query(body.question)}
@app.post("/api/bayesian/infer")
def bayesian(body: BayesianIn): return {"module":"VIII - Uncertainty (Bayesian Network)", **risk_report({k:bool(v) for k,v in body.evidence.items()})}
@app.post("/api/ml/recommend")
def ml_recommend(body: TripRequest):
    d=body.model_dump(); fb=DB.find("feedback")
    return {"module":"IX - Learning Agents", **learn(d, fb)}
# ================= 2026 GUIDELINES: Modules I, II, IV, V =================
@app.get("/api/agent/spec")
def agent_spec_ep(trip_id: str|None=None):
    """Module I: PEAS agent design + ethics. With ?trip_id=, adds performance
    measures computed live from that stored plan."""
    from .ai.agent_spec import agent_spec, performance_measures
    out=agent_spec()
    if trip_id:
        t=DB.find_one("trips",lambda x:x["_id"]==trip_id)
        if not t: raise HTTPException(404,"Trip not found")
        out["performance_for_trip"]=performance_measures(t["request"], t["result"])
    return out

@app.post("/api/search/uninformed")
def search_uninformed(body: UninformedIn):
    """Module II: UCS (optimal, g-only) vs BFS (fewest hops) vs DLS/IDS on the
    city route graph. Unknown cities -> 400 with the known-city list."""
    from .ai.uninformed_search import CITY_GRAPH, CITIES, compare_uninformed
    if body.origin_city not in CITY_GRAPH or body.destination_city not in CITY_GRAPH:
        raise HTTPException(400, f"Unknown city. Known cities: {CITIES}")
    return {"origin":body.origin_city,"destination":body.destination_city,
            "graph":"City route graph (sample distances; leg fare = train-proxy 600+1.1/km, estimated)",
            "comparison":compare_uninformed(CITY_GRAPH, body.origin_city, body.destination_city, dls_limit=body.dls_limit)}

def _dest_or_404(dest_id):
    d=next((x for x in DESTINATIONS if x["id"]==(dest_id or "jaipur")),None)
    if not d: raise HTTPException(404,"Destination not found")
    return d

@app.post("/api/decision/csp")
def decision_csp(body: TripRequest):
    """Module IV (1/2): CSP over Transport x HotelCategory x Pace, backtracking
    with MRV + forward checking. Tight budget -> backtracks; tiny budget -> UNSAT."""
    from .ai.decision import csp_solve
    d=body.model_dump(); d["_month"]=parse_month(body.start_date)
    return csp_solve(d, _dest_or_404(body.destination_id))

@app.post("/api/decision/minimax")
def decision_minimax(body: TripRequest):
    """Module IV (2/2): traveller (MAX) vs hostile Nature (MIN); minimax vs
    alpha-beta pruning (identical value, fewer leaves - counters prove it)."""
    from .ai.decision import minimax_plan_choice
    d=body.model_dump(); d["_month"]=parse_month(body.start_date)
    return minimax_plan_choice(d, _dest_or_404(body.destination_id))

@app.post("/api/decision/run")
def decision_run(body: TripRequest):
    from .ai.decision import csp_solve, minimax_plan_choice
    d=body.model_dump(); d["_month"]=parse_month(body.start_date)
    dest=_dest_or_404(body.destination_id)
    return {"module":"IV - Optimal Decisions in Games","destination":dest["name"],
            "csp":csp_solve(d,dest), "game":minimax_plan_choice(d,dest),
            "note":"CSP = feasible assignment under hard constraints (backtracking proof). Minimax = robust plan choice under worst-case scenarios (alpha-beta proof). Try budget 80000 (easy), 45000 (backtrack), 15000 (UNSAT)."}

@app.post("/api/inference/run")
def inference_run(body: InferenceIn):
    """Module V: FOL facts from the KB + request, forward chaining derivation
    trace, and a backward-chaining proof tree for the query."""
    from .ai.inference import analyse_inference
    req={"origin":body.origin,"traveller_type":body.traveller_type,"interests":body.interests,
         "budget":body.budget,"days":body.days,"travellers":body.travellers,"_month":parse_month(body.start_date)}
    try:
        return analyse_inference(req, _dest_or_404(body.destination_id), None, body.query)
    except ValueError as e:
        raise HTTPException(400, str(e))

@app.post("/api/chat")
def chat(body: ChatIn):
    docs=rag_search(body.message); ans=llm_answer(body.message,docs)
    kb=KB.query(body.message)
    return {"answer":ans,"rag_context":docs,"kb_reasoning":kb,
            "hint":"POST /api/trips/plan for full multi-agent itinerary."}

@app.get("/api/reports/{trip_id}")
def report_json(trip_id:str):
    t=DB.find_one("trips",lambda x:x["_id"]==trip_id)
    if not t: raise HTTPException(404,"Trip not found")
    r=t["result"]
    return {"title":t["title"],"overview":t["request"],"destination":r["destination"],
            "transport_comparison":r["transport_options"],"hotels":r["hotels"][:6],
            "itinerary":r["itinerary"],"budget":r["budget_plans"],"risk":r["risk_analysis"]["recommendations"],
            "alternatives":"See itinerary alternatives + Budget plan in full trip."}
@app.get("/api/reports/{trip_id}/pdf")
def report_pdf(trip_id:str):
    from fastapi.responses import Response
    t=DB.find_one("trips",lambda x:x["_id"]==trip_id)
    if not t: raise HTTPException(404,"Trip not found")
    r=t["result"]; lines=[f"TravelGenie AI Report: {t['title']}","",f"Destination: {r['destination']['name']} ({r['destination']['country']})",
        f"Transport selected: {r['selected_transport']['mode']} - Rs {r['selected_transport']['total_inr']} (estimated)",
        f"Hotel selected: {r['selected_hotel']['name']} - Rs {r['selected_hotel']['price_per_night_inr']}/night (estimated sample)",
        "","Budget plans:"]
    for k,v in r["budget_plans"]["plans"].items(): lines.append(f" {k}: Rs {v['total_inr']} ({v['budget_utilisation_pct']}% of user budget)")
    lines+=["","Day-wise itinerary:"]
    for d in r["itinerary"]:
        names=[a["name"] for a in d["all_attractions"]]
        lines.append(f" Day {d['day']}: {', '.join(names) or 'Free / buffer day'}")
    lines+=["","Risk recommendations:"]+[" - "+x for x in r["risk_analysis"]["recommendations"]]
    lines+=["","Disclaimer: Prices are estimates/sample data, not live availability. Verify before booking."]
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
        buf=io.BytesIO(); c=canvas.Canvas(buf,pagesize=A4); y=800
        for ln in lines:
            for chunk in [ln[i:i+95] for i in range(0,max(1,len(ln)),95)]:
                if y<40: c.showPage(); y=800
                c.drawString(40,y,chunk); y-=16
        c.save(); data=buf.getvalue()
    except Exception:
        # minimal valid PDF fallback
        text="\\n".join(lines); esc=text.replace("\\","\\\\").replace("(","\\(").replace(")","\\)")
        stream=f"BT /F1 10 Tf 40 800 Td ({esc[:3000]}) Tj ET".encode()
        objs=[b"<< /Type /Catalog /Pages 2 0 R >>",b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
              b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
              b"<< /Length "+str(len(stream)).encode()+b" >>\nstream\n"+stream+b"\nendstream",b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
        out=b"%PDF-1.4\n"; offs=[]
        for i,o in enumerate(objs,1): offs.append(len(out)); out+=f"{i} 0 obj\n".encode()+o+b"\nendobj\n"
        xref=len(out); out+=f"xref\n0 {len(objs)+1}\n0000000000 65535 f \n".encode()
        for off in offs: out+=f"{off:010d} 00000 n \n".encode()
        out+=f"trailer << /Size {len(objs)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode(); data=out
    return Response(content=data, media_type="application/pdf", headers={"Content-Disposition":f"attachment; filename=travelgenie-{trip_id}.pdf"})

# ================= PREMIUM v2 ROUTES =================
def _get_trip_or_404(trip_id):
    t=DB.find_one("trips",lambda x:x["_id"]==trip_id)
    if not t: raise HTTPException(404,"Trip not found")
    return t
def _latest_trip():
    ts=DB.find("trips"); return ts[-1] if ts else None

@app.post("/api/planner/natural-language")
def nl_parse(body: NLPlanIn):
    parsed_out=parse_natural_language(body.text)
    if body.answers: parsed_out["parsed"]=merge_answers(parsed_out["parsed"],body.answers)
    return {"mode":"autonomous-planning", **parsed_out}

@app.post("/api/planner/autonomous")
def autonomous(body: NLPlanIn, user=Depends(current_user)):
    parsed_out=parse_natural_language(body.text); parsed=parsed_out["parsed"]
    # Smart memory: fill gaps from saved preferences
    pref=None
    if body.user_id:
        pref=DB.find_one("preferences",lambda p:p["user_id"]==body.user_id)
        if pref:
            for k,v in pref["preferences"].items():
                if parsed.get(k) in (None,[],"mid") and v not in (None,[]): parsed[k]=v
    if body.answers: parsed=merge_answers(parsed,body.answers)
    missing=[x for x in parse_natural_language(body.text)["missing"] if not parsed.get("destination_id" if x["field"]=="destination" else x["field"])]
    if parsed.get("destination_type") and not parsed.get("destination_id"):
        missing=[x for x in missing if x["field"]!="destination"]
    if missing:
        return {"needs_info":True,"parsed":parsed,"missing":missing,
                "follow_up_questions":[x["question"] for x in missing],
                "message":"I need a little more to plan your trip — answer these and resend."}
    req={"origin":parsed["origin"] or "Delhi","destination_id":parsed.get("destination_id"),
         "days":parsed["days"] or 3,"travellers":parsed["travellers"] or 2,"budget":parsed["budget"] or 60000,
         "start_date":parsed.get("start_date"),"preferred_transport":parsed.get("preferred_transport"),
         "hotel_category":parsed.get("hotel_category") or "mid","traveller_type":parsed.get("traveller_type") or "friends",
         "interests":parsed.get("interests") or [],"destination_type":parsed.get("destination_type")}
    tr=TripRequest(**{k:v for k,v in req.items() if k in TripRequest.model_fields})
    result,reqd=run_plan(tr)
    saved=DB.insert("trips",{"title":f"{tr.origin} → {result['destination']['name']} (autonomous)","request":reqd,"result":result,"owner_id":user["sub"] if user else (body.user_id),"nl_text":body.text})
    return {"needs_info":False,"parsed":parsed,"assumptions":parsed.get("assumptions",[]),"trip_id":saved["_id"], **result}

@app.get("/api/weather")
def weather(destination_id:str="goa"):
    d=next((x for x in DESTINATIONS if x["id"]==destination_id),None)
    if not d: raise HTTPException(404,"Destination not found")
    return weather_for(d)

@app.get("/api/currency/convert")
def currency(amount:float, frm:str="USD", to:str="INR"):
    return currency_convert(amount,frm,to)

@app.post("/api/budget/adjust")
def budget_adjust(body: BudgetAdjustIn):
    t=_get_trip_or_404(body.trip_id); req=t["request"]; res=t["result"]
    dest=next((x for x in DESTINATIONS if x["id"]==res["destination"]["id"]),None)
    bal=res["budget_plans"]["plans"]["Balanced Travel Plan"]
    return {"trip_id":body.trip_id,"target_budget_inr":body.target_budget, **budget_adjustment(req,dest,bal,body.target_budget)}

@app.post("/api/companion/ask")
def companion(body: CompanionIn):
    t=_get_trip_or_404(body.trip_id) if body.trip_id else _latest_trip()
    if not t: return {"answer":"No trip yet — generate a plan in the AI Planner, then ask me about it.","intent":"no_trip"}
    exps=DB.find("expenses",lambda e:e.get("trip_id")==t["_id"])
    ans=companion_answer(body.message, t["result"], t["request"], exps)
    return {"trip_id":t["_id"], **ans}

@app.post("/api/trips/{trip_id}/replan")
def replan(trip_id:str, body: ReplanIn):
    t=_get_trip_or_404(trip_id); old={k:v for k,v in t["request"].items() if k!="_month"}
    merged=dict(old); merged.update(body.changes)
    tr=TripRequest(**{k:v for k,v in merged.items() if k in TripRequest.model_fields})
    result,reqd=run_plan(tr)
    saved=DB.insert("trips",{"title":t["title"]+" (replanned)","request":reqd,"result":result,"owner_id":t.get("owner_id"),"replanned_from":trip_id})
    return {"trip_id":saved["_id"],"replan_analysis":replan_demo(old,body.changes), **result}

@app.get("/api/alerts")
def alerts(trip_id:str|None=None):
    t=_get_trip_or_404(trip_id) if trip_id else _latest_trip()
    if not t: return {"alerts":[],"note":"No trip saved yet."}
    req=t["request"]; res=t["result"]; out=[]
    bal_v2=(res.get("budget_v2") or {}).get("Balanced Plan") or res["budget_plans"]["plans"]["Balanced Travel Plan"]
    if bal_v2["total_inr"]>req["budget"]:
        out.append(dict(type="budget_overrun",severity="high",message=f"Balanced plan exceeds budget by ₹{bal_v2['total_inr']-req['budget']:,} — use Budget Adjuster.",source="Computed from plan",is_estimated=False))
    else:
        out.append(dict(type="budget",severity="info",message=f"Balanced plan uses {bal_v2.get('budget_utilisation_pct','?')}% of your budget (₹{bal_v2['total_inr']:,}).",source="Computed from plan",is_estimated=False))
    for c in (res.get("itinerary_conflicts") or []):
        if c["type"]!="none": out.append(dict(type="itinerary_conflict",severity=c["severity"],message=c["message"],day=c.get("day"),source="Itinerary optimizer",is_estimated=False))
    risk=res.get("risk_analysis") or {}
    if risk.get("delay_risk",0)>0.35: out.append(dict(type="delay_risk",severity="medium",message=f"Bayesian delay risk {round(risk['delay_risk']*100)}% — add buffer time.",source="Bayesian Network (Module VIII)",is_estimated=True))
    if risk.get("overrun_risk",0)>0.35: out.append(dict(type="price_risk",severity="medium",message=f"Budget-overrun risk {round(risk['overrun_risk']*100)}% — prices are estimates; keep contingency.",source="Bayesian Network (Module VIII)",is_estimated=True))
    w=res.get("weather") or {}
    out.append(dict(type="weather",severity="low",message=f"Weather for {res['destination']['name']}: {w.get('note','see Weather Agent')}",source=w.get("source","KB"),is_estimated=bool(w.get("is_estimated",True))))
    out.append(dict(type="documents",severity="low",message="Reminder: carry ID + booking confirmations (upload them in Document Manager for quick Q&A).",source="Travel checklist rule",is_estimated=False))
    out.append(dict(type="pricing_note",severity="info",message="Transport/hotel prices in plans are estimates — re-check before booking.",source="Data policy",is_estimated=True))
    return {"trip_id":t["_id"],"alerts":out,"generated_at":datetime.now(timezone.utc).isoformat()}

# ---- Group travel ----
@app.post("/api/groups")
def create_group(body: GroupIn):
    g=DB.insert("groups",{"name":body.name,"owner_id":body.owner_id,"trip_id":body.trip_id,"members":[],"preferences":[],"votes":[],"expenses":[]})
    return g
def _group_or_404(gid):
    g=DB.find_one("groups",lambda x:x["_id"]==gid)
    if not g: raise HTTPException(404,"Group not found")
    return g
@app.get("/api/groups")
def list_groups(): return DB.find("groups")
@app.get("/api/groups/{gid}")
def get_group(gid:str):
    g=_group_or_404(gid)
    tally={}
    for v in g.get("votes",[]): tally.setdefault(v["item_type"]+":"+v["item_id"],0); tally[v["item_type"]+":"+v["item_id"]]+=v["vote"]
    return {**g,"vote_tally":tally,"conflicts":group_conflicts(g.get("members",[]),g.get("preferences",[])),"settlement":settle(g.get("expenses",[]))}
@app.post("/api/groups/{gid}/members")
def add_member(gid:str, body: MemberIn):
    g=_group_or_404(gid); m={"id":f"m{len(g.get('members',[]))+1}-{int(time.time())%100000}","name":body.name,"email":body.email}
    g["members"]=g.get("members",[])+[m]; DB.update("groups",gid,{"members":g["members"]}); return m
@app.post("/api/groups/{gid}/preferences")
def add_pref(gid:str, body: PreferenceIn):
    g=_group_or_404(gid); p=body.model_dump(); g["preferences"]=g.get("preferences",[])+[p]
    DB.update("groups",gid,{"preferences":g["preferences"]}); return p
@app.post("/api/groups/{gid}/votes")
def add_vote(gid:str, body: VoteIn):
    g=_group_or_404(gid); v=body.model_dump(); g["votes"]=g.get("votes",[])+[v]
    DB.update("groups",gid,{"votes":g["votes"]}); return v
@app.post("/api/groups/{gid}/expenses")
def add_group_expense(gid:str, body: GroupExpenseIn):
    g=_group_or_404(gid); e=body.model_dump(); g["expenses"]=g.get("expenses",[])+[e]
    DB.update("groups",gid,{"expenses":g["expenses"]}); return {"expense":e,"settlement":settle(g["expenses"])}

# ---- Smart memory / preferences ----
@app.get("/api/preferences/{user_id}")
def get_prefs(user_id:str):
    p=DB.find_one("preferences",lambda x:x["user_id"]==user_id)
    return p or {"user_id":user_id,"preferences":{},"note":"No saved preferences yet."}
@app.post("/api/preferences")
def save_prefs(body: MemoryIn):
    existing=DB.find_one("preferences",lambda x:x["user_id"]==body.user_id)
    if existing: DB.update("preferences",existing["_id"],{"preferences":body.preferences}); return DB.find_one("preferences",lambda x:x["user_id"]==body.user_id)
    return DB.insert("preferences",{"user_id":body.user_id,"preferences":body.preferences})

# ---- Expense tracker ----
@app.post("/api/expenses")
def add_expense(body: ExpenseIn):
    return DB.insert("expenses",body.model_dump())
@app.get("/api/expenses")
def list_expenses(trip_id:str|None=None):
    rows=DB.find("expenses",lambda e:not trip_id or e.get("trip_id")==trip_id)
    by_cat={}
    for e in rows: by_cat[e["category"]]=by_cat.get(e["category"],0)+e["amount_inr"]
    planned={}
    if trip_id:
        t=DB.find_one("trips",lambda x:x["_id"]==trip_id)
        if t: planned=(t["result"].get("budget_v2") or {}).get("Balanced Plan") or t["result"]["budget_plans"]["plans"]["Balanced Travel Plan"]
    return {"expenses":rows,"total_tracked_inr":sum(e["amount_inr"] for e in rows),"by_category":by_cat,"planned_balanced":planned}

# ---- Reviews ----
@app.post("/api/reviews")
def add_review(body: ReviewIn): return DB.insert("reviews",body.model_dump())
@app.get("/api/reviews")
def list_reviews(destination_id:str|None=None):
    rows=DB.find("reviews",lambda r:not destination_id or r["destination_id"]==destination_id)
    avg=round(sum(r["rating"] for r in rows)/len(rows),2) if rows else None
    return {"reviews":rows,"average_rating":avg,"count":len(rows)}

# ---- Document manager (RAG over uploaded docs) ----
def _extract_text(filename:str, data:bytes):
    low=filename.lower()
    if low.endswith((".txt",".md")): return data.decode(errors="ignore")
    if low.endswith(".pdf"):
        try:
            from pypdf import PdfReader
            import io as _io; return "\n".join((p.extract_text() or "") for p in PdfReader(_io.BytesIO(data)).pages)
        except Exception:
            pass
        try:
            from PyPDF2 import PdfReader as P2
            import io as _io; return "\n".join((p.extract_text() or "") for p in P2(_io.BytesIO(data)).pages)
        except Exception:
            pass
        # naive fallback: extract Tj strings from uncompressed streams
        try:
            txt=data.decode(errors="ignore")
            parts=re.findall(r"\(([^()]*)\)\s*Tj",txt); return " ".join(parts)
        except Exception: return ""
    return data.decode(errors="ignore")
import re as _re_module
re=_re_module
@app.post("/api/documents/upload")
async def upload_doc(file: UploadFile=File(...), owner_id:str=Form("demo@travelgenie.ai")):
    data=await file.read()
    if len(data)>8*1024*1024: raise HTTPException(413,"Max 8 MB")
    text=_extract_text(file.filename or "doc", data)
    doc=DB.insert("documents",{"owner_id":owner_id,"filename":file.filename,"size_bytes":len(data),"extracted_text":text[:12000],"chars_extracted":len(text)})
    return {"_id":doc["_id"],"filename":doc["filename"],"size_bytes":doc["size_bytes"],"chars_extracted":doc["chars_extracted"],"preview":text[:300]}
@app.get("/api/documents")
def list_docs(owner_id:str="demo@travelgenie.ai"):
    return [{"_id":d["_id"],"filename":d["filename"],"size_bytes":d["size_bytes"],"chars_extracted":d["chars_extracted"],"created_at":d.get("created_at")} for d in DB.find("documents",lambda x:x.get("owner_id")==owner_id)]
@app.post("/api/documents/{doc_id}/ask")
def ask_doc(doc_id:str, body: DocAskIn, owner_id:str="demo@travelgenie.ai"):
    d=DB.find_one("documents",lambda x:x["_id"]==doc_id)
    if not d: raise HTTPException(404,"Document not found")
    if d.get("owner_id") not in (owner_id,None) and owner_id!="demo@travelgenie.ai": raise HTTPException(403,"Document belongs to another owner")
    text=d.get("extracted_text","")
    chunks=[text[i:i+600] for i in range(0,len(text),600)] or []
    if not chunks: return {"answer":"No readable text could be extracted from this document.","chunks":[]}
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
        vec=TfidfVectorizer(ngram_range=(1,2)); m=vec.fit_transform(chunks+[body.question])
        sims=cosine_similarity(m[-1],m[:-1])[0]; idx=sorted(range(len(chunks)),key=lambda i:-sims[i])[:3]
        best=[chunks[i] for i in idx if sims[i]>0.02] or [chunks[int(sims.argmax())]]
    except Exception:
        best=chunks[:2]
    return {"answer":"Most relevant excerpts from your document:","chunks":best,"filename":d["filename"]}

# ================= v3 ROUTES: Simulator, Compare, Solver, Eco, Safety, Watchers, Journal, Bookings, Receipts =================
from .ai.v3 import solve_itinerary, packing_list, readiness_checklist, eco_comparison, events_for, scam_check, emergency_info, auto_replan, parse_receipt_text
from .ai.agents import CoordinatorAgent as _Coord

@app.post("/api/simulate")
def simulate(body: SimulateIn):
    t=_get_trip_or_404(body.trip_id); old_req={k:v for k,v in t["request"].items() if k!="_month"}
    merged=dict(old_req); merged.update(body.changes)
    tr=TripRequest(**{k:v for k,v in merged.items() if k in TripRequest.model_fields})
    result,reqd=run_plan(tr)  # simulated only - NOT saved as a trip
    old_bal=t["result"]["budget_plans"]["plans"]["Balanced Travel Plan"]["total_inr"]
    new_bal=result["budget_plans"]["plans"]["Balanced Travel Plan"]["total_inr"]
    return {"simulated":True,"saved":False,"changes":body.changes,
            "budget_delta_inr":new_bal-old_bal,"old_destination":t["result"]["destination"]["name"],
            "new_destination":result["destination"]["name"], **result}

@app.post("/api/plans/compare")
def compare_plans(body: ComparePlansIn):
    variants=[("Economy","budget","Train",0.6),("Balanced","mid",None,1.0),("Premium","premium","Flight",1.3)]
    out=[]
    for name,hotel,transport,_share in variants:
        tr=TripRequest(origin=body.origin,destination_id=body.destination_id,days=body.days,travellers=body.travellers,
                       budget=body.budget,start_date=body.start_date,hotel_category=hotel,
                       preferred_transport=transport,interests=body.interests,traveller_type="family")
        result,_=run_plan(tr)
        bal=result["budget_plans"]["plans"]["Balanced Travel Plan"]
        out.append(dict(plan=name,hotel_category=hotel,transport=result["selected_transport"]["mode"],
            hotel=result["selected_hotel"]["name"],destination=result["destination"]["name"],
            total_inr=bal["total_inr"],per_person_inr=bal["per_person_inr"],utilisation_pct=bal["budget_utilisation_pct"],
            activities=sum(len(d["all_attractions"]) for d in result["itinerary"]),
            risk_level=result["risk_analysis"]["risk_level"],within_budget=bal["total_inr"]<=body.budget))
        if name=="Balanced": out[-1]["full_itinerary"]=result["itinerary"]
    return {"destination":out[0]["destination"],"plans":out,
            "note":"Each variant re-ran the full agent stack (hotel tier + transport preference changed); totals are estimates."}

@app.post("/api/solver/solve")
def solver(body: SolverIn):
    d=next((x for x in DESTINATIONS if x["id"]==body.destination_id),None)
    if not d: raise HTTPException(404,"Destination not found")
    hotel=next((h for h in hotels_for(d) if h["category"]==body.hotel_category),hotels_for(d)[0])
    return {"destination":d["name"], **solve_itinerary(d,hotel,body.days,body.budget*2,body.travellers,body.accessibility,body.max_hours,body.max_ticket_cost)}

@app.post("/api/trips/{trip_id}/auto-replan")
def trip_auto_replan(trip_id:str, body: AutoReplanIn):
    t=_get_trip_or_404(trip_id); req=t["request"]; res=t["result"]
    outcome,info=auto_replan(req,res,body.trigger)
    if isinstance(outcome,dict) and "itinerary" in outcome and body.trigger=="weather":
        saved=DB.insert("trips",{"title":t["title"]+" (auto-replanned: weather)","request":req,"result":outcome,"owner_id":t.get("owner_id"),"replanned_from":trip_id})
        return {"trip_id":saved["_id"],"replan":info,"itinerary":outcome["itinerary"],"note":outcome.get("auto_replan_note","")}
    tr=TripRequest(**{k:v for k,v in outcome.items() if k in TripRequest.model_fields})
    result,reqd=run_plan(tr)
    saved=DB.insert("trips",{"title":t["title"]+f" (auto-replanned: {body.trigger})","request":reqd,"result":result,"owner_id":t.get("owner_id"),"replanned_from":trip_id})
    return {"trip_id":saved["_id"],"replan":info, **result}

@app.post("/api/packing")
def packing(body: PackingIn):
    d=next((x for x in DESTINATIONS if x["id"]==body.destination_id),None)
    if not d: raise HTTPException(404,"Destination not found")
    return packing_list(d,body.days,body.activity_tags,body.month)
@app.get("/api/packing")
def packing_get(trip_id:str|None=None, destination_id:str|None=None, days:int=3):
    if trip_id:
        t=_get_trip_or_404(trip_id); d=next(x for x in DESTINATIONS if x["id"]==t["result"]["destination"]["id"])
        tags=sorted({a.get("tag") for day in t["result"]["itinerary"] for a in day["all_attractions"]})
        return packing_list(d,t["request"]["days"],tags)
    d=next((x for x in DESTINATIONS if x["id"]==(destination_id or "goa")),None)
    return packing_list(d,days)
@app.get("/api/readiness")
def readiness(destination_id:str="goa", international:bool=False):
    d=next((x for x in DESTINATIONS if x["id"]==destination_id),None)
    if not d: raise HTTPException(404,"Destination not found")
    return readiness_checklist(d,international or d["country"]!="India")
@app.get("/api/eco")
def eco(destination_id:str="goa", origin:str="Delhi"):
    d=next((x for x in DESTINATIONS if x["id"]==destination_id),None)
    if not d: raise HTTPException(404,"Destination not found")
    return eco_comparison(origin,d)
@app.get("/api/events")
def events(destination_id:str|None=None, month:int|None=None):
    return {"events":list(events_for(destination_id,month)),"note":"Recurring seasonal events; exact dates vary by year - verify before planning around them."}
@app.post("/api/risk/check-offer")
def scam(body: ScamIn): return scam_check(body.text,body.claimed_price_inr,body.destination_id)
@app.get("/api/safety/emergency")
def safety_emergency(destination_id:str="goa"):
    d=next((x for x in DESTINATIONS if x["id"]==destination_id),None)
    if not d: raise HTTPException(404,"Destination not found")
    return emergency_info(d)
@app.post("/api/safety/location")
def share_location(body: LocationIn):
    if not body.consent: raise HTTPException(400,"Location sharing requires explicit consent=true")
    return DB.insert("shared_locations",{"user_id":body.user_id,"lat":body.lat,"lng":body.lng,"consent":True,"shared_at":datetime.now(timezone.utc).isoformat()})
@app.get("/api/expenses/intelligence")
def expense_intel(trip_id:str|None=None):
    rows=DB.find("expenses",lambda e:not trip_id or e.get("trip_id")==trip_id)
    total=sum(e["amount_inr"] for e in rows); by={}
    for e in rows: by[e["category"]]=by.get(e["category"],0)+e["amount_inr"]
    pct={k:round(v/total*100,1) if total else 0 for k,v in by.items()}
    planned=None
    if trip_id:
        t=DB.find_one("trips",lambda x:x["_id"]==trip_id)
        if t: planned=(t["result"].get("budget_v2") or {}).get("Balanced Plan")
    return {"total_tracked_inr":total,"by_category":by,"category_pct":pct,"entries":len(rows),
            "planned_balanced_total":planned["total_inr"] if planned else None,
            "burn_vs_plan_pct":round(total/planned["total_inr"]*100,1) if planned and planned["total_inr"] else None,
            "note":"Percentages computed from tracked expenses only."}

# ---- Price watcher ----
@app.post("/api/watchers")
def create_watcher(body: WatcherIn):
    d=next((x for x in DESTINATIONS if x["id"]==body.destination_id),None)
    if not d: raise HTTPException(404,"Destination not found")
    if body.item_type=="hotel":
        h=next((x for x in hotels_for(d) if x["name"]==body.item_name),None) or hotels_for(d)[0]
        baseline=h["price_per_night_inr"]; unit="per night"
    else:
        o=next((x for x in transport_options("Delhi",d) if x["mode"]==body.item_name),transport_options("Delhi",d)[0])
        baseline=o["price_per_person_inr"]; unit="per person"
    return DB.insert("watchers",{**body.model_dump(),"baseline_price_inr":baseline,"unit":unit,"source":"current KB estimate snapshot","is_estimated":True,"history":[],"created_at":datetime.now(timezone.utc).isoformat()})
@app.get("/api/watchers")
def list_watchers(user_id:str="demo@travelgenie.ai"):
    return DB.find("watchers",lambda w:w.get("user_id")==user_id)
@app.post("/api/watchers/{wid}/check")
def check_watcher(wid:str, body: ObservationIn|None=None):
    w=DB.find_one("watchers",lambda x:x["_id"]==wid)
    if not w: raise HTTPException(404,"Watcher not found")
    d=next(x for x in DESTINATIONS if x["id"]==w["destination_id"])
    if body and body.price_inr:
        current=body.price_inr; source="user-recorded observation"
    elif w["item_type"]=="hotel":
        h=next((x for x in hotels_for(d) if x["name"]==w["item_name"]),hotels_for(d)[0]); current=h["price_per_night_inr"]; source="current KB estimate"
    else:
        o=next((x for x in transport_options("Delhi",d) if x["mode"]==w["item_name"]),transport_options("Delhi",d)[0]); current=o["price_per_person_inr"]; source="current KB estimate"
    delta=current-w["baseline_price_inr"]
    hist=w.get("history",[])+[{"price_inr":current,"at":datetime.now(timezone.utc).isoformat(),"source":source,"note":(body.note if body else "")}]
    DB.update("watchers",wid,{"history":hist,"last_price_inr":current})
    alert=None
    if w.get("target_price_inr") and current<=w["target_price_inr"]:
        alert=f"🎯 Target reached: {w['item_name']} at ₹{current:,} ({w['unit']}) ≤ target ₹{w['target_price_inr']:,}."
    elif delta<0:
        alert=f"📉 Price dropped ₹{-delta:,} vs baseline ({w['item_name']})."
    elif delta>0:
        alert=f"📈 Price rose ₹{delta:,} vs baseline ({w['item_name']})."
    return {"watcher_id":wid,"item":w["item_name"],"baseline_inr":w["baseline_price_inr"],"current_inr":current,"delta_inr":delta,"source":source,"is_estimated":source!="user-recorded observation","alert":alert,
            "note":"KB estimates are formula-based and static until live fare APIs are connected; record real observed prices to track genuine changes."}

# ---- Journal & Bookings ----
@app.post("/api/journal")
def add_journal(body: JournalIn): return DB.insert("journal",body.model_dump())
@app.get("/api/journal")
def list_journal(user_id:str="demo@travelgenie.ai", trip_id:str|None=None):
    return sorted(DB.find("journal",lambda j:j.get("user_id")==user_id and (not trip_id or j.get("trip_id")==trip_id)),key=lambda j:j.get("created_at",""))
@app.post("/api/bookings")
def add_booking(body: BookingIn): return DB.insert("bookings",body.model_dump())
@app.get("/api/bookings")
def list_bookings(trip_id:str|None=None):
    return DB.find("bookings",lambda b:not trip_id or b.get("trip_id")==trip_id)
@app.patch("/api/bookings/{bid}")
def update_booking(bid:str, body: dict):
    b=DB.find_one("bookings",lambda x:x["_id"]==bid)
    if not b: raise HTTPException(404,"Booking not found")
    return DB.update("bookings",bid,{k:v for k,v in body.items() if k in ("status","reference","provider","cancellation_deadline","refund_policy","notes","amount_inr")})

# ---- Receipt OCR scanner ----
@app.post("/api/receipts/scan")
async def scan_receipt(file: UploadFile=File(...), trip_id:str|None=Form(None), auto_save:bool=Form(True)):
    data=await file.read(); fname=(file.filename or "receipt").lower(); text=""; method=""
    if fname.endswith(".pdf"):
        text=_extract_text(fname,data); method="PDF text layer"
    else:
        try:
            from rapidocr_onnxruntime import RapidOCR
            import io as _io2, tempfile, os as _os
            engine=RapidOCR()
            with tempfile.NamedTemporaryFile(suffix=".jpg",delete=False) as tf:
                tf.write(data); path=tf.name
            try: result,_img=engine(path)
            finally:
                try: _os.unlink(path)
                except Exception: pass
            text="\n".join(r[1] for r in (result or [])); method="RapidOCR (on-device ONNX)"
        except Exception as e:
            return {"ocr_available":False,"method":"none","error":f"{type(e).__name__}: {e}","note":"Image OCR engine unavailable on this server. Upload a text-based PDF receipt, or enter the expense manually in Expense Tracker.","parsed":None}
    parsed=parse_receipt_text(text)
    saved=None
    if auto_save and parsed["amount_inr"]:
        saved=DB.insert("expenses",{"trip_id":trip_id,"category":parsed["suggested_category"],"amount_inr":parsed["amount_inr"],"note":f"Receipt: {parsed['merchant']} ({method})","date":parsed["date"],"source":"receipt_scan"})
    return {"ocr_available":bool(text.strip()),"method":method,"extracted_text":text[:1500],"parsed":parsed,"saved_expense":saved,
            "note":"Verify parsed amount/category before relying on it."}

@app.get("/api/adaptive/profile")
def adaptive_profile(user_id:str="demo@travelgenie.ai"):
    prefs=DB.find_one("preferences",lambda p:p["user_id"]==user_id)
    revs=DB.find("reviews"); trips=DB.find("trips",lambda t:not t.get("owner_id") or t.get("owner_id")==user_id)
    fb=DB.find("feedback")
    from .ai.learning import learn as _learn
    sample_req={"origin":"Delhi","days":3,"travellers":2,"budget":60000,"traveller_type":"family","interests":[]}
    learned=_learn(sample_req,fb)
    visited=sorted({t["result"]["destination"]["name"] for t in trips if t.get("result",{}).get("destination")})
    recs=[]
    if prefs and prefs["preferences"]:
        recs.append(f"Memory active: hotel={prefs['preferences'].get('hotel_category','-')}, transport={prefs['preferences'].get('preferred_transport','-')}, interests={', '.join(prefs['preferences'].get('interests',[]) or []) or '-'} — the autonomous planner reuses these.")
    recs.append(f"Learning model (decision tree CV {learned['decision_tree'].get('cv_accuracy')}) retrains on {len(fb)} feedback row(s) + seed data each plan.")
    if revs: recs.append(f"You have {len(revs)} review(s), average {round(sum(r['rating'] for r in revs)/len(revs),2)}★ — destinations you rated highly surface in recommendations.")
    return {"user_id":user_id,"saved_preferences":(prefs or {}).get("preferences",{}),"visited_destinations":visited,
            "trips_count":len(trips),"feedback_rows":len(fb),"reviews_count":len(revs),
            "predicted_profile_example":learned.get("predicted_profile"),"recommendations":recs}

# ================= v4 ROUTES: live prices, OSRM routes, booking links, calendar/share, background jobs =================
from .ai.v4 import real_route, live_hotels_osm, live_flights, booking_links, build_ics, run_background_checks, start_jobs_thread
_jobs_thread_obj=None
try:
    _jobs_thread_obj=start_jobs_thread(DB)
except Exception as _e:
    print("jobs thread not started:", _e)

@app.get("/api/routes/route")
def route_osrm(points: str):
    pts=[]
    for pair in points.split(";"):
        lat,lng=pair.split(","); pts.append((float(lat),float(lng)))
    return real_route(pts)

@app.get("/api/live/hotels")
def live_hotels(destination_id:str="goa"):
    d=next((x for x in DESTINATIONS if x["id"]==destination_id),None)
    if not d: raise HTTPException(404,"Destination not found")
    return live_hotels_osm(d)

@app.get("/api/live/flights")
def live_flights_ep(destination_id:str="goa", origin:str="Hyderabad", date:str|None=None):
    d=next((x for x in DESTINATIONS if x["id"]==destination_id),None)
    if not d: raise HTTPException(404,"Destination not found")
    return live_flights(origin,d,date)

@app.get("/api/live/check")
def live_check(destination_id:str="goa", origin:str="Hyderabad", date:str|None=None):
    d=next((x for x in DESTINATIONS if x["id"]==destination_id),None)
    if not d: raise HTTPException(404,"Destination not found")
    return {"hotels_live": live_hotels_osm(d), "flights": live_flights(origin,d,date), "booking_links": booking_links(origin,d,None,date)}

@app.get("/api/booking-links")
def booking_links_ep(destination_id:str="goa", origin:str="Hyderabad", hotel_name:str|None=None):
    d=next((x for x in DESTINATIONS if x["id"]==destination_id),None)
    if not d: raise HTTPException(404,"Destination not found")
    return booking_links(origin,d,hotel_name)

@app.get("/api/trips/{trip_id}/calendar.ics")
def trip_calendar(trip_id:str):
    from fastapi.responses import Response as _Resp
    t=_get_trip_or_404(trip_id)
    ics=build_ics(t)
    return _Resp(content=ics.encode(), media_type="text/calendar", headers={"Content-Disposition":f"attachment; filename=travelgenie-{trip_id}.ics"})

@app.post("/api/trips/{trip_id}/share")
def share_trip(trip_id:str):
    t=_get_trip_or_404(trip_id)
    token=t.get("share_token") or ("tg"+hashlib.sha256((trip_id+str(time.time())).encode()).hexdigest()[:20])
    if not t.get("share_token"): DB.update("trips",trip_id,{"share_token":token,"shared_at":datetime.now(timezone.utc).isoformat()})
    return {"share_token":token,"share_path":f"/#share={token}","trip_id":trip_id}

@app.get("/api/share/{token}")
def shared_trip(token:str):
    t=DB.find_one("trips",lambda x:x.get("share_token")==token)
    if not t: raise HTTPException(404,"Share link not found or expired")
    r=t["result"]
    return {"title":t["title"],"destination":r["destination"],"selected_transport":r["selected_transport"],
            "selected_hotel":{k:r["selected_hotel"].get(k) for k in ("name","category","rating","price_per_night_inr")},
            "itinerary":r["itinerary"],"budget_plans":r["budget_plans"],
            "note":"Shared view (read-only). Prices are estimates - see the full plan in TravelGenie AI."}

@app.post("/api/jobs/run")
def jobs_run():
    summary=run_background_checks(DB)
    return {"ran_at":datetime.now(timezone.utc).isoformat(), **summary}
@app.get("/api/jobs/status")
def jobs_status():
    return {"thread_running": bool(_jobs_thread_obj and _jobs_thread_obj.is_alive()), "interval_sec": int(os.getenv("JOB_INTERVAL_SEC","900")),
            "smtp_configured": bool(os.getenv("SMTP_HOST")), "alert_email": os.getenv("ALERT_EMAIL","(not set - see .env.example)"),
            "recent_email_log": DB.find("email_log")[-5:],
            "note":"Background thread re-checks price watchers every JOB_INTERVAL_SEC. Set SMTP_HOST/USER/PASS/FROM and ALERT_EMAIL for real email delivery."}
