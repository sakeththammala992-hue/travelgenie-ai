"""TravelGenie v3: constraint solver, packing, readiness, eco, events, scam-risk,
emergency info, adaptive profile, auto-replanning, receipt parsing. All KB/sample
data is labelled; live data (weather/currency) comes from v2 agents."""
import re
from ..data import DESTINATIONS, ORIGINS, haversine, hotels_for, transport_options
from .search_algorithms import build_graph, hill_climbing_tour
from .v2 import detect_conflicts

def _dest(did): return next((d for d in DESTINATIONS if d["id"]==did),None)

ACCESSIBLE_TAGS={"museum","food","culture","viewpoint","beach"}
def attraction_accessibility(a):
    tag=a["tag"]
    return dict(step_free_likely=tag in ACCESSIBLE_TAGS,
        note="KB estimate by attraction type - verify venue accessibility before visiting")

def solve_itinerary(dest, hotel, days, budget, travellers, accessibility=False, max_hours=8.5, max_ticket_cost=None):
    points=[dict(id="HOTEL",lat=hotel["lat"],lng=hotel["lng"])]
    attrs=[]
    for a in dest["attractions"]:
        main=dict(name=a[0],lat=a[1],lng=a[2],duration_hours=a[3],ticket_cost_inr=a[4],opens=a[5],tag=a[6],id=a[0].replace(" ","_"))
        main["accessibility"]=attraction_accessibility(main)
        if accessibility and not main["accessibility"]["step_free_likely"]: continue
        if max_ticket_cost is not None and a[4]>max_ticket_cost: continue
        attrs.append(main); points.append(dict(id=main["id"],lat=main["lat"],lng=main["lng"]))
    excluded=[a[0] for a in dest["attractions"] if a[0].replace(" ","_") not in {x["id"] for x in attrs}]
    g=build_graph(points)
    order=hill_climbing_tour(g,[a["id"] for a in attrs],start="HOTEL")["order"] if attrs else []
    by={a["id"]:a for a in attrs}
    per_day=max(1,(len(order)+days-1)//days) if order else 0
    days_list=[[] for _ in range(days)]; hours=[0.0]*days; day_idx=0
    for oid in order:
        a=by[oid]
        cands=sorted(range(days),key=lambda i:(hours[i],len(days_list[i])))
        placed=False
        for di in cands:
            if hours[di]+a["duration_hours"]<=max_hours and len(days_list[di])<per_day+1:
                days_list[di].append(a); hours[di]+=a["duration_hours"]; placed=True; break
        if not placed:
            di=cands[0]; days_list[di].append(a); hours[di]+=a["duration_hours"]
            if hours[di]>max_hours:
                pass
    itinerary=[dict(day=i+1,attractions=d,hours=round(hours[i],1)) for i,d in enumerate(days_list)]
    conflicts=[]
    for d in itinerary:
        if d["hours"]>max_hours: conflicts.append(dict(type="overloaded_day",severity="high",day=d["day"],message=f"Day {d['day']} needs {d['hours']}h > {max_hours}h constraint — solver could not fit all selected attractions."))
    tickets=sum(a["ticket_cost_inr"] for a in attrs if any(a in d["attractions"] for d in itinerary))*travellers
    feasible = not [c for c in conflicts if c["severity"]=="high"] and tickets<=budget
    return dict(constraints=dict(days=days,budget_inr=budget,travellers=travellers,accessibility_accessible_only=accessibility,max_hours_per_day=max_hours,max_ticket_cost=max_ticket_cost),
                itinerary=itinerary, excluded_attractions=excluded,
                estimated_ticket_total_inr=int(tickets), conflicts=conflicts, feasible=feasible,
                solver="Constraint-aware greedy day assignment over Hill-Climbing geographic order (Module III + VII)" ,
                accessibility_note="Accessibility flags are KB estimates by attraction type — verify with the venue.")

def packing_list(dest, days, activity_tags=None, month=None):
    items=[]
    def add(section,item,qty=1): items.append(dict(section=section,item=item,quantity=qty))
    temp=dest.get("temp",22)
    base_days=max(1,days)
    add("Essentials","Passport / government ID",1); add("Essentials","Copies of bookings & documents (digital + paper)",1)
    add("Essentials","Payment cards + some local currency",1); add("Essentials","Phone charger & power bank",1)
    add("Essentials","Personal medicines + basic first-aid kit",1)
    add("Clothing",f"Underwear & socks (per day, +1 spare)",base_days+1)
    add("Clothing",f"Tops / t-shirts (per day, +1 spare)",base_days+1)
    add("Clothing","Bottoms / trousers",max(2,base_days//2))
    add("Clothing","Sleepwear",1)
    if temp>=26:
        add("Weather","Breathable cotton/linen clothing",1); add("Weather","Sunscreen (SPF 30+)",1); add("Weather","Sunglasses & cap/hat",1); add("Weather","Light rain jacket / umbrella",1)
    elif temp<=16:
        add("Weather","Warm jacket / layers",1); add("Weather","Thermal innerwear",1); add("Weather","Gloves, cap & scarf",1); add("Weather","Moisturiser / lip balm (dry cold)",1)
    else:
        add("Weather","Light jacket for evenings",1); add("Weather","Comfortable walking shoes",1)
    tags=set(activity_tags or [])
    cats=set(dest.get("categories",[]))
    if "beach" in cats or "beach" in tags: add("Activities","Swimwear + beach towel / quick-dry towel",1); add("Activities","Waterproof phone pouch",1)
    if "adventure" in cats or "adventure" in tags: add("Activities","Sturdy sports shoes",1); add("Activities","Small backpack for day hikes/activities",1); add("Activities","Refillable water bottle",1)
    if "mountains" in cats: add("Activities","Altitude-sickness medicine (consult doctor/pharmacist)",1)
    add("Toiletries","Toothbrush, toothpaste, soap/shampoo minis",1); add("Toiletries","Hand sanitiser & tissues",1)
    add("Leisure","Book / entertainment for transit",1)
    return dict(destination=dest["name"],days=days,typical_temperature_c=temp,items=items,sections=sorted({i["section"] for i in items}),
                note="Generated from destination climate, duration and activity tags - adjust for personal needs.")

def readiness_checklist(dest, international=False, month=None):
    items=[]
    def add(category,item,required=True,tip=""): items.append(dict(category=category,item=item,required=required,tip=tip))
    if international:
        add("Documents","Passport valid for 6+ months beyond travel dates",True,"Check expiry before booking; renew early if needed.")
        add("Documents","Visa / entry permit for "+dest["country"],True,"Rules change - verify only on the official embassy/immigration website or a visa centre. TravelGenie does not fabricate visa policy.")
        add("Documents","Return/onward ticket & hotel proof (often asked at immigration)",True)
        add("Documents","Travel insurance covering medical emergencies",False,"Strongly recommended for international travel.")
    else:
        add("Documents","Government photo ID (Aadhaar/passport/driving licence)",True)
        add("Documents","Digital + printed hotel/transport confirmations",True)
    add("Preparation","Check weather forecast close to departure (Weather page)",False)
    add("Preparation","Inform bank about international travel (if applicable)",False)
    add("Preparation","Share itinerary with a family/friend contact",False)
    add("Preparation","Medicines + prescriptions in hand baggage",True)
    if dest["id"]=="ladakh" or "mountains" in dest.get("categories",[]):
        add("Preparation","Rest day plan for altitude acclimatisation",False,"Ascend gradually; consult a doctor if you have related conditions.")
    return dict(destination=dest["name"],country=dest["country"],international=international,checklist=items,
                verified_note="Checklist items are general preparation guidance. Visa and entry rules must be verified on official government sources - this app does not present sample policy as law.")

def eco_comparison(origin, dest):
    opts=transport_options(origin,dest)
    rows=[]
    for o in opts:
        rows.append(dict(mode=o["mode"],duration_hours=o["duration_hours"],price_per_person_inr=o["price_per_person_inr"],
                         co2_per_person_kg=o.get("co2_kg"),distance_km=o["distance_km"],is_estimated=True))
    green=min(rows,key=lambda r:r["co2_per_person_kg"] or 10**9)
    return dict(origin=origin,destination=dest["name"],options=rows,greenest=green,
                offset_estimate_inr_per_person=int((green["co2_per_person_kg"] or 0)*80),
                offset_note="Illustrative offset budget at ₹80/kg CO₂ (assumption, not a market price). CO₂ figures are KB estimates from distance × mode factor.",
                tips=["Cluster attractions geographically (your itinerary already uses hill-climbing order) to cut local travel.",
                      "Prefer rail/shared transport over private cars where schedules allow.","Carry refillable bottles; say no to single-use plastic at beaches."])

EVENTS=[
 dict(destination_id="goa",name="Goa Carnival",months=[2],type="Festival",note="Pre-Lent carnival week in Panaji/Margao - verify this year's dates."),
 dict(destination_id="goa",name="Sunburn Festival (seasonal EDM)",months=[12],type="Music festival",note="Large electronic music festival season - verify venue/dates."),
 dict(destination_id="jaipur",name="Jaipur Literature Festival",months=[1],type="Literary festival",note="Annual January lit-fest - verify schedule."),
 dict(destination_id="jaipur",name="Elephant Festival / Teej season",months=[3,8],type="Cultural",note="Seasonal cultural celebrations - verify dates."),
 dict(destination_id="kyoto",name="Cherry blossom (sakura) season",months=[3,4],type="Seasonal nature",note="Peak bloom varies yearly - check forecasts."),
 dict(destination_id="kyoto",name="Gion Matsuri",months=[7],type="Festival",note="Month-long July festival centred at Yasaka Shrine."),
 dict(destination_id="ladakh",name="Ladakh Festival & monastic festivals",months=[9,7],type="Cultural",note="Summer/autumn performances - verify monastery schedules."),
 dict(destination_id="alleppey",name="Nehru Trophy Boat Race (seasonal)",months=[8,9],type="Sports/culture",note="Backwater snake-boat race season - verify date."),
 dict(destination_id="rishikesh",name="International Yoga Festival season",months=[3],type="Wellness",note="March yoga gatherings by the Ganga - verify."),
 dict(destination_id="udaipur",name="Mewar Festival",months=[3,4],type="Cultural",note="Spring festival with boat procession - verify."),
 dict(destination_id="paris",name="Paris Fashion Week season",months=[9,10,3],type="Fashion",note="Twice-yearly fashion weeks - verify official calendar."),
 dict(destination_id="dubai",name="Dubai Shopping Festival season",months=[1,12],type="Shopping festival",note="Winter shopping festival period - verify dates."),
]
def events_for(dest_id=None, month=None):
    out=[e for e in EVENTS if (not dest_id or e["destination_id"]==dest_id) and (not month or month in e["months"])]
    for e in out:
        d=_dest(e["destination_id"]); e=dict(e); e["destination"]=d["name"] if d else e["destination_id"]
        e["note"]=e["note"]+" Dates vary by year - verify before planning around this event."
        yield e

SCAM_PATTERNS=[
 (r"guaranteed\s+(discount|profit|return)|100%\s*off|free\s+trip|lottery|you\s+(won|are\s+selected)",30,"Too-good-to-be-true promise"),
 (r"(pay|send|transfer).{0,40}(upi|gift card|crypto|bitcoin|wire transfer)",25,"Asks for hard-to-reverse payment channel"),
 (r"(pay|book|confirm)\s+(now|within|today|immediately)|limited\s+(slots|offer|period).{0,20}(hurry|expir)",15,"Urgency pressure"),
 (r"(personal\s+loan|otp|pin|cvv|password).{0,30}(share|send|verify)",25,"Request for sensitive credentials - never share OTP/PIN/CVV"),
 (r"no\s+(registration|advance|gst|invoice)",10,"No transparent booking paperwork"),
 (r"whatsapp|telegram\s+only|contact\s+only\s+on\s+(whatsapp|telegram)",10,"Off-platform communication push"),
]
def scam_check(text, claimed_price_inr=None, destination_id=None):
    t=text.lower(); hits=[]; score=0
    for pat,pts,label in SCAM_PATTERNS:
        if re.search(pat,t): hits.append(dict(indicator=label,points=pts)); score+=pts
    if claimed_price_inr and destination_id:
        d=_dest(destination_id)
        if d:
            fair_min=int(d["base_hotel"]*0.55)  # one budget-hotel night proxy
            if claimed_price_inr < fair_min*0.3:
                hits.append(dict(indicator=f"Claimed price ₹{claimed_price_inr:,} is far below even a budget-hotel night estimate (~₹{fair_min:,}) for {d['name']}",points=20)); score+=20
    if re.search(r"https?://(?!www\.)[^\s]{5,}", text) and not re.search(r"\.(gov|edu|org)(\/|$|\s)", text.lower()):
        pass  # plain links alone are not scored
    level="HIGH RISK" if score>=45 else ("CAUTION" if score>=20 else "LOWER RISK")
    return dict(score=min(score,100),level=level,indicators=hits,
                advice="Verify the seller on official channels, never share OTP/PIN/CVV, prefer traceable payments with invoices, and cross-check prices - TravelGenie estimates are labelled where used.",
                note="Rule-based indicator scan, not a guarantee of safety or fraud.")

EMERGENCY={
 "India":dict(police="112 (national emergency)",ambulance="108 / 112",fire="101 / 112",tourist_police="State tourist police helplines vary - 112 covers emergencies"),
 "France":dict(police="17 / 112",ambulance="15 (SAMU) / 112",fire="18 / 112"),
 "UAE":dict(police="999",ambulance="998",fire="997"),
 "Japan":dict(police="110",ambulance="119 (fire/ambulance)",fire="119"),
 "Indonesia":dict(police="110",ambulance="118",fire="113"),
 "Maldives":dict(police="119",ambulance="102",fire="118"),
}
def emergency_info(dest):
    table=EMERGENCY.get(dest["country"],{})
    base=dict(country=dest["country"],destination=dest["name"],universal_note="112 works as the emergency number in India and across Europe (GSM networks).",numbers=table,
      general=["Dial the local emergency number first, then your embassy/consulate (store its number before travel).",
               "Share your hotel address (in the local language) with responders.",
               "Keep insurance emergency-assistance number saved offline."])
    if not table: base["numbers"]={"local_emergency":"Check the official emergency number for "+dest["country"]+" before departure"}
    return base

def auto_replan(request, result, trigger):
    """Produce a targeted alternative plan + explanation for a trigger event."""
    dest=_dest(result["destination"]["id"]); req=dict(request)
    changes=[]; notes=[]
    if trigger=="weather":
        w=result.get("weather") or {}
        precip=w.get("precipitation_probability_pct")
        indoor=[a for a in dest["attractions"] if a[6] in ("museum","food","culture")]
        notes.append(f"Weather trigger ({w.get('source')}, rain probability {precip}%): outdoor-heavy blocks swapped toward indoor attractions.")
        # reorder: indoor first each day by rebuilding day lists simply (keep names, flag swap)
        new_days=[]
        for d in result["itinerary"]:
            acts=list(d["all_attractions"])
            indoor_first=sorted(acts,key=lambda a: 0 if a.get("tag") in ("museum","food","culture") else 1)
            new_days.append({**d,"all_attractions":indoor_first,"weather_swap":True})
        result2=dict(result); result2["itinerary"]=new_days
        result2["auto_replan_note"]="; ".join(notes)
        return result2, dict(trigger=trigger,changes=["Reordered each day to put indoor/museum/food attractions first; outdoor blocks kept later in the day."],notes=notes)
    if trigger=="budget":
        req["hotel_category"]="budget"
        if (result.get("budget_v2") or {}).get("Balanced Plan",{}).get("total_inr",0)>req.get("budget",10**9):
            req["preferred_transport"]="Train" if any(o["mode"]=="Train" for o in transport_options(req.get("origin","Delhi"),dest)) else req.get("preferred_transport")
            changes.append("Hotel category → budget; transport → cheapest rail option where available (Economy levers).")
        notes.append("Budget trigger: re-running the full agent stack with economy levers applied.")
        return req, dict(trigger=trigger,changes=changes,notes=notes)
    if trigger=="transport":
        risk=result.get("risk_analysis") or {}
        if risk.get("delay_risk",0)>0.3:
            req["preferred_transport"]="Flight"
            changes.append(f"Transport delay risk in Bayesian model was {round(risk.get('delay_risk',0)*100)}% — switched preference to Flight and added buffer guidance.")
        else:
            changes.append(f"Bayesian delay risk is {round(risk.get('delay_risk',0)*100)}% (not elevated) — keeping current transport; monitor the live schedule before booking.")
        return req, dict(trigger=trigger,changes=changes,notes=[changes[-1]])
    return request, dict(trigger=trigger,changes=[],notes=["Unknown trigger - no changes."])

def parse_receipt_text(text):
    amount=None
    m=re.search(r"(?:total|amount|grand\s*total|balance\s*due|₹|rs\.?|inr)\s*[:\-]?\s*₹?\s*([\d,]+\.\d{2}|[\d,]{3,})", text, re.I)
    if m:
        try: amount=float(m.group(1).replace(",",""))
        except Exception: amount=None
    if amount is None:
        vals=[]
        for mm in re.finditer(r"([\d,]+\.\d{2})", text):
            try: vals.append(float(mm.group(1).replace(",","")))
            except Exception: pass
        if vals: amount=max(vals)
    date_m=re.search(r"(\d{4}-\d{2}-\d{2}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4})", text)
    low=text.lower()
    cat="Misc"
    for kw,c in [(["restaurant","cafe","food","coffee","pizza","biryani","dining"],"Food"),
                 (["hotel","resort","stay","room"],"Hotel"),(["flight","train","bus","cab","taxi","fuel","petrol","diesel"],"Transport"),
                 (["ticket","museum","park","entry"],"Sightseeing"),(["shop","mall","store","purchase"],"Shopping")]:
        if any(k in low for k in kw): cat=c; break
    lines=[l.strip() for l in text.splitlines() if l.strip()]
    merchant=lines[0][:80] if lines else "Unknown"
    return dict(amount_inr=int(amount) if amount is not None else None, date=date_m.group(1) if date_m else None,
                merchant=merchant, suggested_category=cat,
                note="Amounts/dates parsed by regex from OCR/text layer - always verify before saving as an expense.")
