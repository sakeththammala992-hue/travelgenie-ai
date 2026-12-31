"""Unit tests for the 2026-guideline modules I, II, IV, V.
Run: python -m pytest tests -q  OR  python tests/test_modules_iix.py"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.data import DESTINATIONS
from app.ai.agent_spec import agent_spec, performance_measures
from app.ai.uninformed_search import uniform_cost_search, breadth_first_search, depth_limited_search, iterative_deepening_search, CITY_GRAPH
from app.ai.decision import csp_solve, minimax_plan_choice
from app.ai.inference import unify, forward_chain, backward_chain, facts_from_request, analyse_inference

JAIPUR = [d for d in DESTINATIONS if d["id"] == "jaipur"][0]
REQ = dict(origin="Delhi", days=4, travellers=2, budget=80000, traveller_type="family",
           interests=["heritage", "culture"], hotel_category="mid", preferred_transport="Flight", _month=12)


# ---------------- Module I ----------------
def test_agent_spec_peas():
    s = agent_spec()
    assert set(s["peas"].keys()) == {"P_performance_measures", "E_environment", "A_actions_actuators", "S_sensors_inputs"}
    assert s["agents"][0]["goal"] and s["ethics_and_societal_considerations"]
    assert s["peas"]["S_sensors_inputs"] and "request" in str(s["peas"]["S_sensors_inputs"]).lower()


def test_performance_measures_live():
    result = {"budget_plans": {"plans": {"Balanced Travel Plan": {"total_inr": 50000, "budget_utilisation_pct": 62.5}}},
              "itinerary": [{"day": 1, "all_attractions": [{"name": "A", "duration_hours": 3.0}]}],
              "search_analysis": {"astar": {"cost_km": 3.2}},
              "uninformed_search": {"comparison": {"ucs": {"cost_inr": 909}}},
              "risk_analysis": {"overall_success_probability": 0.65, "overrun_risk": 0.05},
              "csp_analysis": {"feasible": True, "backtracks": 0},
              "learning_analysis": {"decision_tree": {"cv_accuracy": 0.79}},
              "agents_status": [{"status": "completed"}]}
    pm = performance_measures(dict(REQ), result)
    assert pm["within_budget"] is True and pm["headroom_inr"] == 30000
    assert pm["itinerary_days_within_8_5h"] == "1/1" and pm["duplicate_attractions"] == 0


# ---------------- Module II ----------------
def test_ucs_is_optimal_and_beats_bfs_on_cost():
    ucs = uniform_cost_search(CITY_GRAPH, "Pune", "Jaipur")
    bfs = breadth_first_search(CITY_GRAPH, "Pune", "Jaipur")
    assert ucs["path"] == ["Pune", "Mumbai", "Udaipur", "Jaipur"] and ucs["cost_inr"] == 3235
    assert bfs["cost_inr"] > ucs["cost_inr"], "BFS optimises hops, not cost - this gap is the teaching point"
    assert len(bfs["path"]) == len(ucs["path"])  # both 3 hops; BFS tie-breaks alphabetically


def test_dls_cutoff_and_ids_recovery():
    dls = depth_limited_search(CITY_GRAPH, "Pune", "Jaipur", 2)
    assert dls["found"] is False and dls["cutoff"] is True
    ids = iterative_deepening_search(CITY_GRAPH, "Pune", "Jaipur", max_depth=5)
    assert ids["found"] is True and ids["hops"] == 3 and ids["path"][-1] == "Jaipur"


def test_ucs_on_attraction_style_graph():
    g = {"A": {"B": 1, "C": 5}, "B": {"A": 1, "D": 2}, "C": {"A": 5, "D": 1}, "D": {"B": 2, "C": 1}}
    r = uniform_cost_search(g, "A", "D")
    assert r["path"] == ["A", "B", "D"] and r["cost_inr"] == 3


# ---------------- Module IV ----------------
def test_csp_easy_matches_coordinator_preferences():
    c = csp_solve(dict(REQ), JAIPUR)
    assert c["feasible"] is True
    assert c["solution"] == {"Transport": "Flight", "HotelCategory": "mid", "Pace": "balanced"} or \
           set(c["solution"].values()) == {"Flight", "mid", "balanced"}
    assert c["total_estimated_inr"] <= REQ["budget"]


def test_csp_tight_budget_backtracks():
    c = csp_solve(dict(REQ, budget=45000), JAIPUR)
    assert c["feasible"] is True and c["backtracks"] >= 1, "Flight must be rejected and backtracked"
    assert c["solution"]["Transport"] == "Train"


def test_csp_tiny_budget_unsat_with_shortfall():
    c = csp_solve(dict(REQ, budget=15000), JAIPUR)
    assert c["feasible"] is False and c["solution"] is None
    assert c["cheapest_possible_inr"] > 15000 and c["shortfall_inr"] == c["cheapest_possible_inr"] - 15000
    assert c["relaxations"]


def test_minimax_alpha_beta_agree_and_prune():
    for budget, expected in [(30000, "Economy"), (60000, "Balanced"), (80000, "Premium")]:
        m = minimax_plan_choice(dict(REQ, budget=budget), JAIPUR)
        assert m["same_answer"] is True, budget
        assert m["robust_choice_minimax"] == expected, (budget, m["robust_choice_minimax"])
        assert m["leaves_evaluated_alpha_beta"] <= m["leaves_evaluated_minimax"]
    m80 = minimax_plan_choice(dict(REQ), JAIPUR)
    assert m80["leaves_evaluated_alpha_beta"] < m80["leaves_evaluated_minimax"], "80k case must show pruning"
    assert m80["pruned_branches"]


# ---------------- Module V ----------------
def test_unification():
    assert unify(("SuitableFor", ("?d", "family")), ("SuitableFor", ("Jaipur", "family"))) == {"?d": "Jaipur"}
    assert unify(("SuitableFor", ("?d", "family")), ("SuitableFor", ("Jaipur", "couples"))) is None
    assert unify(("Rec", ("?a", "?a")), ("Rec", ("X", "Y"))) is None  # repeated var must agree


def test_forward_chaining_derives_top_recommendation():
    facts = facts_from_request(REQ, JAIPUR, None)
    fc = forward_chain(facts)
    assert "TopRecommendation(Jaipur)" in fc["derived_facts"]
    assert "Recommended(Jaipur)" in fc["derived_facts"]
    assert any(t["rule"] == "R3-top-recommendation" for t in fc["trace"])


def test_backward_chaining_proof_and_failure():
    facts = facts_from_request(REQ, JAIPUR, None)
    ok = backward_chain("TopRecommendation(Jaipur)", facts)
    assert ok["proved"] is True
    tree = str(ok["proof_tree"])
    assert "R3-top-recommendation" in tree and "FACT" in tree  # real rule expansion, not a forward-derived fact
    bad = backward_chain("SuitableFor(Manali, family)", facts)
    assert bad["proved"] is False
    ana = analyse_inference(REQ, JAIPUR, None, "TopRecommendation(?d)")
    assert ana["backward_chaining"]["proved"] is True
    assert ana["backward_chaining"]["proof_tree"]["substitution"].get("?d") == "Jaipur"


if __name__ == "__main__":
    for name, fn in sorted(list(globals().items())):
        if name.startswith("test_"):
            fn(); print("PASS", name)
    print("ALL MODULE I/II/IV/V UNIT TESTS PASSED")
