import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.ai.v2 import parse_natural_language, settle, detect_conflicts, budget_adjustment

def test_nl_example():
    r=parse_natural_language("I want to travel from Hyderabad to Goa for 5 days with 3 friends. Our total budget is ₹40,000. We prefer beaches, adventure activities, affordable hotels, and good restaurants.")
    p=r["parsed"]
    assert p["origin"]=="Hyderabad" and p["destination_id"]=="goa" and p["days"]==5 and p["budget"]==40000 and p["hotel_category"]=="budget"
    assert "beach" in p["interests"] and "adventure" in p["interests"] and r["ready"]

def test_nl_missing():
    r=parse_natural_language("I want to travel somewhere nice")
    assert not r["ready"] and len(r["follow_up_questions"])>=3

def test_settle():
    s=settle([{"amount_inr":9000,"paid_by":"Asha","split_among":["Asha","Ravi"]}])
    assert s["transfers"]==[{"from_":"Ravi","to":"Asha","amount_inr":4500}]

def test_conflicts():
    itin=[{"day":1,"slots":{"Morning":[{"name":"X","opens":"13:00","duration_hours":9}]},"all_attractions":[{"name":"X","duration_hours":9,"opens":"13:00"}]}]
    c=detect_conflicts(itin,{"budget":100000,"days":1,"travellers":1})
    assert any(x["type"]=="overloaded_day" for x in c) and any(x["type"]=="opening_hours" for x in c)

if __name__=="__main__":
    for n,f in sorted(list(globals().items())):
        if n.startswith("test_"): f(); print("PASS",n)
    print("ALL V2 UNIT TESTS PASSED")
