"""Unit tests for AI modules (run: python -m pytest tests -q  OR  python tests/test_ai.py)."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.data import haversine, transport_options, DESTINATIONS
from app.ai.search_algorithms import build_graph, astar_search, hill_climbing_tour, beam_search_tour
from app.ai.bayesian import exact_inference
from app.ai.knowledge_base import KB
from app.ai.planner import partial_order_plan
from app.ai.learning import entropy, info_gain

def test_haversine():
    assert abs(haversine((28.6,77.2),(26.9,75.78)) - 235) < 15  # Delhi-Jaipur straight-line ~235km (road ~280km)

def test_transport_distance_based():
    jaipur=[d for d in DESTINATIONS if d["id"]=="jaipur"][0]
    opts=transport_options("Delhi", jaipur)
    assert 220 < opts[0]["distance_km"] < 260
    assert all(o["price_per_person_inr"]>0 for o in opts)

def test_astar_and_tours():
    jaipur=[d for d in DESTINATIONS if d["id"]=="jaipur"][0]
    pts=[dict(id="HOTEL",lat=jaipur["lat"],lng=jaipur["lng"])]+[dict(id=a[0].replace(" ","_"),lat=a[1],lng=a[2]) for a in jaipur["attractions"]]
    g=build_graph(pts); coords={p["id"]:(p["lat"],p["lng"]) for p in pts}
    r=astar_search(g,"HOTEL",pts[-1]["id"],coords); assert r["path"][0]=="HOTEL" and r["cost_km"]<30
    naive=g["HOTEL"][pts[1]["id"]]
    hill=hill_climbing_tour(g,[p["id"] for p in pts[1:]],start="HOTEL"); assert hill["cost_km"]>0
    beam=beam_search_tour(g,[p["id"] for p in pts],"HOTEL",3); assert beam["cost_km"]>0

def test_bayesian_monotonicity():
    good=exact_inference({"SeasonGood":True,"WeatherGood":True,"TransportReliable":True,"PriceVolatile":False,"BudgetFlexibility":True})
    bad=exact_inference({"SeasonGood":False,"WeatherGood":False,"TransportReliable":False,"PriceVolatile":True,"BudgetFlexibility":False})
    assert good["OverallSuccess"]>bad["OverallSuccess"]

def test_kb():
    assert "Jaipur" in KB.destinations_suitable_for("family")
    assert KB.hotels_near_attraction("Hawa Mahal")["hotels"], "expected hotels within 5km"
    assert any(a["tag"]=="adventure" for a in KB.adventure_attractions())

def test_planner_and_entropy():
    order=partial_order_plan()["order"]
    assert order.index("ChooseTransport") < order.index("ChooseHotel") < order.index("DayPlans")
    assert entropy(["a","a","b","b"])==1.0
    assert info_gain(["a","a","b","b"],[0,0,1,1])==1.0

if __name__=="__main__":
    for name,fn in sorted(list(globals().items())):
        if name.startswith("test_"): fn(); print("PASS",name)
    print("ALL UNIT TESTS PASSED")
