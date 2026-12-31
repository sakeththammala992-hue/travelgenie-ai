# TravelGenie AI — Testing Evidence (Guidelines §4 "Test and improve", §5 demo inputs)

All outputs below were produced by actually running the code on 2026-12-30
(backend on `uvicorn --port 8000`, no API keys, no internet needed for these).
Re-run commands are at the bottom — numbers marked ≈ may vary slightly if feedback
rows have been added (learning retrains) or live weather is fetched.

## Automated tests (all passing)

```text
backend/tests/test_modules_iix.py   12 tests  PASS  (Modules I, II, IV, V)
backend/tests/test_ai.py             6 tests  PASS  (III, VI, VII, VIII, IX core)
backend/tests/test_v2_units.py / test_v3_units.py   PASS
python -m pytest backend/tests -q    26 passed
python backend/test_v5_guidelines.py  ALL_V5_GUIDELINES_OK   (live API against :8000)
frontend: npm run build              ✓ tsc + vite build
```

## Test cases — normal, unusual, incorrect inputs

Canonical request used below: Delhi→Jaipur, 4 days, 2 travellers, family,
interests heritage+culture, Flight preferred, mid hotel.

| # | Module | Input | Expected | Actual (verified) |
|---|---|---|---|---|
| T1 | I | `GET /api/agent/spec` | PEAS + ethics returned | ✅ P/E/A/S keys, 2 agents, 8 ethics items |
| T2 | I | plan, then `GET /api/agent/spec?trip_id=…` | performance measured from that plan | ✅ utilisation 68.1%, within_budget=true, days≤8.5h `4/4`, duplicates 0, P(success)=0.6476, CV≈0.79 |
| T3 | II | Pune→Jaipur UCS | optimal cheapest path | ✅ `Pune→Mumbai→Udaipur→Jaipur` ₹3,235, 11 nodes explored |
| T4 | II | Pune→Jaipur BFS | fewest hops, cost ignored | ✅ `Pune→Goa→Ahmedabad→Jaipur` ₹4,011 (same 3 hops, costlier — the lesson) |
| T5 | II | Pune→Jaipur DLS limit=2 | goal deeper than limit → cutoff | ✅ found=false, cutoff=true, 27 nodes |
| T6 | II | Pune→Jaipur IDS | deepens 0→1→2→3, finds goal | ✅ found at depth 3 (path via Mumbai–Ahmedabad ₹3,275: shallowest, not cheapest — IDS guarantee is fewest hops) |
| T7 | II | `Atlantis→Jaipur` (incorrect) | rejected with known cities | ✅ HTTP 400, lists 14 known cities |
| T8 | III | search/run jaipur | A\* optimal + tours shorter than naive | ✅ A\* ≈3.25 km; Hill-Climbing/Beam costs returned with traces; II-UCS on same graph also returned |
| T9 | IV-CSP | budget ₹80,000 | traveller's Flight/mid accepted, no backtrack | ✅ `{Flight, mid, balanced}` ₹51,619, backtracks=0 |
| T10 | IV-CSP | budget ₹45,000 (unusual/tight) | Flight violates C1 → backtrack → Train | ✅ `{Train, mid, balanced}` ₹44,426, backtracks=1 |
| T11 | IV-CSP | budget ₹15,000 (impossible) | UNSAT proof + relaxation | ✅ feasible=false, cheapest possible ₹31,268, shortfall ₹16,268, suggestions returned |
| T12 | IV-Minimax | budgets ₹30k/₹60k/₹80k | robust choice changes with budget; α-β = minimax value | ✅ Economy / Balanced / Premium; same_answer=true all; leaves α-β 12/12 (30k, no pruning opportunity), 9/12 (60k), **6/12 (80k)** |
| T13 | V-FC | family + heritage | derives TopRecommendation(Jaipur) | ✅ derived; trace shows R3 firing with substitution |
| T14 | V-BC | query `TopRecommendation(Jaipur)` | proof tree R3→R1/R2→facts | ✅ proved=true, `proved_by_rule: R3-top-recommendation` |
| T15 | V-BC | query `TopRecommendation(?d)` | existential binding | ✅ proved, `{?d: Jaipur, ?t: family, ?i: heritage}` |
| T16 | V-BC | query `SuitableFor(Manali, family)` (false) | proof failure, not a crash | ✅ proved=false |
| T17 | V | malformed query `TopRecommendation` (incorrect) | HTTP 400 with format hint | ✅ 400 "must look like Predicate(arg)" |
| T18 | VI | "destinations suitable for family?" | KB frame query | ✅ includes Jaipur, Goa, Udaipur… |
| T19 | VI | "hotels near Hawa Mahal" | ≤5 km haversine hotels | ✅ non-empty list with distances |
| T20 | VII | full plan | state-space found + partial order | ✅ `found=true`; order Transport→Hotel→DayPlans→AddAttraction→BudgetCheck→RiskCheck |
| T21 | VIII | good vs bad evidence | success probability monotonic | ✅ good evidence ≫ bad evidence (unit test `test_bayesian_monotonicity`) |
| T22 | IX | family/heritage request | profile predicted + CV scores | ✅ predicted profile returned; tree CV ≈0.79, kNN ≈0.85 (seed+feedback) |
| T23 | Plan | canonical request | all module analyses embedded | ✅ `uninformed_search`, `csp_analysis`, `game_analysis`, `inference_analysis`, `agent_performance` all present; 11 agent statuses completed |
| T24 | Safety (existing) | location share without consent | rejected | ✅ HTTP 400 (v3 feature, unchanged) |

## Limitations found by testing (state these honestly in the presentation)

1. **Estimates, not live fares** — hotel/transport prices are formula estimates (`is_estimated=true`); live flight/hotel APIs need paid keys (`.env.example`).
2. **Bayesian CPTs are illustrative priors**, clearly labelled; fitted CPTs need historical weather/delay data.
3. **ML seed data is synthetic** (labelled in API); real behaviour improves as user feedback accumulates (rate a trip in My Trips).
4. **City graph is a curated sample** (14 Indian cities; no Hyderabad–Jaipur direct leg assumed). Unknown cities are rejected with the known list (T7) instead of guessing.
5. **IDS finds fewest hops, not cheapest fare** (T6) — by design; UCS is the cost-optimal method.
6. **Alpha–beta pruning depends on move ordering/bounds** (T12: no pruning at ₹30k). Move ordering (Premium→Balanced→Economy) is the fix we applied and explain.

## How to re-run everything (2 minutes)

```bash
# terminal 1 — backend (offline OK)
cd travelgenie-ai/backend && pip install -r requirements.txt
python -m uvicorn app.main:app --port 8000
# terminal 2 — tests (new terminal, backend still running on 8000)
python tests/test_modules_iix.py
python tests/test_ai.py
python test_v5_guidelines.py
# terminal 3 — frontend (leave frontend/.env.local's VITE_API_URL commented so the Vite proxy to :8000 is used)
cd ../frontend && npm install && npm run dev     # http://localhost:5173 → 🎓 Modules I–IX Lab
```
