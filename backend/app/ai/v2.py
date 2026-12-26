"""Premium upgrade (Phase 2/5/6/7/8): NL parser, Weather/Food/Safety/Companion agents,
itinerary conflict detection, budget v2 (Economy/Balanced/Premium + shopping/emergency),
budget adjustment, group settlement. External data always labelled with source; Open-Meteo
and ExchangeRate-API are real keyless APIs - seasonal/KB fallbacks are marked is_estimated."""
import re, math, json, urllib.request, urllib.parse
from datetime import datetime, timezone, date
from ..data import DESTINATIONS, ORIGINS, haversine, hotels_for, transport_options
from .bayesian import risk_report, default_evidence

def _now(): return datetime.now(timezone.utc).isoformat()

# ---------------- Natural-language parsing (Autonomous Planning Agent) ----------------
ALIASES={"goa":"goa","kerala":"alleppey","alleppey":"alleppey","alappuzha":"alleppey","jaipur":"jaipur",
 "manali":"manali","ladakh":"ladakh","leh":"ladakh","paris":"paris","bali":"bali","dubai":"dubai",
 "kyoto":"kyoto","udaipur":"udaipur","maldives":"maldives","rishikesh":"rishikesh"}
INTEREST_MAP=[("beach|sea|coast","beach"),("adventur|trek|raft|scuba|snorkel","adventure"),
 ("heritage|culture|history|fort|temple","heritage"),("food|restaurant|cuisine|eat","food"),
 ("luxur|premium|5-star|five star","luxury"),("nature|mountain|hill|valley","nature"),
 ("relax|peaceful|calm|wellness|yoga","relaxation"),("shop|market|bazaar","shopping"),
 ("romantic|honeymoon","couples"),("wildlife|bird","nature")]

def parse_natural_language(text):
    t=text.lower(); parsed={"origin":None,"destination_id":None,"destination_type":None,"days":None,
        "travellers":None,"budget":None,"interests":[],"hotel_category":None,"preferred_transport":None,
        "traveller_type":None,"start_date":None,"assumptions":[]}
    for city in ORIGINS:
        if re.search(r"\bfrom\s+"+re.escape(city.lower())+r"\b", t) or re.search(r"\b"+re.escape(city.lower())+r"\s+to\b", t):
            parsed["origin"]=city; break
    for alias, did in ALIASES.items():
        if re.search(r"\bto\s+"+alias+r"\b", t) or re.search(r"\bvisit\s+"+alias+r"\b", t) or re.search(r"\b"+alias+r"\s+for\s+\d", t):
            parsed["destination_id"]=did; break
    if not parsed["destination_id"]:
        for word in ("beach","mountain","heritage","adventure","luxury island"):
            if word in t: parsed["destination_type"]=word.split()[0]; break
    m=re.search(r"(\d+)\s*(?:days?|nights?)", t)
    if m: parsed["days"]=int(m.group(1))
    m=re.search(r"with\s+(\d+)\s*(friends|people|person|persons|travellers|adults)", t)
    if m:
        n=int(m.group(1)); kind=m.group(2)
        parsed["travellers"]=n+1 if kind=="friends" else n
        if kind=="friends": parsed["assumptions"].append(f"'{n} friends' interpreted as {n+1} travellers including you (edit if wrong).")
        parsed["traveller_type"]="friends" if kind=="friends" else parsed["traveller_type"]
    elif re.search(r"\b(\d+)\s*(friends|people|travellers)\b", t):
        parsed["travellers"]=int(re.search(r"\b(\d+)\s*(friends|people|travellers)\b", t).group(1))
    if re.search(r"\bsolo\b", t): parsed["travellers"]=1; parsed["traveller_type"]="solo"
    if re.search(r"wife|husband|partner|couple|honeymoon", t) and not parsed["travellers"]: parsed["travellers"]=2; parsed["traveller_type"]="couples"
    if re.search(r"family|kids|children", t) and not parsed["traveller_type"]: parsed["traveller_type"]="family"
    if re.search(r"friends", t) and not parsed["traveller_type"]: parsed["traveller_type"]="friends"
    m=re.search(r"(?:₹|rs\.?|inr)\s*([\d,]{3,})", t)
    if m: parsed["budget"]=int(m.group(1).replace(",",""))
    if not parsed["budget"]:
        m=re.search(r"([\d,.]+)\s*(k|thousand|lakh)\b", t)
        if m:
            v=float(m.group(1).replace(",","")); parsed["budget"]=int(v*(1000 if m.group(2) in("k","thousand") else 100000))
    for pat,tag in INTEREST_MAP:
        if re.search(pat,t) and tag not in parsed["interests"]: parsed["interests"].append(tag)
    if re.search(r"affordable|budget hotel|cheap|inexpensive", t): parsed["hotel_category"]="budget"
    elif re.search(r"luxury hotel|premium hotel|5-star|five-star", t): parsed["hotel_category"]="luxury"
    if re.search(r"\bfly|flight|plane\b", t): parsed["preferred_transport"]="Flight"
    elif re.search(r"\btrain\b", t): parsed["preferred_transport"]="Train"
    elif re.search(r"\bbus\b", t): parsed["preferred_transport"]="Bus"
    elif re.search(r"\bcar|cab\b", t): parsed["preferred_transport"]="Private Car"
    m=re.search(r"\b(\d{4}-\d{2}-\d{2})\b", t)
    if m: parsed["start_date"]=m.group(1)
    else:
        months={m:i+1 for i,m in enumerate(["jan","feb","mar","apr","may","jun","jul","aug","sep","oct","nov","dec"])}
        m=re.search(r"\b(\d{1,2})\s*(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)", t)
        if m:
            y=date.today().year
            try:
                d=date(y,months[m.group(2)],int(m.group(1)))
                if d<date.today(): d=date(y+1,months[m.group(2)],int(m.group(1)))
                parsed["start_date"]=d.isoformat()
            except ValueError: pass
    missing=[]
    if not parsed["origin"]: missing.append(dict(field="origin",question="Which city are you starting from?"))
    if not parsed["destination_id"] and not parsed["destination_type"]: missing.append(dict(field="destination",question="Where do you want to go — a specific place, or a type like beach/mountains/heritage?"))
    if not parsed["days"]: missing.append(dict(field="days",question="How many days is the trip?"))
    if not parsed["budget"]: missing.append(dict(field="budget",question="What is your total budget (in ₹)?"))
    if not parsed["travellers"]: parsed["travellers"]=2; parsed["assumptions"].append("Travellers not specified — assumed 2.")
    if not parsed["hotel_category"]: parsed["hotel_category"]="mid"
    if not parsed["traveller_type"]: parsed["traveller_type"]="friends" if parsed["travellers"]>2 else "couples"
    return dict(parsed=parsed, missing=missing, ready=len(missing)==0,
                follow_up_questions=[x["question"] for x in missing])

def merge_answers(parsed, answers):
    out=dict(parsed)
    for k,v in (answers or {}).items():
        if v in (None,""): continue
        if k=="destination" and isinstance(v,str):
            low=v.lower()
            if low in ALIASES: out["destination_id"]=ALIASES[low]
            else: out["destination_type"]=low
        elif k in ("days","travellers","budget"):
            try: out[k]=int(str(v).replace(",","").replace("₹",""))
            except Exception: pass
        else: out[k]=v
    return out

# ---------------- Weather Intelligence (real Open-Meteo, KB fallback) ----------------
def weather_for(dest, start_date=None):
    try:
        qs=urllib.parse.urlencode(dict(latitude=dest["lat"],longitude=dest["lng"],current="temperature_2m,weather_code,relative_humidity_2m",daily="temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code",timezone="UTC"))
        with urllib.request.urlopen(f"https://api.open-meteo.com/v1/forecast?{qs}", timeout=5) as r:
            data=json.load(r)
        cur=data.get("current",{}); daily=data.get("daily",{})
        return dict(source="Open-Meteo (live forecast API)", is_estimated=False, fetched_at=_now(),
                    destination=dest["name"], current_temperature_c=cur.get("temperature_2m"),
                    humidity_pct=cur.get("relative_humidity_2m"), weather_code=cur.get("weather_code"),
                    today_max_c=(daily.get("temperature_2m_max") or [None])[0], today_min_c=(daily.get("temperature_2m_min") or [None])[0],
                    precipitation_probability_pct=(daily.get("precipitation_probability_max") or [None])[0],
                    note="Live forecast for the next 16 days from Open-Meteo; verify before travel.")
    except Exception as e:
        month=None
        if start_date:
            try: month=int(start_date[5:7])
            except Exception: pass
        in_season = (month in dest.get("best_months",[])) if month else None
        return dict(source="Knowledge-base seasonal estimate", is_estimated=True, fetched_at=_now(),
                    destination=dest["name"], typical_temperature_c=dest.get("temp"),
                    season_suitable=in_season,
                    note=f"Live weather unavailable ({type(e).__name__}); seasonal KB estimate based on best months {dest.get('best_months')}. NOT a live forecast.")

# ---------------- Food & Restaurant Agent (KB sample data, distance-ranked) ----------------
RESTAURANTS={
 "jaipur":[("Laxmi Mishthan Bhandar",227,"Rajasthani thali",4.4,"Pure veg"),("Handi Restaurant",450,"North Indian",4.3,"Non-veg"),("Suvarna Mahal",1200,"Fine dining",4.6,"Non-veg"),("Rawat Kachori",120,"Street food",4.2,"Veg")],
 "goa":[("Vinayak Family Restaurant",400,"Goan thali",4.5,"Seafood"),("Curlies Beach Shack",900,"Continental/Goan",4.2,"Seafood"),("Saraya Ecopos",700,"Healthy cafe",4.4,"Veg"),("Fisherman's Wharf",1100,"Seafood fine dining",4.5,"Seafood")],
 "manali":[("River View Cafe",500,"Cafe/Himachali",4.3,"Veg options"),("Johnson's Cafe",800,"Continental",4.4,"Non-veg"),("Old Manali Pizza",450,"Italian cafe",4.2,"Veg options"),("Mall Road Dhabas",250,"North Indian",4.1,"Veg")],
 "alleppey":[("Tharakans",600,"Kerala meals",4.5,"Seafood"),("Pai Brothers",800,"Kerala/Chinese",4.3,"Seafood"),("Indian Coffee House",300,"Coffee/meals",4.1,"Veg"),("Backwater Ripples",950,"Continental",4.4,"Seafood")],
 "ladakh":[("Tibetan Kitchen",550,"Tibetan",4.4,"Veg"),("Bon Appetit",700,"Continental",4.3,"Non-veg"),("Gesmo Garden",500,"Israeli/Continental",4.4,"Veg"),("Leh Jamrul",400,"North Indian",4.2,"Veg")],
 "paris":[("Bouillon Chartier",1800,"Classic French",4.5,"Non-veg"),("Breizh Cafe",1400,"Crepes",4.4,"Veg options"),("Le Train Bleu",4500,"Fine dining",4.7,"Non-veg"),("Du Pain et des Idees",600,"Bakery cafe",4.6,"Veg")],
 "bali":[("Warung Babi Guling",350,"Balinese",4.5,"Non-veg"),("Sardine Bali",1500,"Fine dining",4.6,"Seafood"),("Locavore",1800,"Modern",4.7,"Non-veg"),("Clear Cafe Ubud",700,"Healthy cafe",4.4,"Vegan options")],
 "dubai":[("Al Ustad Special Kabab",900,"Iranian",4.5,"Non-veg"),("Ravi Restaurant",650,"Pakistani",4.4,"Non-veg"),("Zuma Dubai",3500,"Japanese fine dining",4.7,"Non-veg"),("Comptoir 102",1600,"Healthy cafe",4.5,"Veg options")],
 "kyoto":[("Nishiki Warai",1800,"Japanese street",4.4,"Mixed"),("Gion Karyo",4000,"Kaiseki",4.8,"Mixed"),("Omen Gion",1500,"Noodles",4.4,"Veg options"),("% Arabica Kyoto",500,"Coffee",4.5,"Cafe")],
 "udaipur":[("Upre by 1559 AD",1100,"Rooftop fine dining",4.5,"Non-veg"),("Natraj Dining",350,"Thali",4.3,"Pure veg"),("Jaiwana Haveli",800,"Rajasthani rooftop",4.4,"Non-veg"),("Lake Palace Cafe",1400,"Continental",4.6,"Mixed")],
 "maldives":[("Reethi Restaurant (resort)",3500,"International buffet",4.4,"Mixed"),("Male Local Cafe",800,"Maldivian",4.1,"Seafood"),("Seafood at Sandbank",2800,"Seafood",4.5,"Seafood"),("Overwater Dining",4500,"Fine dining",4.7,"Mixed")],
 "rishikesh":[("Little Buddha Cafe",400,"Cafe Israeli",4.4,"Veg"),("Parmarth Food Stalls",200,"Street food",4.2,"Pure veg"),("Bhandari Swiss Cafe",600,"Continental",4.3,"Veg"),("Ganga View Restaurant",750,"North Indian",4.3,"Veg options")],
}
def restaurants_for(dest, hotel=None, food_pref=None):
    rows=[]
    for i,(name,cost,cuisine,rating,typ) in enumerate(RESTAURANTS.get(dest["id"],[])):
        lat=dest["lat"]+((i%3)-1)*0.015; lng=dest["lng"]+((i%2)-0.5)*0.03
        d=round(haversine((hotel["lat"],hotel["lng"]),(lat,lng)),2) if hotel else None
        rows.append(dict(name=name,cuisine=cuisine,avg_cost_per_person_inr=cost,rating=rating,type=typ,
                         lat=round(lat,4),lng=round(lng,4),distance_from_hotel_km=d,is_estimated=True,
                         note="KB sample listing - verify current prices/hours before visiting"))
    if food_pref:
        rows.sort(key=lambda r:(0 if food_pref.lower() in r["type"].lower() else 1, r["distance_from_hotel_km"] or 99))
    elif hotel: rows.sort(key=lambda r:r["distance_from_hotel_km"] or 99)
    return rows

# ---------------- Safety Agent (KB rules) ----------------
def safety_advice(dest, req, risk):
    tips=[]
    cats=set(dest.get("categories",[]))
    if "mountains" in cats: tips.append("Altitude: ascend gradually, stay hydrated, carry altitude-sickness medicine; avoid alcohol on first day at high altitude.")
    if dest["id"]=="ladakh": tips.append("Leh is ~3,500 m: rest 24-48h on arrival before excursions; permits may be needed for Nubra/Pangong inner-line areas.")
    if "beach" in cats: tips.append("Beach safety: swim only in lifeguard zones, reapply sunscreen, don't leave valuables unattended.")
    if dest.get("temp",20)>=28: tips.append("Heat: carry water/electrolytes, prefer morning/evening outdoor blocks.")
    if risk.get("delay_risk",0)>0.35: tips.append("Transport delay risk is elevated in the Bayesian model — keep a buffer morning and avoid tight same-day connections.")
    tips.append("Keep digital copies of ID/documents, share itinerary with a contact, and check local advisories / weather on the day of travel.")
    return dict(source="Knowledge-base safety rules + Bayesian risk posterior", is_estimated=True, advisories=tips,
                risk_level=risk.get("risk_level"), note="General guidance only — check official government advisories before departure.")

# ---------------- Itinerary conflict detection ----------------
def detect_conflicts(itinerary, req):
    conflicts=[]; seen={}
    daily_limit = req.get("budget",0)/max(1,req.get("days",1))/max(1,req.get("travellers",1))
    for d in itinerary:
        hrs=sum(a["duration_hours"] for a in d.get("all_attractions",[]))
        if hrs>8.5: conflicts.append(dict(type="overloaded_day",severity="high",day=d["day"],message=f"Day {d['day']} programmes {hrs}h of activities (>8.5h realistic limit)."))
        if d.get("all_attractions") and hrs<1: conflicts.append(dict(type="thin_day",severity="low",day=d["day"],message=f"Day {d['day']} is nearly empty — consider adding an alternative activity."))
        for slot,items in (d.get("slots") or {}).items():
            for a in items:
                try:
                    oh=int(str(a.get("opens","09:00")).split(":")[0])
                    if slot=="Morning" and oh>=12: conflicts.append(dict(type="opening_hours",severity="medium",day=d["day"],message=f"{a['name']} opens at {a.get('opens')} but is scheduled in the morning."))
                    if slot=="Evening" and oh<9: conflicts.append(dict(type="opening_hours",severity="low",day=d["day"],message=f"{a['name']} (opens {a.get('opens')}) in evening — check closing time."))
                except Exception: pass
                if a["name"] in seen: conflicts.append(dict(type="duplicate",severity="medium",day=d["day"],message=f"{a['name']} appears on Day {seen[a['name']]} and Day {d['day']}."))
                seen[a["name"]]=d["day"]
    if not conflicts: conflicts.append(dict(type="none",severity="info",day=None,message="No scheduling conflicts detected by the itinerary optimizer."))
    return conflicts

# ---------------- Budget v2 ----------------
def budget_v2(req, dest, transport, hotel):
    trav=req["travellers"]; nights=req["days"]; rooms=max(1,(trav+1)//2)
    hotels=hotels_for(dest)
    def hp(cat):
        h=next((x for x in hotels if x["category"]==cat),hotel); return h["price_per_night_inr"]
    cheap_t=min(transport_options(req.get("origin","Delhi"),dest), key=lambda o:o["price_per_person_inr"])
    def calc(hotel_price, food_mult, t_opt, act_share):
        trans=t_opt["price_per_person_inr"] if t_opt.get("per_vehicle") else t_opt["price_per_person_inr"]*trav
        accom=int(hotel_price*nights*rooms); food=int(dest["food_day"]*food_mult*nights*trav)
        sight=int(sum(a[4] for a in dest["attractions"][:6])*act_share*trav + 600*nights*trav)
        activ=int(1500*nights*trav*act_share)
        sub=trans+accom+food+sight+activ
        shopping=int(sub*0.04); emergency=int(sub*0.07); misc=int(sub*0.05)
        total=int(sub+shopping+emergency+misc)
        return dict(transport_inr=int(trans),accommodation_inr=accom,food_inr=food,sightseeing_inr=sight,
            activities_inr=activ,shopping_inr=shopping,emergency_reserve_inr=emergency,miscellaneous_inr=misc,
            total_inr=total,per_person_inr=int(total/trav),per_day_inr=int(total/nights),
            daily_spending_limit_per_person_inr=int(total/nights/trav),
            budget_utilisation_pct=round(total/req["budget"]*100,1))
    return {
      "Economy Plan": calc(hp("budget"),0.8,cheap_t,0.6),
      "Balanced Plan": calc(hotel["price_per_night_inr"],1.0,transport,1.0),
      "Premium Plan": calc(hp("premium"),1.5,transport,1.3),
      "_formula":"Subtotal(transport+accommodation+food+sightseeing+activities) + shopping 4% + emergency reserve 7% + miscellaneous 5%",
      "_note":"v2 plans include shopping & emergency reserve lines (v1 Balanced plan in budget_plans is unchanged for backward compatibility)."}

def budget_adjustment(req, dest, current_plan, target_budget):
    """Rank concrete savings levers with computed amounts (no fabricated numbers)."""
    over=current_plan["total_inr"]-target_budget
    hotels=hotels_for(dest)
    opts=transport_options(req.get("origin","Delhi"),dest) if dest else []
    levers=[]
    if over<=0:
        return dict(over_by_inr=0, within_budget=True, suggestions=[f"Already within target by ₹{-over}. You can upgrade hotel/activities or keep it as contingency."], levers=[])
    # hotel downgrade saving (approx from current balanced accommodation)
    mid=next((h for h in hotels if h["category"]=="mid"),None); bud=next((h for h in hotels if h["category"]=="budget"),None)
    if mid and bud:
        save=(mid["price_per_night_inr"]-bud["price_per_night_inr"])*req["days"]*max(1,(req["travellers"]+1)//2)
        if save>0: levers.append(dict(action=f"Downgrade hotel mid→budget ({bud['name']}, estimated)",saving_inr=int(save)))
    if opts:
        cheapest=opts[0]
        levers.append(dict(action=f"Switch to cheapest transport ({cheapest['mode']}, estimated ₹{cheapest['price_per_person_inr']}/person)",saving_inr=0,note="Compare in Transport Explorer — saving depends on your current mode."))
    food_cut=int(current_plan.get("food_inr",0)*0.2)
    levers.append(dict(action="Trim food spend ~20% (more local eateries, one less paid meal/day)",saving_inr=food_cut))
    act_cut=int(current_plan.get("activities_inr",0)*0.5)
    levers.append(dict(action="Make half the paid activities optional/free alternatives",saving_inr=act_cut))
    levers.sort(key=lambda x:-x.get("saving_inr",0))
    sugg=[f"Over target by ₹{over}. Apply levers in order until savings ≥ ₹{over}:"]
    cum=0
    for l in levers:
        sugg.append(f"{l['action']} → saves ~₹{l.get('saving_inr',0)}")
        cum+=l.get("saving_inr",0)
        if cum>=over: break
    if cum<over: sugg.append(f"Levers cover ~₹{cum}; remaining ₹{over-cum} needs one fewer day/night or a cheaper destination.")
    return dict(over_by_inr=int(over), within_budget=False, levers=levers, suggestions=sugg)

# ---------------- Companion (context-aware) ----------------
def companion_answer(message, trip_result, trip_request, expenses=None):
    m=message.lower(); dest_name=(trip_result or {}).get("destination",{}).get("name","your trip")
    itin=(trip_result or {}).get("itinerary",[]) or []
    bal=((trip_result or {}).get("budget_plans") or {}).get("plans",{}).get("Balanced Travel Plan") or {}
    spent=sum(e.get("amount_inr",0) for e in (expenses or []))
    def out(intent,answer): return dict(intent=intent, answer=answer, context_destination=dest_name)
    if any(w in m for w in ("tomorrow","next day")):
        d=itin[1] if len(itin)>1 else (itin[0] if itin else None)
        if d: return out("tomorrow_plans", f"Tomorrow (Day {d['day']}) in {dest_name}: " + (", ".join(a["name"] for a in d["all_attractions"]) or "free/buffer day — add an alternative from the itinerary page."))
        return out("tomorrow_plans","No itinerary loaded yet — generate a plan first.")
    if "remaining" in m or ("budget" in m and "left" in m):
        planned=bal.get("total_inr"); 
        if planned and trip_request: return out("remaining_budget", f"User budget ₹{trip_request.get('budget'):,}. Balanced plan estimates ₹{planned:,} leaving ₹{trip_request['budget']-planned:,}. Tracked expenses so far: ₹{spent:,}.")
        return out("remaining_budget","No budget-loaded trip found. Generate a plan, then ask me again.")
    if "spent" in m or "expense" in m:
        return out("expenses", f"You have tracked ₹{spent:,} in expenses for this trip across {len(expenses or [])} entries. Add more in the Expense Tracker.")
    if "restaurant" in m or "eat" in m or "food" in m:
        foods=(trip_result or {}).get("food_recommendations") or []
        return out("restaurants", "Near your hotel: " + ("; ".join(f"{r['name']} (~₹{r['avg_cost_per_person_inr']}/person, {r['distance_from_hotel_km']} km)" for r in foods[:3]) or "no food data in this plan"))
    if "replace" in m or "alternative" in m or "instead" in m:
        alts=(trip_result or {}).get("alternatives") or []
        return out("replace_activity", "Alternatives you can swap in (Planner page has one-click add): " + (", ".join(a["name"] for a in alts) or "none queued"))
    if "pack" in m:
        w=(trip_result or {}).get("weather") or {}
        return out("packing", f"Packing for {dest_name}: comfortable layers for ~{w.get('current_temperature_c') or w.get('typical_temperature_c') or 'seasonal'}°C, sunscreen, power bank, medicines, ID copies, and activity gear for your booked activities (check each day's tags).")
    if "rain" in m or "weather" in m:
        w=(trip_result or {}).get("weather") or {}; indoor=[a["name"] for d in itin for a in d["all_attractions"] if a.get("tag") in("museum","food","culture")]
        return out("weather_rain", f"Weather ({w.get('source','KB')}): {w.get('note','')}\nIndoor-leaning alternatives in your plan: {', '.join(indoor[:4]) or 'museum/cafe blocks — see Risk recommendations.'}")
    mw=re.search(r"(?:within|under|below)\s*(?:₹|rs\.?)?\s*([\d,]{3,})", m)
    if mw:
        cap=int(mw.group(1).replace(",",""))
        names=[a["name"] for d in itin for a in d["all_attractions"] if a.get("ticket_cost_inr",999999)<=cap]
        return out("under_budget_activities", f"Activities in your {dest_name} itinerary costing ≤ ₹{cap}: {', '.join(names[:8]) or 'none — free-entry spots are marked ₹0 in the full KB list.'}")
    if "route" in m:
        sa=(trip_result or {}).get("search_analysis") or {}
        return out("route", f"Route comparison from the search engine: A* direct leg {sa.get('astar',{}).get('cost_km')} km; Hill-Climbing full tour {sa.get('hill_climbing',{}).get('cost_km')} km; Beam Search tour {sa.get('beam',{}).get('cost_km')} km. Beam/Hill orderings are already applied in your itinerary.")
    if "hotel" in m:
        h=(trip_result or {}).get("selected_hotel") or {}
        return out("hotel", f"Selected hotel: {h.get('name')} (~₹{h.get('price_per_night_inr','?')}/night, estimated) — other estimates are in the Hotel Finder.")
    return out("general", f"I can help with this {dest_name} trip: ask about tomorrow's plan, remaining budget, restaurants near your hotel, replacing “…activity” (just say 'replace'), what to pack, rainy-day alternatives, or 'places within ₹1,000'.")

# ---------------- Group settlement ----------------
def settle(expenses):
    balances={}
    for e in expenses:
        amt=e["amount_inr"]; members=e.get("split_among") or []
        if not members: continue
        share=amt/len(members)
        balances[e["paid_by"]]=balances.get(e["paid_by"],0)+amt
        for mb in members: balances[mb]=balances.get(mb,0)-share
    debtors=sorted([(k,-v) for k,v in balances.items() if v<-0.01])
    creditors=sorted([(k,v) for k,v in balances.items() if v>0.01],reverse=True)
    transfers=[]; debtors=[list(x) for x in debtors]; creditors=[list(x) for x in creditors]
    i=j=0
    while i<len(debtors) and j<len(creditors):
        pay=min(debtors[i][1],creditors[j][1])
        if pay>0.01: transfers.append(dict(from_=debtors[i][0],to=creditors[j][0],amount_inr=round(pay)))
        debtors[i][1]-=pay; creditors[j][1]-=pay
        if debtors[i][1]<=0.01: i+=1
        if creditors[j][1]<=0.01: j+=1
    return dict(balances_inr={k:round(v) for k,v in balances.items()}, transfers=transfers)

def group_conflicts(members, preferences):
    by_member={p["member_id"]:p for p in preferences}
    conflicts=[]; all_interests=set()
    for p in preferences: all_interests |= set(p.get("interests",[]))
    for p in preferences:
        missing=all_interests-set(p.get("interests",[]))
        if len(preferences)>1 and missing: conflicts.append(dict(member=p["member_id"], issue=f"Not interested in: {', '.join(sorted(missing))}", compromise="Schedule those as optional parallel blocks; core days follow the majority vote."))
    budgets=[p.get("budget_share_inr") for p in preferences if p.get("budget_share_inr")]
    if budgets and max(budgets)-min(budgets)>10000:
        conflicts.append(dict(member="group",issue="Individual budget shares differ by >₹10,000",compromise="Use the Balanced plan as base and let members opt into premium add-ons individually."))
    return conflicts or [dict(member="group",issue="No major preference conflicts detected",compromise="Proceed with top-voted options.")]

def currency_convert(amount, frm, to):
    try:
        with urllib.request.urlopen(f"https://open.er-api.com/v6/latest/{frm.upper()}",timeout=5) as r: data=json.load(r)
        rate=data["rates"][to.upper()]; return dict(source="ExchangeRate-API (open.er-api.com, live)",is_estimated=False,fetched_at=_now(),amount=amount,from_=frm.upper(),to=to.upper(),rate=round(rate,4),result=round(amount*rate,2))
    except Exception as e:
        return dict(source="unavailable",is_estimated=True,error=f"{type(e).__name__}: {e}",note="Live conversion failed — no rate fabricated. Retry shortly.")

def enrich_plan(req, dest, transport, hotel, base_result):
    """Add v2 fields to coordinator output without altering v1 fields."""
    from .bayesian import risk_report as _rr
    weather=weather_for(dest, req.get("start_date"))
    foods=restaurants_for(dest, hotel, req.get("food_preference"))
    risk=base_result.get("risk_analysis") or _rr(default_evidence(req.get("_month"),dest["best_months"],transport["mode"],req["budget"]/max(1,req["travellers"])))
    conflicts=detect_conflicts(base_result.get("itinerary",[]), req)
    agents=[
      dict(agent="Master Travel Planning Agent",task="Validate & combine all specialist outputs",status="completed",findings=f"Destination {dest['name']}, {transport['mode']}, hotel {hotel['name']}"),
      dict(agent="Destination Research Agent",task="Rank destinations (KB frames + scoring)",status="completed",findings=f"Top: {base_result['ranked_destinations'][0]['name']}"),
      dict(agent="Transportation Research Agent",task="Compare modes by haversine distance (estimates)",status="completed",findings=f"{len(base_result['transport_options'])} options compared"),
      dict(agent="Hotel Discovery Agent",task="Compare tier/rating/amenities (estimates)",status="completed",findings=f"{len(base_result['hotels'])} sample hotels"),
      dict(agent="Itinerary Optimization Agent",task="Hill-climbing order + conflict detection",status="completed",findings=f"{len(conflicts)} conflict(s) flagged"),
      dict(agent="Budget Management Agent",task="Economy/Balanced/Premium + reserves",status="completed",findings="See budget_v2"),
      dict(agent="Weather Intelligence Agent",task="Live forecast or seasonal estimate",status="completed",findings=weather.get("source"),recommendations=[weather.get("note","")]),
      dict(agent="Food & Restaurant Agent",task="Rank restaurants by distance to hotel",status="completed",findings=f"{len(foods)} KB listings"),
      dict(agent="Travel Safety Agent",task="KB safety rules + Bayesian risk",status="completed",findings=risk.get("risk_level")+" risk"),
      dict(agent="Travel Assistant Agent",task="Context-aware help in Companion page",status="completed",findings="Ready — ask about tomorrow, budget, food, packing, rain"),
    ]
    return dict(weather=weather, food_recommendations=foods, safety=safety_advice(dest,req,risk),
                itinerary_conflicts=conflicts, budget_v2=budget_v2(req,dest,transport,hotel),
                agent_activity=agents)
