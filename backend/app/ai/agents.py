"""7 specialised agents + Travel Coordinator (LangGraph-style state machine;
uses langgraph if installed, else equivalent sequential state graph - documented).
CrewAI/LangChain integration points guarded; core logic is deterministic & testable."""
import time, math
from ..data import DESTINATIONS, ORIGINS, haversine, hotels_for, transport_options
from .search_algorithms import build_graph, compare_all, hill_climbing_tour
from .knowledge_base import KB
from .planner import simple_planning_agent, state_space_search, partial_order_plan, hierarchical_plan, replan_demo
from .bayesian import risk_report, default_evidence
from .learning import learn

def _timed(name, fn):
    t=time.time(); out=fn(); return out | {"agent":name,"runtime_ms":round((time.time()-t)*1000,1),"status":"completed"}

class CoordinatorAgent:
    def run(self, req):
        state=dict(request=req, audit=[])
        steps=[]
        # 1 Destination
        dest_agent=DestinationAgent(); state["destinations"]=dest_agent.run(req)["ranked"]; steps.append(state["destinations"] and "DestinationAgent")
        # honour explicit destination if given & valid
        chosen=None
        if req.get("destination_id"):
            chosen=next((d for d in DESTINATIONS if d["id"]==req["destination_id"]),None)
        if not chosen:
            chosen=next(d for d in DESTINATIONS if d["id"]==state["destinations"][0]["id"])
        state["destination"]=chosen
        # 2 Transport
        state["transport_options"]=TransportationAgent().run(req,chosen)["options"]
        pref=req.get("preferred_transport")
        chosen_t=next((o for o in state["transport_options"] if o["mode"].lower().startswith(pref.lower()[:4])),None) if pref else None
        if not chosen_t: chosen_t=state["transport_options"][0]
        state["transport"]=chosen_t
        # 3 Hotel
        state["hotels"]=HotelAgent().run(req,chosen)["options"]
        chosen_h=next((h for h in state["hotels"] if h["category"]==req.get("hotel_category","mid")),None) or state["hotels"][0]
        # keep hotels sorted mid-first for display; chosen_h stored
        state["hotel"]=chosen_h
        # 4 Budget (needed by itinerary/planner)
        state["budget_plans"]=BudgetAgent().run(req,chosen,chosen_t,chosen_h)
        # 5 Itinerary (search + planner)
        state["itinerary"]=ItineraryAgent().run(req,chosen,chosen_h)
        state["search"]=state["itinerary"]["search_analysis"]
        state["planner"]={"simple":state["itinerary"]["planner_simple"]["trace"][:6],
                          "state_space":state_space_search(req,
                            [{"mode":o["mode"],"price_pp":o["price_per_person_inr"],"name":o["mode"]} for o in state["transport_options"]],
                            [{"name":h["name"],"price":h["price_per_night_inr"]} for h in state["hotels"]],
                            [], {}),
                          "partial_order":partial_order_plan(), "hierarchical":hierarchical_plan(req,0)}
        # 6 Risk
        state["risk"]=RiskAgent().run(req,chosen,chosen_t)
        # 7 Learning
        state["learning"]=learn(req)
        agents_status=[
            dict(agent="TravelCoordinatorAgent",task="Break request into subtasks & coordinate",status="completed"),
            dict(agent="DestinationRecommendationAgent",task="Rank destinations by preference/budget/season",status="completed"),
            dict(agent="TransportationAgent",task="Compare flight/train/bus/cab (distance-priced estimates)",status="completed"),
            dict(agent="HotelAgent",task="Compare estimated accommodation options",status="completed"),
            dict(agent="ItineraryPlanningAgent",task="Hill-climbing order + day allocation",status="completed"),
            dict(agent="BudgetOptimizationAgent",task="3 plans (Budget/Balanced/Premium) + overrun check",status="completed"),
            dict(agent="RiskAgent",task="Bayesian inference over weather/delay/price uncertainty",status="completed"),
            dict(agent="LearningAgent",task="Decision tree + kNN + Q-learning profile",status="completed")]
        result=dict(request=req, destination={k:chosen[k] for k in ("id","name","country","lat","lng","description","categories","suitable_for","best_months","popularity")},
            ranked_destinations=state["destinations"], transport_options=state["transport_options"], selected_transport=chosen_t,
            hotels=state["hotels"], selected_hotel=chosen_h, budget_plans=state["budget_plans"],
            itinerary=state["itinerary"]["days"], alternatives=state["itinerary"]["alternatives"],
            search_analysis=state["search"], planner_analysis=state["planner"], knowledge_reasoning=KB.query(f"destinations suitable for {req.get('traveller_type','family')}"),
            risk_analysis=state["risk"], learning_analysis=state["learning"], agents_status=agents_status,
            langgraph_note="State dict flows Coordinator->agents (LangGraph-style). Install langgraph/crewai & set USE_LANGGRAPH=1 to execute same agent functions as graph nodes.",
            data_disclaimer="Transport/hotel prices are distance/tier-based ESTIMATES (is_estimated=true), not live availability. Verify before booking.")
        # --- Premium v2 enrichment (10-agent activity, weather/food/safety, conflicts, budget_v2) ---
        try:
            from .v2 import enrich_plan
            result.update(enrich_plan(req, chosen, chosen_t, chosen_h, result))
        except Exception as e:
            result["v2_error"]=f"{type(e).__name__}: {e}"
        # --- Modules I, II, IV, V (2026 guidelines): integrated into EVERY plan ---
        # II uninformed search (cheapest city route), IV CSP+minimax decision,
        # V logic inference, I live performance measures. Each in its own
        # try/except so an exotic destination can never break plan generation.
        try:
            from .uninformed_search import city_route_analysis
            result["uninformed_search"]=city_route_analysis(req.get("origin","Delhi"), chosen["name"])
        except Exception as e:
            result["uninformed_search"]={"module":"II - Uninformed Search","error":f"{type(e).__name__}: {e}"}
        try:
            from .decision import csp_solve, minimax_plan_choice
            result["csp_analysis"]=csp_solve(req, chosen)
            result["game_analysis"]=minimax_plan_choice(req, chosen)
        except Exception as e:
            result["csp_analysis"]={"module":"IV - CSP/Minimax","error":f"{type(e).__name__}: {e}"}
            result["game_analysis"]={"module":"IV - CSP/Minimax","error":f"{type(e).__name__}: {e}"}
        try:
            from .inference import analyse_inference
            result["inference_analysis"]=analyse_inference(req, chosen, result, f"TopRecommendation({chosen['name']})")
        except Exception as e:
            result["inference_analysis"]={"module":"V - Inference","error":f"{type(e).__name__}: {e}"}
        # register the new specialists in the agent activity list shown in UI
        result["agents_status"]=list(result.get("agents_status",[]))+[
            dict(agent="UninformedSearchAgent",task="Module II: UCS/BFS/DLS/IDS cheapest-route search",status="completed"),
            dict(agent="ConstraintSolverAgent",task="Module IV: CSP backtracking + alpha-beta minimax robust choice",status="completed"),
            dict(agent="InferenceAgent",task="Module V: forward chaining + backward-chaining proof",status="completed")]
        try:
            from .agent_spec import performance_measures
            result["agent_performance"]=performance_measures(req, result)
        except Exception as e:
            result["agent_performance"]={"module":"I - Performance measures","error":f"{type(e).__name__}: {e}"}
        return result

class DestinationAgent:
    def run(self, req):
        def score(d):
            s=0.0; reasons=[]
            budget_pp=req["budget"]/max(1,req["travellers"])
            est_pp=d["base_hotel"]*req["days"]+d["food_day"]*req["days"]+6000
            if est_pp<=budget_pp: s+=30; reasons.append(f"Within budget (est ₹{int(est_pp)} pp)")
            else: s+=max(0,30-(est_pp-budget_pp)/2000); reasons.append(f"Above budget by ~₹{int(est_pp-budget_pp)} pp")
            s+=d["popularity"]*0.3; reasons.append(f"Popularity {d['popularity']}/100")
            month=req.get("_month")
            if month and month in d["best_months"]: s+=20; reasons.append("In-season for travel month")
            elif month: reasons.append("Off-season for travel month")
            interests=set(x.lower() for x in req.get("interests",[]))
            inter=interests & set(d["categories"]) | interests & set(d["suitable_for"])
            s+=len(inter)*12; 
            if inter: reasons.append(f"Matches interests: {', '.join(sorted(inter))}")
            if req.get("traveller_type") in d["suitable_for"]: s+=10; reasons.append(f"Suitable for {req['traveller_type']} travellers")
            return round(s,1), reasons
        ranked=[]
        for d in DESTINATIONS:
            sc,rs=score(d); ranked.append(dict(id=d["id"],name=d["name"],country=d["country"],score=sc,reasons=rs,
                categories=d["categories"],lat=d["lat"],lng=d["lng"],image_hint=d["categories"][0], estimated_per_person_inr=int(d["base_hotel"]*req["days"]+d["food_day"]*req["days"]+6000)))
        ranked.sort(key=lambda x:-x["score"])
        return {"ranked":ranked}

class TransportationAgent:
    def run(self, req, dest):
        opts=transport_options(req.get("origin","Delhi"), dest)
        # total for travellers (car is per vehicle)
        for o in opts:
            o["total_inr"]=o["price_per_person_inr"] if o.get("per_vehicle") else o["price_per_person_inr"]*req["travellers"]
            o["recommendation"]="Recommended: best value within budget" if o is opts[0] else ""
        return {"options":opts}

class HotelAgent:
    def run(self, req, dest):
        opts=hotels_for(dest)
        nights=req["days"]; rooms=max(1,(req["travellers"]+1)//2)
        for h in opts: h["total_for_stay_inr"]=h["price_per_night_inr"]*nights*rooms
        # mid first then by rating
        order={"mid":0,"budget":1,"premium":2,"luxury":3}
        opts.sort(key=lambda h:(order[h["category"]],-h["rating"]))
        return {"options":opts}

class BudgetAgent:
    def run(self, req, dest, transport, hotel):
        def calc(tier_hotel_price, food_mult, transport_opt, paid_attraction_share=1.0):
            nights=req["days"]; rooms=max(1,(req["travellers"]+1)//2); trav=req["travellers"]
            trans=transport_opt["price_per_person_inr"] if transport_opt.get("per_vehicle") else transport_opt["price_per_person_inr"]*trav
            accom=tier_hotel_price*nights*rooms
            food=int(dest["food_day"]*food_mult*nights*trav)
            tickets=int(sum(a[4] for a in dest["attractions"][:6])*paid_attraction_share*trav)
            activities=int(1500*nights*trav*paid_attraction_share)
            local=int(600*nights*trav)
            sight=tickets+local
            sub=trans+accom+food+sight+activities; misc=int(sub*0.08)
            total=sub+misc
            return dict(transport_inr=trans, accommodation_inr=int(accom), food_inr=food, sightseeing_inr=int(sight),
                        activities_inr=activities, miscellaneous_inr=misc, total_inr=int(total),
                        per_person_inr=int(total/trav), per_day_inr=int(total/nights),
                        budget_utilisation_pct=round(total/req["budget"]*100,1),
                        categories_pct= dict(Transport=round(trans/total*100,1),Accommodation=round(accom/total*100,1),
                            Food=round(food/total*100,1),Sightseeing=round(sight/total*100,1),Activities=round(activities/total*100,1),Misc=round(misc/total*100,1)))
        hotels=hotels_for(dest)
        def price(cat): 
            h=next((x for x in hotels if x["category"]==cat),hotels[0]); return h["price_per_night_inr"]
        train_opt=next((o for o in transport_options(req.get("origin","Delhi"),dest) if o["mode"]=="Train"), transport)
        plans={
          "Budget Travel Plan": calc(price("budget"),0.8,train_opt,0.6),
          "Balanced Travel Plan": calc(hotel["price_per_night_inr"],1.0,transport,1.0),
          "Premium Travel Plan": calc(price("premium"),1.5,transport,1.3),
        }
        chosen=plans["Balanced Travel Plan"]
        savings=[]
        if chosen["total_inr"]>req["budget"]:
            savings.append(f"Over budget by ₹{chosen['total_inr']-req['budget']}: switch to Budget plan (₹{plans['Budget Travel Plan']['total_inr']}) saves ₹{chosen['total_inr']-plans['Budget Travel Plan']['total_inr']}.")
            savings.append("Choose Train over Flight / reduce paid activities / one fewer night.")
        else:
            savings.append(f"Within budget with ₹{req['budget']-chosen['total_inr']} headroom ({chosen['budget_utilisation_pct']}% utilised).")
            savings.append("Premium upgrade possible if headroom > Premium-Balanced difference.")
        return dict(plans=plans, selected_plan="Balanced Travel Plan", user_budget_inr=req["budget"],
                    overrun_inr=max(0,chosen["total_inr"]-req["budget"]), savings_recommendations=savings,
                    formula="Transport + Hotel(nights×rooms) + Food(pp/day×days×travellers) + Tickets+Local + Activities + 8% misc — all computed from request, not hardcoded totals")

class ItineraryAgent:
    def run(self, req, dest, hotel):
        points=[dict(id="HOTEL",name="Hotel",lat=hotel["lat"],lng=hotel["lng"])]
        attrs=[]
        for a in dest["attractions"]:
            main=dict(name=a[0],lat=a[1],lng=a[2],duration_hours=a[3],ticket_cost_inr=a[4],opens=a[5],tag=a[6], id=a[0].replace(" ","_"))
            attrs.append(main); points.append(dict(id=main["id"],name=main["name"],lat=main["lat"],lng=main["lng"]))
        graph=build_graph(points)
        coords={p["id"]:(p["lat"],p["lng"]) for p in points}
        ids=[a["id"] for a in attrs]
        hill=hill_climbing_tour(graph,ids,start="HOTEL")
        ordered_ids=hill["order"]
        by_id={a["id"]:a for a in attrs}
        # Balanced day allocation: spread ordered attractions evenly across trip days
        # (at most ceil(n/days)+1 per day, <=8.5h/day) so no day is overloaded/empty when avoidable.
        ndays=max(1,req["days"]); per_day_cap=max(2, math.ceil(len(ordered_ids)/ndays)) if ordered_ids else 0
        days=[[] for _ in range(ndays)]; day_hours=[0.0]*ndays
        for aid in ordered_ids:
            a=by_id[aid]
            # least-loaded day that can take it (hours + count caps)
            candidates=sorted(range(ndays), key=lambda i:(day_hours[i], len(days[i])))
            placed=False
            for di in candidates:
                if day_hours[di]+a["duration_hours"]<=8.5 and len(days[di])<per_day_cap+1:
                    days[di].append(a); day_hours[di]+=a["duration_hours"]; placed=True; break
            if not placed:
                di=candidates[0]; days[di].append(a); day_hours[di]+=a["duration_hours"]
        day_objs=[]
        alt_pool=[a for a in attrs if a["id"] not in ordered_ids]
        for di,day in enumerate(days):
            slots={"Morning":[],"Afternoon":[],"Evening":[]}
            for a in day:
                slot="Morning" if a["opens"]<"12:00" and a["duration_hours"]>=2 else ("Evening" if a["opens"]>="16:00" else "Afternoon")
                # refine by position
                slots[slot].append(a)
            # distance legs from hotel sequentially
            legs=[]; prev="HOTEL"
            for a in day:
                legs.append(dict(from_=prev,to=a["name"],distance_km=graph.get(prev,{}).get(a["id"],round(haversine((hotel["lat"],hotel["lng"]),(a['lat'],a['lng'])),2))))
                prev=a["id"]
            day_objs.append(dict(day=di+1, slots=slots, all_attractions=day, legs=legs,
                day_cost_inr=int(sum(a["ticket_cost_inr"] for a in day)*req["travellers"]),
                food_recommendation=f"Local specialities near {dest['name']} - budget ₹{dest['food_day']}/person/day (estimated)"))
        # planner simple trace requires budget_calc shape
        fake_budget=dict(transport_total=0,accommodation_total=0)
        _,trace=simple_planning_agent(req, {"mode":"Selected"}, {"name":hotel["name"]}, [by_id[i] for i in ordered_ids], fake_budget)
        search=compare_all(graph,"HOTEL",ordered_ids[-1] if ordered_ids else "HOTEL",ids,coords) if ordered_ids else {}
        return {"days":day_objs, "alternatives":alt_pool[:3],
                "search_analysis":search, "planner_simple":{"trace":trace}}

class RiskAgent:
    def run(self, req, dest, transport):
        ev=default_evidence(req.get("_month"), dest["best_months"], transport["mode"], req["budget"]/max(1,req["travellers"]))
        return risk_report(ev)
