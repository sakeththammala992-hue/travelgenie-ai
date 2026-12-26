# TravelGenie AI — Architecture & Syllabus Mapping

```
User (React SPA) ──REST /api──▶ FastAPI ──▶ Travel Coordinator Agent (state dict)
                                        ├─ DestinationAgent  (score = budget-fit + popularity*0.3 + season 20 + interest 12×matches + traveller-fit 10)
                                        ├─ TransportationAgent (haversine(priced): Flight 3200+4.2/km, Train 600+1.1/km, Bus 350+1.6/km, Car 1800+9/km — ESTIMATES)
                                        ├─ HotelAgent (tier multipliers budget .55 / mid 1 / premium 1.9 / luxury 3.4 × base — ESTIMATES)
                                        ├─ BudgetAgent (3 plans; misc = 8% of subtotal; overrun & savings rules)
                                        ├─ ItineraryAgent (Module III hill-climbing order → balanced days ≤8.5h, slots, legs, alternatives)
                                        ├─ RiskAgent (Module VIII Bayesian exact+sampling, pgmpy-validated)
                                        └─ LearningAgent (Module IX DT/kNN/Q-learning, retrained with feedback)
Persistence: MongoDB Atlas if MONGODB_URI reachable else backend/data_store.json (identical interface)
Map: OpenStreetMap/Leaflet   Charts: Recharts   PDF: reportlab (fallback hand-written PDF)
```

**Module III** — graph nodes = hotel+attractions, edges = haversine km, h = straight-line to goal.
A* f=g+h trace · Best-First f=h · Hill-Climbing pairwise-swap TSP-path · Beam width-3 prefix search.
**Module VI** — frames + relations; reasoning rules in `KB.query` (family / adventure / hotels-near / budget / semantic).
**Module VII** — state=(transport,hotel,days[]), actions ChooseTransport/ChooseHotel/AddAttraction,
constraints budget/days/hours; planners: Simple, State-Space A*, Partial-Order topo-sort, Hierarchical HTN.
**Module VIII** — BN DAG & CPTs in `bayesian.py` (assumptions returned by API); exact enumeration over 512 assignments + 4000-sample approximate inference.
**Module IX** — entropy/info-gain feature ranking, sklearn DecisionTree+exported rules, kNN(k=5),
Q-learning bandit (α=0.2, ε=0.2, 600 episodes); feedback endpoint appends labelled rows.
