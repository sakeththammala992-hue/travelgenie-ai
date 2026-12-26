"""MODULE VII - State Space Planning.
Initial state = user requirements; Goal = complete feasible itinerary within budget/days.
Actions: ChooseTransport, ChooseHotel, AddAttraction(day), AddMeal, InsertBuffer.
Constraint checking + 4 planners: Simple(greedy), StateSpace(A*/BFS over abstract state),
PartialOrder(topological prerequisites), Hierarchical(abstract->primitive refinement)."""
import heapq

class TravelState:
    def __init__(self, initial):
        self.initial=initial  # dict with requirements
        self.transport=None; self.hotel=None; self.days=[]  # days: list of attraction lists
        self.budget_used=0
    def copy(self):
        s=TravelState(self.initial); s.transport=self.transport; s.hotel=self.hotel
        s.days=[list(d) for d in self.days]; s.budget_used=self.budget_used; return s
    def is_goal(self):
        req=self.initial
        n=sum(len(d) for d in self.days)
        return (self.transport is not None and self.hotel is not None
                and len(self.days)==req.get("days",3) and n>=req.get("days",3)*2
                and self.budget_used<=req.get("budget",10**9)*1.05)
    def summary(self):
        return dict(transport=self.transport["mode"] if self.transport else None,
                    hotel=self.hotel["name"] if self.hotel else None,
                    days_filled=len(self.days), attractions=sum(len(d) for d in self.days),
                    budget_used=round(self.budget_used))

def simple_planning_agent(req, transport, hotel, ordered_attractions, budget_calc):
    """Greedy forward planning: pick cheapest feasible transport+hotel, fill days greedily."""
    s=TravelState(req); s.transport=transport; s.hotel=hotel
    s.budget_used=budget_calc["transport_total"]+budget_calc["accommodation_total"]
    s.days=[[] for _ in range(req.get("days",3))]
    per_day={}
    trace=[f"Initial state: {req}"]
    for a in ordered_attractions:
        placed=False
        for di in range(len(s.days)):
            hrs=sum(x["duration_hours"] for x in s.days[di])+a["duration_hours"]
            if hrs<=8.5:
                s.days[di].append(a); s.budget_used+=a.get("ticket_cost_inr",0)*req.get("travellers",1)
                trace.append(f"Add {a['name']} to Day {di+1} (day hours={hrs})"); placed=True; break
        if not placed: trace.append(f"Skip {a['name']} - day capacity (8.5h) exceeded")
    return s, trace

def state_space_search(req, transport_opts, hotel_opts, attractions, budget_calc_fn, max_expansions=300):
    """A* over abstract state (transport_idx, hotel_idx, attractions_added_bucket) - simplified demo search."""
    # state: (t_idx,h_idx,k attractions placed)
    def est_cost(ti,hi,k):
        return transport_opts[ti]["price_pp"]*req["travellers"] + hotel_opts[hi]["price"]*req["days"]*max(1,(req["travellers"]+1)//2) + k*800
    def h(state):
        ti,hi,k=state; need=max(0, req["days"]*2-k)
        return need*500  # optimistic remaining sightseeing cost
    start=(0,0,0); goal_k=req["days"]*2  # at least 2/day
    heap=[(est_cost(0,0,0)+h(start),0,start,["Start"])]
    seen={}; expanded=0; trace=[]
    while heap and expanded<max_expansions:
        f,g,state,path=heapq.heappop(heap); ti,hi,k=state; expanded+=1
        trace.append(dict(state=state,f=round(f),expanded=expanded))
        if k>=goal_k and est_cost(ti,hi,k)<=req["budget"]*1.05:
            return dict(algorithm="State-Space A* Planning", found=True, state=dict(transport_idx=ti,hotel_idx=hi,attractions=k),
                        estimated_cost=round(est_cost(ti,hi,k)), expansions=expanded, path=path, trace=trace[:30],
                        transport=transport_opts[ti], hotel=hotel_opts[hi])
        if state in seen and seen[state]<=g: continue
        seen[state]=g
        # actions
        for nti in range(min(3,len(transport_opts))):
            ns=(nti,hi,k); heapq.heappush(heap,(est_cost(*ns)+h(ns), est_cost(*ns), ns, path+[f"ChooseTransport({transport_opts[nti]['mode']})"]))
        for nhi in range(min(4,len(hotel_opts))):
            ns=(ti,nhi,k); heapq.heappush(heap,(est_cost(*ns)+h(ns), est_cost(*ns), ns, path+[f"ChooseHotel({hotel_opts[nhi]['name']})"]))
        if k<goal_k:
            ns=(ti,hi,k+1); heapq.heappush(heap,(est_cost(*ns)+h(ns), est_cost(*ns), ns, path+[f"AddAttraction#{k+1}"]))
    return dict(algorithm="State-Space A* Planning", found=False, expansions=expanded, trace=trace[:30])

PRE_REQS={"ChooseHotel":["ChooseTransport"], "DayPlans":["ChooseHotel","ChooseTransport"],
          "AddAttraction":["DayPlans"], "BudgetCheck":["AddAttraction"], "RiskCheck":["BudgetCheck"]}

def partial_order_plan():
    """Topological ordering of subtasks respecting prerequisites (partial-order planning demo)."""
    order=[]; temp=set(); perm=set(); trace=[]
    def visit(n,stack):
        if n in perm: return
        if n in temp: raise ValueError(f"Cycle at {n}")
        temp.add(n)
        for pre in PRE_REQS.get(n,[]): visit(pre,stack)
        temp.remove(n); perm.add(n); order.append(n); trace.append(f"{n} after {PRE_REQS.get(n,[])}")
    visit("RiskCheck",[])
    return dict(algorithm="Partial-Order Planning", order=order, prerequisites=PRE_REQS, trace=trace)

def hierarchical_plan(req, n_attractions):
    return dict(algorithm="Hierarchical Task Network Planning",
      decomposition=[
        dict(task="PlanTrip", expands_to=["SelectTransport","SelectAccommodation","BuildDayPlans","OptimiseBudget","AssessRisk"]),
        dict(task="BuildDayPlans", expands_to=[f"DayPlan(Day {i+1}: morning+afternoon+evening)" for i in range(req.get("days",3))]),
        dict(task="DayPlan", expands_to=["AssignMorningAttraction","AssignAfternoonAttraction","InsertMeal","OrderByGeography (Hill-Climbing)"]),
        dict(task="SelectTransport", expands_to=["CompareModes(distance-priced)","PickWithinBudget"]),
        dict(task="SelectAccommodation", expands_to=["FilterByTierBudget","RankByRating/Distance"]),
      ],
      note="Abstract tasks refined to primitive actions; each refinement checked against constraints before execution.",
      primitive_count_estimate=5+req.get("days",3)*4)

def replan_demo(old_req, new_req):
    changed=[k for k in new_req if old_req.get(k)!=new_req.get(k)]
    return dict(changed_requirements=changed,
        invalidated=["hotel selection" if "budget" in changed else "none",
                     "day plans" if "days" in changed or "travellers" in changed else "route order only"],
        action="Re-run coordinator agents affected by changed constraints (transport/hotel/budget/day-plan); itinerary order preserved where valid.")
