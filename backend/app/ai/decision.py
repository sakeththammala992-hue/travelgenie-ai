"""MODULE IV - Optimal Decisions in Games / making optimal decisions:
(1) a Constraint Satisfaction Problem solved by BACKTRACKING with the MRV
    heuristic + forward checking, and
(2) a two-player game tree solved by MINIMAX with ALPHA-BETA PRUNING.
"""
from ..data import hotels_for, transport_options


# ============ shared cost model (same components as BudgetAgent) ============
def _total_cost(req, dest, transport_mode, hotel_category, pace):
    opts = transport_options(req.get("origin", "Delhi"), dest)
    t = next((o for o in opts if o["mode"] == transport_mode), opts[0])
    trav, days = req.get("travellers", 2), req.get("days", 3)
    rooms = max(1, (trav + 1) // 2)
    trans = t["price_per_person_inr"] if t.get("per_vehicle") else t["price_per_person_inr"] * trav
    hotel = next((h for h in hotels_for(dest) if h["category"] == hotel_category), hotels_for(dest)[0])
    accom = hotel["price_per_night_inr"] * days * rooms
    food_mult = {"relaxed": 0.8, "balanced": 1.0, "packed": 1.2}[pace]
    food = dest["food_day"] * food_mult * days * trav
    share = {"relaxed": 0.6, "balanced": 1.0, "packed": 1.2}[pace]
    tickets = sum(a[4] for a in dest["attractions"][:6]) * share * trav
    activities = 1500 * days * trav * share
    local = 600 * days * trav
    sub = trans + accom + food + tickets + activities + local
    return int(sub * 1.08), t, hotel


# ============ (1) CSP + backtracking (MRV + forward checking) ============
def csp_solve(req, dest):
    """Variables: Transport, HotelCategory, Pace.
    Domains are pruned by constraints; search tries values preference-first."""
    budget = req.get("budget", 60000)
    distance = transport_options(req.get("origin", "Delhi"), dest)[0]["distance_km"]
    all_domains = {
        "Transport": ["Train", "Bus", "Flight", "Private Car / Cab"],
        "HotelCategory": ["budget", "mid", "premium", "luxury"],
        "Pace": ["relaxed", "balanced", "packed"],
    }
    # hard constraints that depend on a single variable -> domain pre-filtering
    if distance > 600:
        all_domains["Transport"] = [m for m in all_domains["Transport"] if m != "Bus"]  # >600km by bus = impractical duration
    if distance <= 120:
        all_domains["Transport"] = ["Bus", "Private Car / Cab", "Train"]  # no flights on very short hops in data.py either
    if budget / max(1, req.get("travellers", 2)) < 12000:
        all_domains["HotelCategory"] = [h for h in all_domains["HotelCategory"] if h in ("budget", "mid")]
    if req.get("days", 3) < 3:
        all_domains["Pace"] = [p for p in all_domains["Pace"] if p != "packed"]
    # Value ordering (heuristic): try the traveller's stated preferences FIRST,
    # then fall back. This is why a tight budget visibly BACKTRACKS (preferred
    # Flight rejected by C1 -> Train accepted) instead of trivially picking the
    # cheapest combination first.
    def _pref_first(order, preferred):
        if preferred and preferred in order:
            return [preferred] + [x for x in order if x != preferred]
        return order
    all_domains["Transport"] = _pref_first(all_domains["Transport"], req.get("preferred_transport"))
    all_domains["HotelCategory"] = _pref_first(all_domains["HotelCategory"], req.get("hotel_category"))
    all_domains["Pace"] = _pref_first(all_domains["Pace"], "balanced")

    constraints_desc = [
        f"C1 total_estimated_cost <= budget (₹{budget:,})",
        "C2 transport feasible for distance (no Bus over 600 km; no Flight under 120 km)",
        "C3 hotel tier affordable for per-person budget (luxury/premium need budget_pp >= ₹12,000)",
        "C4 pace feasible for trip length (no 'packed' under 3 days)",
    ]

    def consistent(assignment):
        """Check every constraint that is fully (or partially) determinable."""
        if "Transport" in assignment and assignment["Transport"] not in all_domains["Transport"]:
            return False
        if "HotelCategory" in assignment and assignment["HotelCategory"] not in all_domains["HotelCategory"]:
            return False
        if "Pace" in assignment and assignment["Pace"] not in all_domains["Pace"]:
            return False
        if len(assignment) == 3:  # C1 only decidable when complete -> triggers backtrack
            total, _, _ = _total_cost(req, dest, assignment["Transport"], assignment["HotelCategory"], assignment["Pace"])
            return total <= budget
        return True

    def legal_values(var, assignment):
        """Forward checking: values of `var` still consistent with `assignment`."""
        out = []
        for v in all_domains[var]:
            trial = dict(assignment); trial[var] = v
            if consistent(trial):
                out.append(v)
        return out

    trace, stats = [], {"assignments_tried": 0, "backtracks": 0}

    def select_unassigned(assignment):
        """MRV: unassigned variable with fewest legal values (ties -> fixed order)."""
        best, best_vals = None, None
        for var in ["Transport", "HotelCategory", "Pace"]:
            if var in assignment:
                continue
            vals = legal_values(var, assignment)
            if best_vals is None or len(vals) < len(best_vals):
                best, best_vals = var, vals
        return best, best_vals

    def backtrack(assignment):
        if len(assignment) == 3:
            total, t, h = _total_cost(req, dest, assignment["Transport"], assignment["HotelCategory"], assignment["Pace"])
            trace.append({"event": "SOLUTION", "assignment": dict(assignment), "total_inr": total})
            return dict(assignment), total
        var, vals = select_unassigned(assignment)
        trace.append({"event": "SELECT", "variable": var, "mrv_legal_values": vals, "depth": len(assignment)})
        for v in vals:  # domain order = preference-first value ordering
            stats["assignments_tried"] += 1
            assignment[var] = v
            trace.append({"event": "ASSIGN", "variable": var, "value": v, "partial": dict(assignment)})
            found = backtrack(assignment)
            if found:
                return found
            del assignment[var]
            stats["backtracks"] += 1
            trace.append({"event": "BACKTRACK", "variable": var, "value": v, "reason": "no consistent completion (forward checking / C1 budget)"})
        return None

    found = backtrack({})
    if found:
        assignment, total = found
        return {
            "module": "IV - Optimal Decisions: CSP solved by backtracking (MRV + forward checking)",
            "destination": dest["name"], "distance_km": distance,
            "variables": ["Transport", "HotelCategory", "Pace"],
            "domains_after_unary_filtering": all_domains,
            "constraints": constraints_desc,
            "feasible": True, "solution": assignment, "total_estimated_inr": total,
            "budget_inr": budget, "within_budget": total <= budget,
            **stats, "trace": trace[:60],
            "note": "First solution found in preference-first value order (the traveller's preferred transport/hotel are tried first, exactly as the Coordinator selected them). Backtracks prove which combinations were tried and rejected - run with a tight budget to see backtracking, or a tiny budget to see UNSAT.",
        }
    # UNSAT: cheapest possible assignment (brute force over the filtered
    # domains) gives a concrete relaxation number.
    import itertools as _it
    cheapest = min(_total_cost(req, dest, t, h, p)[0]
                   for t, h, p in _it.product(all_domains["Transport"], all_domains["HotelCategory"], all_domains["Pace"]))
    return {
        "module": "IV - Optimal Decisions: CSP solved by backtracking (MRV + forward checking)",
        "destination": dest["name"], "distance_km": distance,
        "variables": ["Transport", "HotelCategory", "Pace"],
        "domains_after_unary_filtering": all_domains,
        "constraints": constraints_desc,
        "feasible": False, "solution": None,
        "cheapest_possible_inr": cheapest, "budget_inr": budget,
        "shortfall_inr": cheapest - budget, **stats, "trace": trace[:60],
        "relaxations": [
            f"Raise budget to at least ₹{cheapest:,} (shortfall ₹{cheapest - budget:,}) for the cheapest feasible combination to satisfy C1,",
            "Reduce days or travellers (hotel/food/activities scale with both),",
            "Or accept a different destination - the Destination Agent ranking already shows cheaper alternatives.",
        ],
        "note": "UNSAT is a proof: backtracking exhausted every domain combination consistent with C2-C4 and C1 failed for all of them.",
    }


# ============ (2) Game tree: MINIMAX + ALPHA-BETA PRUNING ============
def _scenario_multiplier(scenario):
    return {"NormalPrices": 1.00, "FuelSurge": 1.25, "HotelSurge": 1.30, "RainDisruption": 1.05}[scenario]


def minimax_plan_choice(req, dest):
    """MAX (traveller) picks Economy/Balanced/Premium; MIN (hostile Nature)
    then picks the worst scenario. Payoff = traveller satisfaction 0..100.
    Minimax finds the robust (worst-case-optimal) plan; alpha-beta pruning
    returns the SAME value while visiting fewer leaf nodes (trace proves it).
    """
    budget = req.get("budget", 60000)
    plans = {
        "Economy": ("Train", "budget", "relaxed", 55),
        "Balanced": (None, req.get("hotel_category") or "mid", "balanced", 75),
        "Premium": ("Flight", "premium", "packed", 92),
    }
    scenarios = ["NormalPrices", "FuelSurge", "HotelSurge", "RainDisruption"]

    def payoff(plan, scenario):
        mode, hotel_cat, pace, base_quality = plans[plan]
        opts = transport_options(req.get("origin", "Delhi"), dest)
        mode = mode or req.get("preferred_transport") or opts[0]["mode"]
        total, _, _ = _total_cost(req, dest, mode, hotel_cat, pace)
        total = int(total * _scenario_multiplier(scenario))
        effective = base_quality - (12 if scenario == "RainDisruption" and pace == "packed" else 0)
        # Over budget: satisfaction scales down in proportion to the overrun
        # (paying 2x budget cannot still feel like a 92/100 trip).
        score = effective * (budget / total) if total > budget else effective
        return round(max(0, min(100, score)), 1), total

    leaves = {p: {s: payoff(p, s) for s in scenarios} for p in plans}

    # --- plain minimax (visits every leaf) ---
    counter_full = {"leaves": 0}
    def minimax(plan):
        counter_full["leaves"] += len(scenarios)
        return min(leaves[plan][s][0] for s in scenarios)

    full_values = {p: minimax(p) for p in plans}
    minimax_choice = max(full_values, key=full_values.get)

    # --- alpha-beta with MOVE ORDERING: evaluate plans by descending base
    # quality (Premium, Balanced, Economy) so a strong alpha bound is found
    # early and weak branches get pruned - textbook practice, and exactly
    # what makes alpha-beta faster than plain minimax here. ---
    trace, counter_ab = [], {"leaves": 0, "pruned": []}
    alpha, best_plan, best_value = -10**9, None, None
    for plan in ["Premium", "Balanced", "Economy"]:
        node_min = 10**9
        worst_scenario = None
        for s in scenarios:
            counter_ab["leaves"] += 1
            val, total = leaves[plan][s]
            trace.append({"node": f"{plan}/{s}", "payoff": val, "total_inr": total, "alpha": alpha, "beta": node_min if node_min < 10**9 else None})
            if val < node_min:
                node_min, worst_scenario = val, s
            if node_min <= alpha:  # beta cut-off: MIN already <= alpha, MAX will never pick this branch
                skipped = [x for x in scenarios if scenarios.index(x) > scenarios.index(s)]
                if skipped:
                    counter_ab["pruned"].append({"under_plan": plan, "skipped_scenarios": skipped, "reason": f"min-so-far {node_min} <= alpha {alpha}: remaining leaves cannot change the MAX choice"})
                    trace.append({"node": f"{plan}/<pruned>", "skipped": skipped})
                break
        trace.append({"node": plan, "minimax_value": node_min, "worst_scenario": worst_scenario})
        if node_min > alpha:
            alpha, best_plan, best_value = node_min, plan, node_min

    return {
        "module": "IV - Optimal Decisions in Games (Minimax + Alpha-Beta Pruning)",
        "game": "MAX = traveller chooses Economy/Balanced/Premium plan; MIN = hostile Nature chooses the worst of NormalPrices/FuelSurge(+25%)/HotelSurge(+30%)/RainDisruption. Payoff = satisfaction 0-100 (plan quality, scaled down proportionally when the scenario total exceeds budget; packed plans lose 12 more under RainDisruption).",
        "destination": dest["name"], "budget_inr": budget,
        "payoff_table": {p: {s: {"payoff": v[0], "total_inr": v[1]} for s, v in d.items()} for p, d in leaves.items()},
        "minimax_values_worst_case": full_values,
        "robust_choice_minimax": minimax_choice,
        "robust_choice_alpha_beta": best_plan,
        "alpha_beta_value": best_value,
        "same_answer": minimax_choice == best_plan and abs(full_values[minimax_choice] - best_value) < 1e-9,
        "leaves_evaluated_minimax": counter_full["leaves"],
        "leaves_evaluated_alpha_beta": counter_ab["leaves"],
        "pruned_branches": counter_ab["pruned"],
        "trace": trace,
        "note": "Minimax optimises the WORST case (robust choice); the Bayesian model (Module VIII) optimises the EXPECTED case. Alpha-beta is run with move ordering (Premium, Balanced, Economy - descending base quality) so a strong alpha bound is found early; it returns the identical value visiting fewer leaves - compare the counters and pruned_branches. With a very small budget both methods pick Economy; with a comfortable budget Premium/Balanced can win despite surges.",
    }
