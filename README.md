# TravelGenie AI — Multi-Agent Intelligent Travel Planning & Budget Optimization

A full-stack platform where **7 specialised agents** (Coordinator, Destination, Transportation, Hotel,
Itinerary, Budget, Risk) + a Learning Agent collaborate to plan a trip end-to-end, implementing
Fundamentals of AI **Modules III, VI, VII, VIII, IX as working code** (AI Lab page demos each live).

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
| **III Informed Search** | A* (f=g+h), Greedy Best-First, Hill-Climbing (swap improvement), Beam Search (width 3) over haversine attraction graph; traces with g/h/f exposed | `backend/app/ai/search_algorithms.py`, `POST /api/search/run`, AI Lab |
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
`POST /api/chat` (RAG+KB) · `POST /api/trips/{id}/feedback` · `GET /api/reports/{id}` · `GET /api/reports/{id}/pdf`

## Phase 7 — Testing (verified)
```bash
cd backend && python tests/test_ai.py     # 6 unit tests: haversine, A*/hill/beam, Bayesian monotonicity, KB, planner+entropy
python test_e2e.py                        # needs server on 8027: plan→search→KB→Bayesian→ML→chat→stats→PDF→auth→feedback (ALL_OK)
cd frontend && npm run build              # tsc + vite build (verified)
```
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

## Phase 9 — Academic notes
**Advantages:** genuine algorithm implementations with traces; uncertainty quantified, not asserted;
budgets derived by formula; learning loop from feedback. **Limitations:** CPTs & seed ML data are
transparent illustrative priors/synthetic (labelled in API); prices are estimates (paid APIs needed
for live fares); LangGraph/CrewAI wired as optional graph execution over the same agent functions.
**Future:** live flight/hotel APIs, pgmpy parameter learning from historical weather/delay data,
FAISS vector store, multi-city routes, collaborative filtering on real user data.
