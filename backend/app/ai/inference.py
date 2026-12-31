"""MODULE V - Inferences: propositional / first-order logic, unification,
forward chaining and backward chaining (with proof traces).

A fact is a grounded predicate, e.g. ("SuitableFor", ("Jaipur", "family")).
A rule premise/conclusion is a pattern whose arguments may be variables
("^?-prefixed", e.g. "?d"). Numeric thresholds (distance, budget) are
asserted as symbolic facts by `facts_from_request` so the logic engine
itself stays pure first-order logic - that separation is deliberate and
explainable: the KB (Module VI) supplies facts, Module V reasons over them.

Forward chaining starts from facts and derives everything derivable
(data-driven). Backward chaining starts from a goal and proves it by
regression to facts (goal-driven) - both are run and shown side by side.
"""
from ..data import DESTINATIONS


# ---- Representation helpers ----
def fmt(fact):
    pred, args = fact
    return f"{pred}({', '.join(args)})"


def is_var(x):
    return x.startswith("?")


def unify(pattern, fact, subst=None):
    """Standard first-order unification. pattern may contain ?variables;
    fact is ground. Returns an extended substitution dict, or None."""
    subst = dict(subst or {})
    p_pred, p_args = pattern
    f_pred, f_args = fact
    if p_pred != f_pred or len(p_args) != len(f_args):
        return None
    for p, f in zip(p_args, f_args):
        if is_var(p):
            if p in subst:
                if subst[p] != f:
                    return None
            else:
                subst[p] = f
        elif p != f:
            return None
    return subst


def apply_subst(pattern, subst):
    pred, args = pattern
    return (pred, tuple(subst.get(a, a) for a in args))


def _match_all(patterns, facts, subst):
    """All substitutions extending `subst` that make every pattern match a fact."""
    if not patterns:
        yield dict(subst)
        return
    first, rest = patterns[0], patterns[1:]
    for fact in facts:
        s2 = unify(first, fact, subst)
        if s2 is not None:
            yield from _match_all(rest, facts, s2)


# ---- Domain rules (travel) ----
# (name, premises, conclusion, plain-English justification)
RULES = [
    ("R1-suitable",
     [("TravellerType", ("?t",)), ("SuitableFor", ("?d", "?t"))],
     ("Recommended", ("?d",)),
     "If the traveller type is ?t and destination ?d is stored in the KB as suitable for ?t, recommend ?d."),
    ("R2-interest-match",
     [("Interest", ("?i",)), ("Category", ("?d", "?i"))],
     ("InterestMatch", ("?d",)),
     "If the traveller is interested in ?i and ?d has category ?i (e.g. heritage), it matches their interest."),
    ("R3-top-recommendation",
     [("Recommended", ("?d",)), ("InterestMatch", ("?d",))],
     ("TopRecommendation", ("?d",)),
     "A destination that is both suitable for this traveller type AND matches a stated interest is a top recommendation."),
    ("R4-prefer-rail-or-air",
     [("LongDistance", ("?d",))],
     ("PreferFlightOrTrain", ("?d",)),
     "Long-distance trips are impractical by bus (duration), so prefer Flight/Train - the KB asserts LongDistance from the distance threshold."),
    ("R5-budget-caution",
     [("OverBudget", ("?p",))],
     ("UseEconomyLevers", ("?p",)),
     "If a plan exceeds the stated budget, apply economy levers (budget hotel, train, fewer paid activities)."),
    ("R6-indoor-swap",
     [("HighDelayRisk", ()), ("WeatherPoor", ())],
     ("SwapIndoorFirst", ()),
     "If delay risk and weather outlook are both poor, reorder days indoor-first (museums/food) - links Module VIII evidence into logic."),
    ("R7-in-season-boost",
     [("InSeason", ("?d",)), ("Recommended", ("?d",))],
     ("SeasonReady", ("?d",)),
     "A recommended destination that is also in-season for the travel month is SeasonReady (no weather/season penalty expected)."),
]


def facts_from_request(req, dest=None, result=None):
    """Ground facts: KB facts (all destinations) + request facts + threshold facts."""
    facts = []
    for d in DESTINATIONS:
        for s in d["suitable_for"]:
            facts.append(("SuitableFor", (d["name"], s)))
        for c in d["categories"]:
            facts.append(("Category", (d["name"], c)))
    facts.append(("TravellerType", (req.get("traveller_type") or "family",)))
    for i in req.get("interests") or []:
        facts.append(("Interest", (str(i).lower(),)))
    if dest:
        from ..data import ORIGINS, haversine
        origin = ORIGINS.get(req.get("origin", "Delhi"), ORIGINS["Delhi"])
        dist = haversine(origin, (dest["lat"], dest["lng"]))
        if dist > 600:
            facts.append(("LongDistance", (dest["name"],)))
        month = req.get("_month")
        if month and month in dest.get("best_months", []):
            facts.append(("InSeason", (dest["name"],)))
        if result:
            bal = ((result.get("budget_plans") or {}).get("plans") or {}).get("Balanced Travel Plan") or {}
            if bal.get("total_inr") and req.get("budget") and bal["total_inr"] > req["budget"]:
                facts.append(("OverBudget", ("Balanced",)))
            risk = result.get("risk_analysis") or {}
            if (risk.get("delay_risk") or 0) > 0.35:
                facts.append(("HighDelayRisk", ()))
            if risk.get("exact_posterior", {}).get("WeatherGood", 1) < 0.5:
                facts.append(("WeatherPoor", ()))
    # de-duplicate, keep order
    seen, out = set(), []
    for f in facts:
        if f not in seen:
            seen.add(f); out.append(f)
    return out


# ---- Forward chaining ----
def forward_chain(facts, rules=RULES, max_rounds=20):
    known = list(facts)
    known_set = set(known)
    trace = []
    for _ in range(max_rounds):
        added_any = False
        for name, premises, conclusion, why in rules:
            for subst in _match_all(premises, known, {}):
                derived = apply_subst(conclusion, subst)
                if derived not in known_set:
                    known_set.add(derived); known.append(derived); added_any = True
                    trace.append({
                        "rule": name, "why": why,
                        "premises_used": [fmt(apply_subst(p, subst)) for p in premises],
                        "derived_fact": fmt(derived),
                        "substitution": subst,
                    })
        if not added_any:
            break
    return {"derived_facts": [fmt(f) for f in known if f not in set(facts)],
            "all_facts_count": len(known), "trace": trace, "rounds": "until fixpoint (no rule fires)"}


# ---- Backward chaining ----
def _prove(goal, facts, rules, depth=0, max_depth=6):
    """Returns (proved, proof_node). Goal may contain ?variables (existential:
    the first substitution found is reported)."""
    if depth > max_depth:
        return False, {"goal": fmt(goal), "result": "depth-limit exceeded"}
    # 1) direct fact?
    for fact in facts:
        subst = unify(goal, fact, {})
        if subst is not None:
            return True, {"goal": fmt(goal), "proved_by": f"FACT {fmt(fact)}",
                          "substitution": subst, "result": "PROVED"}
    # 2) a rule whose conclusion unifies?
    for name, premises, conclusion, why in rules:
        subst = unify(conclusion, goal, {})
        if subst is None:
            continue
        # drop identity bindings (?d -> ?d from an existential goal) so premise
        # proofs can bind the variable to a real constant
        subst = {k: v for k, v in subst.items() if k != v}
        # protect against trivial self-recursion (e.g. Recommended via R1 needs SuitableFor, fine)
        sub_proofs, ok = [], True
        for prem in premises:
            p_goal = apply_subst(prem, subst)
            p_ok, p_proof = _prove(p_goal, facts, rules, depth + 1, max_depth)
            sub_proofs.append(p_proof)
            if not p_ok:
                ok = False; break
            # carry existential bindings back (narrow ?t/?d)
            for k, v in (p_proof.get("substitution") or {}).items():
                subst.setdefault(k, v)
        if ok:
            return True, {"goal": fmt(apply_subst(goal, subst)), "proved_by_rule": name,
                          "why": why, "substitution": subst, "premise_proofs": sub_proofs, "result": "PROVED"}
    return False, {"goal": fmt(goal), "result": "FAILED - no fact or rule chain proves this goal"}


def backward_chain(goal_str, facts, rules=RULES):
    pred, args = parse_predicate(goal_str)
    proved, proof = _prove((pred, tuple(args)), facts, rules)
    return {"query": goal_str, "proved": proved, "proof_tree": proof}


def parse_predicate(s):
    """'TopRecommendation(Jaipur)' or 'TopRecommendation(?d)' -> (pred, [args])"""
    s = (s or "").strip()
    if "(" not in s or not s.endswith(")"):
        raise ValueError(f"Query must look like Predicate(arg), e.g. TopRecommendation(?d) - got: {s!r}")
    pred = s[: s.index("(")].strip()
    inner = s[s.index("(") + 1: -1].strip()
    args = [a.strip() for a in inner.split(",")] if inner else []
    return pred, args


def analyse_inference(req, dest=None, result=None, query="TopRecommendation(?d)"):
    """Full Module-V report for one request: facts + forward trace + backward proof."""
    facts = facts_from_request(req, dest, result)
    fc = forward_chain(facts)
    # Backward chaining runs on the BASE facts only, so the proof tree really
    # expands rules (R3 -> R1/R2 -> facts) instead of citing a forward-derived fact.
    bc = backward_chain(query, facts)
    recommended = sorted({f.split("(", 1)[1][:-1] for f in fc["derived_facts"] if f.startswith("Recommended(")})
    top = sorted({f.split("(", 1)[1][:-1] for f in fc["derived_facts"] if f.startswith("TopRecommendation(")})
    return {
        "module": "V - Inference (FOL facts, unification, forward + backward chaining)",
        "chosen_destination": dest["name"] if dest else None,
        "input_fact_count": len(facts),
        "input_facts_sample": [fmt(f) for f in facts[:14]],
        "rules": [{"name": n, "if": [fmt(p) for p in pre], "then": fmt(c)} for n, pre, c, _ in RULES],
        "forward_chaining": fc,
        "backward_chaining": bc,
        "recommended_destinations": recommended,
        "top_recommendations": top,
        "note": "Forward chaining is data-driven (derive everything); backward chaining is goal-driven (prove one query, showing the proof tree). Numeric thresholds are asserted as symbolic facts (LongDistance/InSeason/OverBudget) so unification stays pure logic.",
    }
