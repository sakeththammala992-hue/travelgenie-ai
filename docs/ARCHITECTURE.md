# TravelGenie AI — Architecture & Syllabus Mapping (Modules I–IX)

```
User (React SPA) ──REST /api──▶ FastAPI ──▶ Travel Coordinator Agent (state dict)
                                         ├─ DestinationAgent  (score = budget-fit + popularity*0.3 + season 20 + interest 12×matches + traveller-fit 10)
                                         ├─ TransportationAgent (haversine(priced): Flight 3200+4.2/km, Train 600+1.1/km, Bus 350+1.6/km, Car 1800+9/km — ESTIMATES)
                                         ├─ HotelAgent (tier multipliers budget .55 / mid 1 / premium 1.9 / luxury 3.4 × base — ESTIMATES)
                                         ├─ BudgetAgent (3 plans; misc = 8% of subtotal; overrun & savings rules)
                                         ├─ ItineraryAgent (Module III hill-climbing order → balanced days ≤8.5h, slots, legs, alternatives)
                                         ├─ UninformedSearchAgent (Module II UCS/BFS/DLS/IDS on city graph)
                                         ├─ ConstraintSolverAgent (Module IV CSP backtracking + alpha-beta minimax)
                                         ├─ InferenceAgent (Module V forward/backward chaining over KB facts)
                                         ├─ RiskAgent (Module VIII Bayesian exact+sampling, pgmpy-validated)
                                         └─ LearningAgent (Module IX DT/kNN/Q-learning, retrained with feedback)
Persistence: MongoDB Atlas if MONGODB_URI reachable else backend/data_store.json (identical interface)
Map: OpenStreetMap/Leaflet   Charts: Recharts   PDF: reportlab (fallback hand-written PDF)
Frontend pages: Home/Dashboard, Planner (🎓 I–IX card), 🎓 Modules I–IX Lab (live demo I→IX), + v2/v3/v4 pages
```

**Module I** — PEAS agent contract + runtime measures in `ai/agent_spec.py`
(`GET /api/agent/spec`); `performance_measures()` scores every finished plan.
**Module II** — `ai/uninformed_search.py`: UCS priority=g (optimal), BFS priority=hops,
DLS(depth limit, cutoff flag), IDS; generic over any weighted graph → run on the
14-city graph (`POST /api/search/uninformed`) and on the attraction graph
(alongside Module III in `/api/search/run`).
**Module III** — graph nodes = hotel+attractions, edges = haversine km, h = straight-line to goal.
A* f=g+h trace · Best-First f=h · Hill-Climbing pairwise-swap TSP-path · Beam width-3 prefix search.
**Module IV** — `ai/decision.py`: CSP variables Transport×HotelCategory×Pace; unary
constraints prune domains (distance/budget/duration), C1 (total ≤ budget) checked by
backtracking with MRV variable selection + forward checking; preference-first value
ordering reproduces the Coordinator's own choices and backtracks visibly when the
budget tightens; UNSAT returns cheapest-possible + shortfall. Game tree: MAX traveller
{Recommended, Balanced, Premium} vs MIN Nature {Normal, FuelSurge, HotelSurge, Rain};
minimax evaluates all 12 leaves, alpha–beta (Premium→Balanced→Economy move ordering)
returns the identical value with pruned-branch traces.
**Module V** — `ai/inference.py`: facts = grounded predicates from KB + request
(thresholds asserted symbolically: LongDistance/InSeason/OverBudget/…); generic
unification (repeated-variable consistency); forward chaining to fixpoint with
fired-rule trace (R1 suitable→Recommended, R2 interest→InterestMatch, R3→TopRecommendation,
R4 long-distance→Flight/Train, R5 over-budget→economy levers, R6 risk→indoor swap,
R7 in-season→SeasonReady); backward chaining proves one goal as a tree over BASE facts.
**Module VI** — frames + relations; reasoning rules in `KB.query` (family / adventure / hotels-near / budget / semantic).
**Module VII** — state=(transport,hotel,days[]), actions ChooseTransport/ChooseHotel/AddAttraction,
constraints budget/days/hours; planners: Simple, State-Space A*, Partial-Order topo-sort, Hierarchical HTN.
**Module VIII** — BN DAG & CPTs in `bayesian.py` (assumptions returned by API); exact enumeration over 512 assignments + 4000-sample approximate inference.
**Module IX** — entropy/info-gain feature ranking, sklearn DecisionTree+exported rules, kNN(k=5),
Q-learning bandit (α=0.2, ε=0.2, 600 episodes); feedback endpoint appends labelled rows.

Verified demo numbers are in `docs/TESTING.md` (T1–T24); module rationale in `docs/MODULE-I-IX-MAPPING.md`.
