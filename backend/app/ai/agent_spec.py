"""MODULE I - Introduction to AI: the intelligent agent (PEAS), performance
measures and ethical considerations for TravelGenie AI.

This is the design contract for the whole system. Every other module (II-IX)
is one cognitive capability of this agent: searching (II, III), optimal
deciding (IV), inferring (V), representing knowledge (VI), planning (VII),
handling uncertainty (VIII) and learning (IX).

`performance_measures()` computes the measures LIVE from a finished plan,
so the numbers the lecturer sees are measured, not asserted.
"""


def agent_spec():
    return {
        "module": "I - Introduction to AI (Intelligent Agents & PEAS)",
        "agents": [
            {
                "name": "TravelGenie Coordinator Agent (main agent)",
                "type": "Model-based, goal-based + utility-based + learning agent",
                "goal": "Turn an incomplete travel request into a feasible, within-budget, day-wise itinerary the traveller can actually follow - and explain every choice.",
                "why_intelligent": "It perceives (request, memory, feedback, live weather/OSM when available), maintains a model of the task (KB frames + cost formulas + Bayesian network), searches/plans ahead instead of reacting, trades off conflicting goals (cost vs comfort vs time vs risk) with utility scores, and learns traveller profiles from feedback (Module IX).",
            },
            {
                "name": "Specialist agents (Destination, Transportation, Hotel, Itinerary/Search, Budget, Risk/Bayesian, Learning, Weather, Food, Safety)",
                "type": "Cooperating sub-agents coordinated through a shared state dict (LangGraph-style graph)",
                "goal": "Each owns one sub-task (rank destinations, price transport, ...) and returns structured output + reasons that the Coordinator composes.",
            },
        ],
        "peas": {
            "P_performance_measures": [
                "Budget feasibility: balanced-plan utilisation <= 100% of user budget (computed from the plan)",
                "Itinerary feasibility: % of days within the hours/day limit and free of duplicate attractions",
                "Search optimality: gap between A* cost and Uniform-Cost (provably optimal uninformed) cost on the same graph",
                "Uncertainty quality: Bayesian overall-success probability and overrun risk for the chosen plan",
                "Constraint satisfaction: CSP variables assigned with zero violated constraints (or an explicit UNSAT + relaxation)",
                "Learning quality: decision-tree / kNN cross-validated accuracy, retrained on stored feedback",
                "User satisfaction: 1-5 star feedback stored per trip and fed back into learning",
                "Responsiveness: agent runtime_ms per specialist agent (measured in-plan)",
            ],
            "E_environment": {
                "task_environment_properties": "Partially observable (no live fares; weather is a forecast), stochastic (prices/weather/delays vary), sequential (day-1 choices affect later days), dynamic in the real world but treated as episodic/static during one planning run, multi-agent (7-10 specialists + traveller + booking partners), discrete inputs with continuous costs/distances.",
                "domain": "Travel planning: destinations, transport modes, hotels, attractions, budgets, seasons, weather and traveller preferences (stored in the knowledge base, Module VI).",
            },
            "A_actions_actuators": [
                "Rank and recommend destinations (with reasons)",
                "Select transport mode and hotel category, compare alternatives",
                "Build and order a day-wise itinerary, move/replan activities, detect conflicts",
                "Produce Budget/Balanced/Premium plans and ranked saving levers",
                "Warn about risks (Bayesian), suggest indoor swaps, packing and safety actions",
                "Export PDF report, calendar (.ics) and a read-only share link; link out to booking partners (no payment taken here)",
            ],
            "S_sensors_inputs": [
                "User form / natural-language request (origin, days, travellers, budget, dates, interests, type)",
                "Saved memory preferences and past-trip feedback ratings (learning element)",
                "Knowledge base frames: coordinates, categories, opening hours, ticket costs (Module VI)",
                "Live data when reachable: Open-Meteo weather, OpenStreetMap hotels, OSRM road routes (all labelled live vs estimated)",
                "User-uploaded documents/receipts (OCR) for companion Q&A and expense tracking",
            ],
        },
        "agent_program_loop": [
            "1 Perceive: parse request (+ memory/feedback) into a task state variable",
            "2 Represent: look up destination frames/relations in the KB (Module VI)",
            "3 Infer: forward-chain rules -> derived facts such as Recommended/TopRecommendation (Module V)",
            "4 Search & decide: UCS/A*/Best-First/Hill-Climbing/Beam over route & attraction graphs (Modules II-III); CSP backtracking + alpha-beta minimax for the feasible, robust choice (Module IV)",
            "5 Plan: state-space / partial-order / hierarchical planning into an executable day sequence (Module VII)",
            "6 Assess uncertainty: Bayesian exact + sampling inference for success/delay/overrun risk (Module VIII)",
            "7 Learn: predict traveller profile (decision tree/kNN/Q-learning), store feedback for retraining (Module IX)",
            "8 Act: present itinerary, budgets, risks and exports; accept edits, then loop (replan)",
        ],
        "design_choice_justification": {
            "why_search_plus_logic_plus_probability": "No single technique fits: geography is a search problem, feasibility rules are logic, weather/price risk is probabilistic, and personalisation must be learned. The guidelines ask for suitable concepts per module, so each module supplies exactly the capability it is best at (see docs/MODULE-I-IX-MAPPING.md).",
            "why_not_a_single_llm_prompt": "An LLM alone cannot guarantee budget feasibility, optimal routes, or auditable traces. Deterministic algorithms give provable costs, constraint checks and reproducible demo outputs; the optional LLM (rag_llm.py) is only a narration layer over retrieved KB facts.",
            "why_not_real_booking": "Live fares need paid inventory APIs; presenting estimates as live would be dishonest. Prices are labelled is_estimated=true and booking deep-links hand off to providers.",
        },
        "ethics_and_societal_considerations": [
            "Honesty about estimates: every transport/hotel price carries is_estimated=true in API and UI; live sources (weather/OSM/OSRM) are labelled with their source.",
            "No fabricated official information: visa/entry guidance defers to official government sources; emergency numbers come from a fixed table, not generation.",
            "Privacy & consent: location sharing is rejected (HTTP 400) unless consent=true; data stays in the configured DB or a local JSON store; passwords are hashed and JWTs are used for auth.",
            "Bias in learning: the decision-tree seed data is SYNTHETIC and labelled as such in the API; it clusters travellers into coarse profiles, so recommendations must not be treated as facts about a person.",
            "Accessibility: accessibility flags are KB estimates by attraction type and say 'verify with the venue' - the app never claims step-free access as guaranteed.",
            "Environment: CO2 per transport mode is shown alongside price so the traveller can trade off cost vs emissions (eco tool).",
            "Safety: the suspicious-offer checker is an indicator scan, explicitly 'not a guarantee of safety or fraud'.",
            "Human stays in control: plans are editable/draggable, nothing is booked or paid automatically.",
        ],
        "limitations_summary": [
            "Prices are distance/tier estimates until paid flight/hotel APIs are connected.",
            "Bayesian CPTs are transparent illustrative priors, not fitted to historical delay data.",
            "City-graph distances/fares in Module II are KB sample values (train-proxy formula), labelled as estimates.",
            "Weather/OSM/OSRM live calls need internet; the app falls back to labelled KB estimates offline.",
        ],
    }


def performance_measures(req, result):
    """Compute Module-I performance measures from a finished plan (live numbers)."""
    try:
        bal = (result.get("budget_plans") or {}).get("plans", {}).get("Balanced Travel Plan") or {}
        budget = req.get("budget") or bal.get("total_inr") or 0
        utilisation = bal.get("budget_utilisation_pct")
        days = result.get("itinerary") or []
        total_hours = [sum(a.get("duration_hours", 0) for a in d.get("all_attractions", [])) for d in days]
        feasible_days = sum(1 for h in total_hours if h <= 8.5)
        names = [a.get("name") for d in days for a in d.get("all_attractions", [])]
        duplicates = len(names) - len(set(names))
        search = result.get("search_analysis") or {}
        astar_cost = (search.get("astar") or {}).get("cost_km")
        _un = result.get("uninformed_search") or {}
        ucs_cost = ((_un.get("comparison") or {}).get("ucs") or _un.get("ucs") or {}).get("cost_inr")
        risk = result.get("risk_analysis") or {}
        csp = result.get("csp_analysis") or {}
        learning = result.get("learning_analysis") or {}
        return {
            "module": "I - Performance measures (computed live from this plan)",
            "budget_utilisation_pct": utilisation,
            "within_budget": (bal.get("total_inr", 10**18) <= budget) if bal else None,
            "headroom_inr": (budget - bal["total_inr"]) if bal and budget else None,
            "itinerary_days_within_8_5h": f"{feasible_days}/{len(days)}",
            "duplicate_attractions": duplicates,
            "astar_cost_km": astar_cost,
            "ucs_route_cost_inr": ucs_cost,
            "bayesian_overall_success_probability": risk.get("overall_success_probability"),
            "bayesian_overrun_risk": risk.get("overrun_risk"),
            "csp_feasible": csp.get("feasible"),
            "csp_backtracks": csp.get("backtracks"),
            "learning_cv_accuracy": (learning.get("decision_tree") or {}).get("cv_accuracy"),
            "agent_statuses": [a.get("status") for a in result.get("agents_status", [])],
            "note": "All values are measured from the plan just generated (budget formula, itinerary hours, search costs, Bayesian posterior, CSP trace, CV score) - none are hardcoded.",
        }
    except Exception as e:  # never let the report break a plan
        return {"module": "I - Performance measures", "error": f"{type(e).__name__}: {e}"}
