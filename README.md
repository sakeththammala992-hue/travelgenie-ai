# TravelGenie AI — Multi-Agent Intelligent Travel Planning & Budget Optimization

A full-stack platform where **7 specialised agents** (Coordinator, Destination, Transportation, Hotel,
Itinerary, Budget, Risk) + a Learning Agent collaborate to plan a trip end-to-end, implementing
Fundamentals of AI **ALL Modules I–IX as working code** (the 🎓 Modules I–IX Lab page demos each live, in order).
See `docs/MODULE-I-IX-MAPPING.md` (concept → file → endpoint → why), `docs/TESTING.md` (24 verified test cases),
and `docs/PRESENTATION.md` (slide outline, live-demo script, Q&A).

> **Data honesty:** hotel/flight/train prices are **distance/tier-based estimates (`is_estimated=true`)**,
> clearly labelled in API + UI — never presented as live availability. Coordinates, distances, budgets,
> search costs and ML metrics are computed live from the request + knowledge base.

## Quick start (verified locally)
```bash
# Backend  (terminal 1)
cd backend
pip install -r requirements.txt        # core needs listed first; langchain/crewai/faiss optional-heavy
python -m uvicorn app.main:app --port 8000 --reload
# Docs: http://localhost:8000/docs    Health: http://localhost:8000/api/health

# Frontend (terminal 2)
cd frontend
npm install
npm run build        # optional production check (verified)
npm run dev          # http://localhost:5173  (Vite proxies /api -> localhost:8000)
```
No Mongo/OpenAI key? The app still runs: persistence falls back to `backend/data_store.json`,
LLM answers fall back to RAG+KB templates. Set `MONGODB_URI` (MongoDB Atlas) and/or
`OPENAI_API_KEY` in the environment (see `.env.example`) for those integrations.
Docker: `docker compose up` (mongo + backend + frontend).

## Phase 1 — Planning
- **Problem:** travellers juggle destinations, transport, hotels, budgets and uncertainty manually; generic chatbots don't optimise or explain.
- **Solution:** multi-agent system — coordinator decomposes the request, specialists return structured outputs, traditional-AI modules (search/planning/KB/Bayesian/learning) do the reasoning, UI lets the user edit the plan before any booking.
- **Scope:** 12 destinations / 96 attractions KB, estimated transport+hotels, day-wise itineraries, 3 budget plans, Bayesian risk, ML profile, maps, PDF reports, auth, saved trips, feedback loop. Out of scope: real booking payments, live inventory (needs paid travel APIs).

## Phase 2 — AI & Mathematical Design → Module map
| Module | Implementation | Where |
|---|---|---|
| **I Introduction to AI** | Intelligent-agent design (PEAS: performance measures, environment properties, actuators, sensors), agent program loop, design justifications + ethics; performance measures **computed live from each finished plan** (budget %, feasible days, duplicates, search/Bayes/CSP/CV values) | `agent_spec.py`, `GET /api/agent/spec`, `agent_performance` in every plan |
| **II Uninformed Search** | **Uniform Cost Search** (optimal, priority=g only), BFS (fewest hops), Depth-Limited Search, Iterative Deepening over a 14-city route graph (leg fare = train-proxy 600+1.1/km, same formula as transport pricing); also run on the attraction graph for the II-vs-III comparison | `uninformed_search.py`, `POST /api/search/uninformed`, Modules Lab |
| **III Informed Search** | A* (f=g+h), Greedy Best-First, Hill-Climbing (swap improvement), Beam Search (width 3) over haversine attraction graph; traces with g/h/f exposed | `backend/app/ai/search_algorithms.py`, `POST /api/search/run`, AI Lab |
| **IV Optimal Decisions in Games** | **CSP solved by backtracking with MRV + forward checking** over Transport×Hotel×Pace (budget/distance/duration constraints; UNSAT returns cheapest-possible + shortfall + relaxations) and a **game tree: traveller(MAX) vs hostile Nature(MIN), minimax vs alpha–beta pruning** with move ordering (identical value, fewer leaves — counters in API) | `decision.py`, `POST /api/decision/run` (`/csp`, `/minimax`), Modules Lab |
| **V Inferences** | **First-order logic**: grounded KB facts + generic unification, **forward chaining** (all derivations with fired-rule trace, R1–R7) and **backward chaining** (goal proof trees; existential `(?d)` binding; false goals fail cleanly) | `inference.py`, `POST /api/inference/run`, Modules Lab |
| **VI Knowledge Representation** | Frames (Destination slots) + semantic relations (`suitableFor`, `hasAttraction`, `hasHotelSample`, transport modes); rule reasoning: family-suitable, adventure attractions, hotels-near-attraction (≤5 km), within-budget | `knowledge_base.py`, `POST /api/kb/query` |
| **VII State-Space Planning** | Initial=user req, Goal=feasible itinerary ≤budget; Simple greedy planner, State-Space A* over (transport,hotel,attractions), Partial-Order (topological prerequisites), Hierarchical HTN decomposition; replan-on-change helper | `planner.py`, in every plan response (`planner_analysis`) |
| **VIII Uncertainty (Bayesian)** | 9-var BN (Season→Weather→DelayRisk/Suitability; PriceVolatility+BudgetFlex→OverrunRisk→OverallSuccess), explicit CPTs + assumptions, **exact enumeration + forward-sampling**, pgmpy model built & validated when installed | `bayesian.py`, `POST /api/bayesian/infer` |
| **IX Learning Agents** | Decision Tree (sklearn, 5-fold CV, entropy/info-gain, exported rules = inductive learning), kNN instance-based (k=5), tabular Q-learning contextual bandit (γ=0, ε-greedy); user trip feedback appends training rows | `learning.py`, `POST /api/ml/recommend` |

Agents (`backend/app/ai/agents.py`): Destination (preference/budget/season scoring w/ reasons),
Transportation (haversine-distance-priced Flight/Train/Bus/Car), Hotel (tier×rating, estimated),
Budget (Transport+Hotel·nights·rooms+Food+Tickets+Local+Activities+8% misc → **Budget/Balanced/Premium**,
overrun + savings), Itinerary (hill-climb ordering, balanced ≤8.5h days, morning/afternoon/evening slots,
legs, alternatives, editable in UI), Risk (Bayesian), Learning. LangGraph/CrewAI/LangChain are
integration points (guarded; coordinator uses the same LangGraph-style state dict so agents can be
registered as graph nodes — see `langgraph_note` in API responses). RAG: TF-IDF cosine over KB docs
(FAISS-ready), OpenAI chat if `OPENAI_API_KEY` set (`rag_llm.py`).

## Phases 3–8 — Structure
```
travelgenie-ai/
├── backend/            FastAPI app (app/main.py = REST, app/database.py = Mongo ⇄ JSON store)
│   ├── app/ai/         search_algorithms · knowledge_base · planner · bayesian · learning · agents · rag_llm
│   ├── app/data.py     KB source data (destinations, attractions, origins; prices ESTIMATED by formula)
│   ├── tests/test_ai.py  unit tests        test_e2e.py  live API test (B=http://127.0.0.1:8027)
│   └── requirements.txt · Dockerfile · run.py
├── frontend/           Vite + React + TS + Tailwind + Recharts + React-Leaflet (src/pages: Home/Dashboard,
│                       Planner, Destinations, Finder, Map, MyTrips, AILab, Assistant, Settings)
├── docker-compose.yml  mongo + backend + frontend
└── docs/ARCHITECTURE.md
```

## API (selected) — full schema at `/docs`
`GET /api/health · /api/dashboard/stats · /api/destinations · /api/hotels · /api/transport · /api/trips`
`POST /api/trips/plan` (run all agents, saves trip) · `POST /api/auth/register|login` (JWT)
`POST /api/search/run` · `POST /api/kb/query` · `POST /api/bayesian/infer` · `POST /api/ml/recommend`
`GET /api/agent/spec` (I) · `POST /api/search/uninformed` (II) · `POST /api/decision/run|csp|minimax` (IV) · `POST /api/inference/run` (V) · `GET /api/modules` · every plan also returns `uninformed_search`, `csp_analysis`, `game_analysis`, `inference_analysis`, `agent_performance`
`POST /api/chat` (RAG+KB) · `POST /api/trips/{id}/feedback` · `GET /api/reports/{id}` · `GET /api/reports/{id}/pdf`

## Phase 7 — Testing (verified)
```bash
cd backend && python tests/test_ai.py                      # 6 unit tests: haversine, A*/hill/beam, Bayesian monotonicity, KB, planner+entropy
python tests/test_modules_iix.py                           # 12 unit tests: PEAS/performance, UCS≤BFS cost, DLS/IDS, CSP accept/backtrack/UNSAT, minimax=α-β, unify/FC/BC (ALL PASS)
python test_v5_guidelines.py                               # needs server on 8000: I→II→IV→V live + plan integration (ALL_V5_GUIDELINES_OK)
python test_e2e.py                        # needs server on 8027: plan→search→KB→Bayesian→ML→chat→stats→PDF→auth→feedback (ALL_OK)
cd frontend && npm run build              # tsc + vite build (verified)
```
Full evidence table (24 cases incl. incorrect inputs): `docs/TESTING.md`.
Verified outputs (Delhi→Jaipur, 4d, 2 travellers, ₹80k): Balanced ₹47,036 (58.8%),
A* 2.56 km vs Hill-Climbing tour 20.18 km vs Beam 15.05 km, Decision-Tree CV 0.79 / kNN 0.85,
pgmpy model valid. _(Re-run to get current numbers — nothing above is hardcoded in the UI.)_

## Premium Upgrade (v2) — Autonomous Multi-Agent Platform
Existing features preserved; all v1 plan fields unchanged. New capabilities:
- **Autonomous NL Planner** (`POST /api/planner/autonomous`, hero search on Home): parses natural language
  (origin/destination/days/travellers/budget/interests/hotel/transport/date), asks follow-up questions for
  missing essentials, merges saved memory preferences, then runs all agents. `"3 friends"` → 4 travellers (assumption stated).
- **10-Agent Activity Center**: Master, Destination, Transport, Hotel, Itinerary, Budget, **Weather**
  (live Open-Meteo, KB-estimate fallback labelled), **Food** (distance-ranked KB restaurants), **Safety**,
  Companion — shown in Planner + dedicated page. Itinerary **conflict detection** (overloaded days,
  opening-hour mismatches, duplicates). `POST /api/trips/{id}/replan` re-runs only changed constraints.
- **Budget v2**: Economy/Balanced/Premium with shopping (4%) + emergency reserve (7%) lines,
  per-person & daily-spending limits, side-by-side Budget dashboard; `POST /api/budget/adjust` computes
  ranked savings levers with amounts. **Expense Tracker** (planned-vs-actual), **reviews** aggregate live.
- **AI Companion** (`POST /api/companion/ask`): trip-aware answers (tomorrow, remaining budget, food,
  packing, rain alternatives, ≤₹ activities, routes) using the saved trip + tracked expenses.
- **Group Travel**: groups/members/preferences/votes, preference-conflict compromises, expense splitting
  with greedy who-owes-whom settlement.
- **Smart Memory** (`/api/preferences`): saved hotel/transport/style/interests reused by the NL planner;
  **Alerts** (`/api/alerts`) from computed overruns/conflicts + Bayesian risks + weather (source-labelled).
- **Documents** (`/api/documents/upload` PDF/txt ≤8 MB, owner-checked): text extraction (pypdf if present,
  else stream fallback) + TF-IDF RAG Q&A. **Currency** live via ExchangeRate-API. Rate limiting (180/min/IP) + request logging.
- New tests: `tests/test_v2_units.py`, live `test_v2.py` (NL→plan, companion, groups, docs, expenses, reviews, replan — ALL_V2_OK).

## Autonomous Ecosystem Upgrade (v3)
All v1/v2 features preserved. New in `app/ai/v3.py` + routes in `main.py`:
- **What-If Simulator** `POST /api/simulate` (days/budget/travellers/destination/hotel/transport → full re-plan, delta vs original, **not saved**) and **3-plan comparison** `POST /api/plans/compare` (Economy/Balanced/Premium each re-run through the agent stack).
- **Autonomous replanning** `POST /api/trips/{id}/auto-replan` (triggers: weather → indoor-first reordering saved as new trip; budget/transport → economy/flight re-runs with explanation). **Constraint Solver** `POST /api/solver/solve` (max hours/day, ticket cap, accessibility filter with labelled KB estimates).
- **Packing** (`/api/packing`, temp/activity/duration-aware quantities), **Readiness checker** (`/api/readiness` — visa guidance explicitly defers to official sources, never fabricated), **Eco optimizer** (`/api/eco` — CO₂ by mode from distance factors, greenest + offset guide), **Events** (`/api/events` — recurring seasonal festivals, verify-dates labelling).
- **Price Watcher** (`/api/watchers` + `/check`): snapshot baseline vs current KB estimate, plus user-recorded observed prices that trigger real delta/target alerts (history stored). **Receipt Scanner** (`/api/receipts/scan`): RapidOCR for images + PDF text layer, regex amount/date/merchant extraction, category suggestion, auto-saves expense (verify-first note).
- **Safety Center**: emergency numbers by country table, rule-based **suspicious-offer scorer** (`/api/risk/check-offer`, incl. claimed-price vs estimate check), consent-gated location sharing (400 without consent). **Journal** (`/api/journal`) timeline and **Bookings** (`/api/bookings` CRUD/PATCH — user-entered references/policies only).
- **Adaptive profile** (`/api/adaptive/profile`): memory + visited + reviews + retrained learning summary feeding recommendations.
- **Voice Companion** (frontend Web Speech API): microphone input + spoken replies/itinerary summary, language select en-IN/hi-IN/te-IN/en-US (Chrome/Edge; graceful fallback). **Offline/PWA**: `public/sw.js` (network-first API cache, cache-first shell; registered in production builds) + manifest + Offline page using localStorage trip cache and JSON download.
- Tests: `tests/test_v3_units.py`, live `test_v3.py` (ALL_V3_OK incl. real RapidOCR image scan), `ocr_test.py`. New deps: `pypdf`, `rapidocr-onnxruntime`, `reportlab` (PDF export now real when installed).

## Top-6 Upgrade (v4): Live Data, Routes, Editing, Sharing, Jobs, Booking
1. **Live prices** (`/api/live/check`): real hotels from OpenStreetMap/Overpass (names, websites, distance — no fabricated prices); flights via Amadeus/SerpApi **when keys are configured** (`.env.example`), otherwise labelled distance estimates + partner links.
2. **Real map routes** (`/api/routes/route`): OSRM driving routes with geometry + duration/distance (Delhi→Jaipur verified: 284.9 km, 3.61 h); Map page draws the real road polyline with straight-line fallback labelled.
5. **Drag-and-drop itinerary** in Planner (drag activities between days, hover highlight, per-day hours).
3. **Calendar + Share**: `GET /api/trips/{id}/calendar.ics` (importable), `POST /api/trips/{id}/share` → public read-only `/#share=<token>` view, WhatsApp share button.
4. **Background jobs**: daemon thread re-checks price watchers every `JOB_INTERVAL_SEC` (default 900 s), queues/sends email via SMTP when `SMTP_*`+`ALERT_EMAIL` are set (otherwise logged in-app — status at `/api/jobs/status`, manual run at `/api/jobs/run`).
6. **Booking deep links**: Booking.com/Google Hotels/Google Flights/MakeMyTrip/Skyscanner search URLs with trip pre-filled (live prices on partner sites; TravelGenie takes no payment).
Tests: `test_v4.py` (ALL_V4_OK — OSRM, OSM hotels, ICS, share, jobs). New env vars documented in `.env.example`.

## Guidelines Upgrade (v5, 2026): Complete Modules I–IX for Presentation
All v1–v4 features preserved; plan responses gain `uninformed_search`, `csp_analysis`, `game_analysis`, `inference_analysis`, `agent_performance`.
- **Module I** `GET /api/agent/spec`: PEAS agent design, environment properties, ethics; `?trip_id=` adds live performance measures. Planner shows a 🎓 Modules I–IX card scored from the plan.
- **Module II** `POST /api/search/uninformed`: UCS/BFS/DLS/IDS on the city graph — Pune→Jaipur UCS ₹3,235 (optimal) vs BFS ₹4,011, DLS(2) cutoff, IDS recovers. `/api/search/run` also returns UCS on the attraction graph vs A*.
- **Module IV** `POST /api/decision/run`: CSP backtracking (MRV + forward checking) — ₹80k accepts Flight/mid, ₹45k backtracks to Train, ₹15k proves UNSAT (shortfall ₹16,268); minimax vs alpha–beta (move-ordered, 6/12 leaves at ₹80k, identical value).
- **Module V** `POST /api/inference/run`: FOL unification, forward chaining (R1–R7, fired-rule trace) + backward chaining proof trees (`TopRecommendation(?d)` → Jaipur; false goals fail cleanly; malformed queries → 400).
- **🎓 Modules I–IX Lab page** (`frontend/src/pages/ModulesPage.tsx`): run I→IX live in presentation order, each card with summary + full JSON trace; one-click full sequence.
- **Presentation package:** `docs/MODULE-I-IX-MAPPING.md`, `docs/TESTING.md` (24 verified cases), `docs/PRESENTATION.md` (slides, demo script, Q&A, member split, fallback). Tests: `tests/test_modules_iix.py` + `test_v5_guidelines.py` (ALL_V5_GUIDELINES_OK). **Demo config note:** leave `frontend/.env.local`'s `VITE_API_URL` unset so Vite proxies `/api` → `:8000` (a stale port there breaks all UI calls).

## Phase 9 — Academic notes
**Advantages:** genuine algorithm implementations with traces; uncertainty quantified, not asserted;
budgets derived by formula; learning loop from feedback. **Limitations:** CPTs & seed ML data are
transparent illustrative priors/synthetic (labelled in API); prices are estimates (paid APIs needed
for live fares); LangGraph/CrewAI wired as optional graph execution over the same agent functions.
**Future:** live flight/hotel APIs, pgmpy parameter learning from historical weather/delay data,
FAISS vector store, multi-city routes, collaborative filtering on real user data.
