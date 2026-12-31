# TravelGenie AI — Presentation Script, Demo Flow & Q&A

For guidelines §6 (structure), §7 (every member participates), §10 (likely questions).
Fill in names/roles in the table at the end; **every member must be able to explain
the whole system**, so rehearse each other's sections too.

## Slide outline (12 slides — short points only, demo carries the detail)

1. **Title** — TravelGenie AI: an intelligent travel-planning agent. Team names.
2. **Problem** — Planning a trip = destination + transport + hotel + days + budget + weather risk, all at once. Generic chatbots answer; they don't optimise, prove feasibility, or explain. Users: families, friend groups, budget travellers.
3. **Objective & solution** — One agent (PEAS, Module I) that perceives a request, searches, reasons, plans, quantifies risk and learns — then presents an *editable* plan. No auto-booking.
4. **Agent design (PEAS)** — Goal / Environment (partially observable, stochastic, sequential, multi-agent) / Sensors (form, NL text, memory, feedback, live weather/OSM) / Actuators (itinerary, plans, alerts, PDF/ICS/share) / Performance measures (budget %, feasible days, CV accuracy…). Ethics: estimates labelled, consent for location, no fabricated visa info.
5. **Architecture diagram** — React UI → FastAPI Coordinator → specialist agents (Destination, Transport, Hotel, Itinerary, Budget, Risk, Learning + Weather/Food/Safety) → KB (frames) + JSON/Mongo store. *(Draw this; it's also in `docs/ARCHITECTURE.md`.)*
6. **Modules I–IX mapping** — the table in `docs/MODULE-I-IX-MAPPING.md`. One line per module: concept → where it runs → why.
7. **Implementation highlights** — Python/FastAPI + React; deterministic algorithms with traces (no black box); optional LLM only narrates retrieved facts; prices are labelled estimates.
8. **LIVE DEMO (Modules Lab, I→IX)** — script below (~4 minutes).
9. **Testing & results** — T3/T9–T15 highlights: UCS beats BFS on cost; CSP backtracks at ₹45k, proves UNSAT at ₹15k; proof tree; 26 unit tests pass.
10. **Limitations (honest)** — estimates not live fares; CPTs are priors; ML seed is synthetic; city graph is a sample. *(Guidelines reward this honesty.)*
11. **Conclusion & future work** — live fare APIs, fitted CPTs, FAISS vectors, multi-city routes.
12. **Q&A** — answers below.

## LIVE DEMO SCRIPT (🎓 Modules I–IX Lab page — click in this order)

Setup before class: backend `:8000` + frontend `:5173` running, Modules Lab open, Planner tab ready. Internet optional (weather/live calls degrade gracefully).

1. **Module I (30s):** “Show Agent Design” → point at goal, environment properties, performance measures, ethics line. *Say:* “Performance is measured from the finished plan — watch for it in the Planner at the end.”
2. **Module II (45s):** Pune→Jaipur pre-selected → “Run II”. *Say:* “BFS found 3 hops via Goa–Ahmedabad for ₹4,011. UCS explored a bit more and **proved** Pune→Mumbai→Udaipur→Jaipur is cheapest at ₹3,235. DLS with limit 2 fails — cutoff — IDS deepens and finds depth 3. Fewest hops ≠ cheapest.”
3. **Module III (30s):** “Run III”. *Say:* “Inside Jaipur we have a heuristic — straight-line distance — so A\* (g+h) beats plain UCS on expansions; hill-climbing/beam order the whole tour.”
4. **Module IV (60s) — the showpiece:** Run ₹80,000 → “Flight+mid+balanced fits, ₹51,619, zero backtracks.” Click **₹45,000** → “Flight breaks the budget constraint, the solver **backtracks** and Flight→Train, same mid hotel.” Click **₹15,000** → “No combination works — UNSAT is a *proof*: cheapest possible is ₹31,268, shortfall ₹16,268.” Then point at minimax: “Worst-case robust choice changes with budget — Economy at 30k, Balanced at 60k, Premium at 80k — and alpha-beta evaluates 6 leaves instead of 12 for the same answer.”
5. **Module V (45s):** Query `TopRecommendation(?d)` → Run. *Say:* “Forward chaining derived all recommendations; backward chaining just proved Jaipur: R3 needs Recommended + InterestMatch; R1/R2 reduce to KB facts — open the JSON trace to see the tree. Try the false query `SuitableFor(Manali, family)` — it correctly fails.”
6. **Modules VI–IX (60s):** Ask KB “family travel?”; run VII (full plan — show state-space `found` + partial order); VIII toggle one evidence box and re-run (watch P(success) move); IX show predicted profile + CV accuracy.
7. **Close the loop (Planner, 30s):** Generate the canonical plan (Delhi→Jaipur, 4d, ₹80k). Scroll to the **🎓 Modules I–IX card**: budget 68.1% ✓, days 4/4 within 8.5h, UCS route, CSP feasible, inference top recommendations. *Say:* “Module I measures score the whole pipeline — live, from this plan.”

**Fallback plan (guidelines §5):** if the laptop/network fails — (a) `python backend/test_v5_guidelines.py` prints the same key outputs in a terminal; (b) a screen recording of this exact flow as backup only (live demo still attempted first); (c) the JSON traces in `docs/TESTING.md` T1–T24.

## Q&A — model answers (guidelines §10)

- **Problem & beneficiaries?** Joint trip planning is combinatorial + uncertain; families/groups/budget travellers benefit from a feasible, explained plan instead of juggling tabs and guesswork.
- **Why AI? Where is the agent?** The Coordinator agent (Module I PEAS in `agent_spec.py`) perceives, models (KB), searches/plans ahead, trades off utilities, learns from feedback — not a form-to-template mapping: the same input at ₹80k/₹45k/₹15k produces three provably different decisions (accept/backtrack/UNSAT).
- **Agent's inputs/environment/actions/goals/measures?** See `GET /api/agent/spec`. Measures are computed per plan (`agent_performance`).
- **Where is each module visible?** Modules Lab cards I–IX + `docs/MODULE-I-IX-MAPPING.md` table (file + endpoint + demo input per module).
- **Why these algorithms vs alternatives?** UCS because cost-optimality is provable and no honest city heuristic exists; A\* inside cities because straight-line distance *is* admissible there. CSP because feasibility is a constraint proof; minimax (worst-case) vs Bayesian (expected-case) are deliberately complementary. Decision tree because its rules are inspectable to the user; kNN/Q-learning show instance-based and RL views of the same learning element.
- **How does input become output?** Request → KB facts → inference derivations → search (routes/tours) → CSP/minimax decision → planner sequence → Bayesian risk → learning profile → editable itinerary + measures. (Walk the architecture slide.)
- **Unexpected/incomplete input?** Unknown city → 400 with known list; malformed logic query → 400 with format hint; impossible budget → UNSAT + ₹ shortfall + relaxations; false logic goal → proved=false (T7, T11, T16–T17).
- **Limitations / ethics / future?** Estimates vs live fares; illustrative CPT priors; synthetic ML seed; sampled city graph. Ethics: labelled estimates, consent-gated location, no fabricated visa rules, human-edited plans, CO₂ shown. Future: paid live-fare APIs, CPT fitting from history, FAISS, multi-city.
- **Each member's contribution?** Fill the table below honestly; every member then answers one question about a *different* member's part (rehearse cross-questions).

## Member speaking split (fill in — everyone speaks, everyone can demo)

| Member | Slides | Demo section they drive | Backup questions they must answer |
|---|---|---|---|
| Name 1 | Problem + Agent (I) | Module I + Planner close | PEAS, performance measures, ethics |
| Name 2 | Architecture + II/III | Module II + III | UCS optimality proof idea, A\* admissibility, DLS cutoff |
| Name 3 | IV/V/VI | Module IV + V | MRV/backtracking trace, α–β pruning, unification, proof tree |
| Name 4 | VII/VIII/IX + Testing | VII–IX run | HTN/partial-order, CPT assumptions, CV accuracy, UNSAT |

## Day-of checklist (guidelines §5/§11)

- [ ] Backend + frontend start offline (`pip install -r requirements.txt`, `npm install` done at home); test with Wi-Fi OFF once.
- [ ] Modules Lab open; demo budgets/queries exactly as scripted; Planner pre-filled Delhi→Jaipur ₹80,000.
- [ ] Backup copy of the folder + this script printed; terminal fallback tested (`test_v5_guidelines.py`).
- [ ] Projector/HDMI + power checked 10 min early; proper attire; every member has spoken at least one slide in rehearsal.
