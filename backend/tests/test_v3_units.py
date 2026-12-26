import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.ai.v3 import packing_list, scam_check, parse_receipt_text, solve_itinerary
from app.data import DESTINATIONS, hotels_for

def test_packing_beach():
    goa=[d for d in DESTINATIONS if d["id"]=="goa"][0]
    p=packing_list(goa,5,["beach"])
    items=" ".join(i["item"] for i in p["items"]).lower()
    assert "swimwear" in items and "sunscreen" in items

def test_scam():
    r=scam_check("Guaranteed 100% off! Pay now via gift cards, share OTP", 99, "goa")
    assert r["level"]=="HIGH RISK" and r["score"]>=40

def test_receipt_parse():
    r=parse_receipt_text("Spice Route Cafe\nDate: 2026-12-28\nTotal 850.00")
    assert r["amount_inr"]==850 and r["suggested_category"]=="Food"

def test_solver_accessibility():
    jaipur=[d for d in DESTINATIONS if d["id"]=="jaipur"][0]
    hotel=next(h for h in hotels_for(jaipur) if h["category"]=="mid")
    s=solve_itinerary(jaipur,hotel,3,100000,2,accessibility=True,max_hours=8)
    names=[a["name"] for d in s["itinerary"] for a in d["attractions"]]
    assert "Amber Fort" not in names  # heritage tag not in accessible set

if __name__=="__main__":
    for n,f in sorted(list(globals().items())):
        if n.startswith("test_"): f(); print("PASS",n)
    print("ALL V3 UNIT TESTS PASSED")
