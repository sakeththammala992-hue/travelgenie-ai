# TravelGenie AI — Module I–IX Mapping (2026 Guidelines)

> Rule from the guidelines: *"Select suitable concepts from each module and justify
> their use. Do not add unrelated algorithms just to mention them."*
> Every row below names the concept, **where it runs in the code**, **which API/UI
> calls it**, and **why it fits this problem**. All demo numbers were produced by
> running the code (see `docs/TESTING.md`).

**Problem (one line):** Travellers must jointly choose a destination, transport,
hotel, day-by-day itinerary and budget under uncertainty — a task that is
simultaneously a search, a constraint, a logic, a probability and a learning
problem. That is why all nine modules appear, each doing the job it is best at.

| Module | Concept selected | Implemented in | Demo (live) | Why this concept fits |
|---|---|---|---|---|
| **I — Introduction to AI** | Intelligent agent + PEAS + performance measures + ethics | `backend/app/ai/agent_spec.py`; `performance_measures()` computed from each finished plan; `GET /api/agent/spec` (+`?trip_id=` measures) | Modules Lab → Module I card; and `agent_performance` in every `POST /api/trips/plan` response | Frames the whole system as one learning, goal/utility-based agent with specialist sub-agents. Performance is *measured* (budget %, feasible days, CV accuracy), not asserted. |
| **II — Uninformed Search** | **Uniform Cost Search** (optimal, g-only) + BFS + Depth-Limited + Iterative Deepening | `backend/app/ai/uninformed_search.py` (`uniform_cost_search`, `breadth_first_search`, `depth_limited_search`, `iterative_deepening_search`, city graph); `POST /api/search/uninformed` | Modules Lab → Module II: **Pune→Jaipur**: UCS ₹3,235 via Mumbai–Udaipur vs BFS ₹4,011 via Goa–Ahmedabad (both 3 hops); DLS(2) cutoff-fails, IDS recovers at depth 3 | Transport routing needs the *provably cheapest* fare; UCS is optimal for positive edge costs and needs no heuristic (none exists honestly between cities). BFS/DLS/IDS are shown to teach *why* we don't use them for cost: BFS ignores cost, DLS can miss the goal. |
| **III — Informed Search** | **A\*** (f=g+h), Greedy Best-First, Hill-Climbing, Beam Search | `backend/app/ai/search_algorithms.py`; `POST /api/search/run` (also returns Module-II UCS on the same graph) | Modules Lab → Module III; Jaipur graph: A\* cost ≈3.25 km | Inside a city we *do* have a good heuristic (straight-line distance to goal), so informed search explores fewer nodes than UCS on the same graph — the II→III comparison is run live in one response. |
| **IV — Optimal Decisions in Games** | **CSP with backtracking (MRV + forward checking)** and **Minimax + Alpha–Beta pruning** (traveller MAX vs hostile Nature MIN) | `backend/app/ai/decision.py` (`csp_solve`, `minimax_plan_choice`); `POST /api/decision/run` | Modules Lab → Module IV: ₹80k → Flight/mid/balanced (₹51,619, 0 backtracks); ₹45k → Flight backtracked → Train/mid; ₹15k → **UNSAT** + ₹16,268 shortfall. Minimax robust choice flips Economy(₹30k)→Balanced(₹60k)→Premium(₹80k); alpha-beta 6 leaves vs minimax 12 | A trip is a constraint problem (budget × transport × hotel × pace must all hold together) → CSP/backtracking gives a *proof* of feasibility or unsatisfiability. The plan choice under price/weather surges is a worst-case game → minimax chooses robustly; alpha-beta proves the same value faster. |
| **V — Inferences** | **First-order logic, unification, forward chaining + backward chaining** with proof traces | `backend/app/ai/inference.py` (generic `unify`, `forward_chain`, `backward_chain`; 7 travel rules R1–R7); `POST /api/inference/run` | Modules Lab → Module V: forward derives `TopRecommendation(Jaipur)` etc.; backward proves `TopRecommendation(?d)` → `{?d: Jaipur}` with tree R3→R1/R2→KB facts; `SuitableFor(Manali, family)` correctly **fails** | Recommendations must be *explainable rules*, not opaque scores: "suitable for your type AND matches your interest ⇒ top recommendation". Forward = derive everything; backward = prove one goal (goal-driven), both shown. |
| **VI — Knowledge Representation & Reasoning** | **Frames + semantic relations** (Destination frames; `suitableFor`, `category`, `hasAttraction`, `hasHotelSample`) + rule queries | `backend/app/ai/knowledge_base.py` (`TravelKB`); `POST /api/kb/query` | Modules Lab → Module VI: "family travel?", "hotels near Amber Fort" (≤5 km haversine), "within budget" | Domain facts (coordinates, slots, relations) must be stored once and reused by Modules II–V, VIII, IX. Frames are the natural representation for destination records. |
| **VII — State Space Planning** | State-space search (A\* over abstract state), **partial-order planning** (topological prerequisites), **hierarchical HTN** decomposition, greedy planner | `backend/app/ai/planner.py`; included in every plan as `planner_analysis` | Modules Lab → Module VII runs a full plan and shows `state_space.found`, partial-order sequence `ChooseTransport → ChooseHotel → DayPlans → AddAttraction → BudgetCheck → RiskCheck` | Building a trip is planning: initial state = request, goal = feasible itinerary ≤ budget, actions have preconditions (hotel before day plans). HTN mirrors how the Coordinator decomposes the task. |
| **VIII — Uncertainty in AI** | **Bayesian Network** (9 variables, explicit CPTs), exact enumeration + forward-sampling approximate inference (pgmpy cross-check when installed) | `backend/app/ai/bayesian.py`; `POST /api/bayesian/infer` | Modules Lab → Module VIII: toggle SeasonGood/WeatherGood/… → P(OverallSuccess), P(DelayRisk), P(OverrunRisk) change monotonically | Weather/prices are *uncertain*: logic (V) can't weigh "maybe rain". The BN quantifies risk and drives recommendations (buffer day, indoor swap). CPTs are labelled illustrative priors. |
| **IX — General Model of Learning Agents** | **Inductive learning** (decision tree, entropy/info-gain), **instance-based kNN**, **Q-learning** contextual bandit; learning element retrains on user feedback | `backend/app/ai/learning.py`; `POST /api/ml/recommend`, `POST /api/trips/{id}/feedback` | Modules Lab → Module IX: predicted profile + 5-fold CV (≈0.79 tree / ≈0.85 kNN on current seed+feedback) | Personalisation must be *learned from examples*, not hand-coded. Feedback loop closes Russell & Norvig's learning-agent diagram: performance element (planner) ↔ critic (ratings) ↔ learning element (DT/kNN/Q) ↔ problem generator (suggestions). Seed data is labelled synthetic. |

## How the modules compose (one request, Delhi→Jaipur, 4 days, ₹80,000)

1. **I** — agent perceives the request; PEAS defines success (measured later).
2. **VI** — KB frames supply destinations/attractions/hotels.
3. **V** — rules derive `Recommended/TopRecommendation(Jaipur)` (trace shown).
4. **II/III** — UCS proves the cheapest city route; A\*/hill-climbing order the city's attractions.
5. **IV** — CSP proves Flight+mid+balanced fits ₹80k (or backtracks/UNSAT at other budgets); minimax picks the robust plan under surges.
6. **VII** — planner sequences actions into a feasible day-wise plan.
7. **VIII** — BN returns P(success) ≈ 0.65, delay/overrun risks + advice.
8. **IX** — DT/kNN predict traveller profile; your 1–5★ feedback retrains it next time.
9. **I (again)** — performance measures are computed from the finished plan and shown in the Planner card.

## Deliberately NOT used (and why — expect this question)

- **Greedy Best-First as the main router:** fast but not optimal — UCS/A* are used where optimality matters.
- **Full MCTS / game-tree for booking:** there is no adversary booking tickets; the honest "opponent" is worst-case Nature (Module IV minimax), while *expected-case* uncertainty is the Bayesian net (VIII). Using both is a deliberate contrast.
- **Resolution theorem proving:** forward/backward chaining already prove the goal set; resolution would add machinery without new behaviour.
- **Deep RL:** the learning task is small/tabular (profile → archetype); Q-learning bandit + supervised DT/kNN are proportionate and auditable.
