"""TravelGenie v4 (Top-6 upgrade):
1 Live prices - Amadeus/SerpApi if keys configured, else keyless-live OpenStreetMap hotels + labelled flight estimates
2 Real routes - OSRM (keyless live routing)
3 Calendar .ics + share links (routes in main)
4 Background jobs - watcher/weather checks + SMTP email queue (thread, manual trigger)
6 Booking deep links (partner search URLs - prices shown on partner site, not fabricated here)"""
import os, json, urllib.request, urllib.parse, smtplib, threading, time
from datetime import datetime, timezone, timedelta
from email.message import EmailMessage
from ..data import DESTINATIONS, ORIGINS, hotels_for, transport_options, haversine

def _now(): return datetime.now(timezone.utc).isoformat()
def _get_json(url, timeout=20, headers=None):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "TravelGenieAI/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)

# ---------- 2. Real routing (OSRM) ----------
def real_route(points_latlng):
    """points: [(lat,lng),...] -> OSRM driving route with geojson geometry."""
    if len(points_latlng) < 2:
        return {"source": "OSRM", "is_estimated": False, "points": len(points_latlng), "note": "Need at least 2 points."}
    coords = ";".join(f"{lng},{lat}" for lat, lng in points_latlng)
    url = f"https://router.project-osrm.org/route/v1/driving/{coords}?overview=full&geometries=geojson"
    try:
        d = _get_json(url, timeout=20)
        route = d["routes"][0]
        geom = [[lat, lng] for lng, lat in route["geometry"]["coordinates"]]
        return {"source": "OSRM (live routing, router.project-osrm.org)", "is_estimated": False, "fetched_at": _now(),
                "distance_km": round(route["distance"] / 1000, 1), "duration_hours": round(route["duration"] / 3600, 2),
                "geometry_latlng": geom, "note": "Real road route from OSRM for the given waypoints (order preserved)."}
    except Exception as e:
        total = sum(haversine(points_latlng[i], points_latlng[i + 1]) for i in range(len(points_latlng) - 1))
        return {"source": "Haversine fallback (OSRM unavailable)", "is_estimated": True, "fetched_at": _now(),
                "distance_km": round(total, 1), "duration_hours": None, "geometry_latlng": [list(p) for p in points_latlng],
                "note": f"OSRM failed ({type(e).__name__}); straight-line estimate shown instead - not a road route."}

# ---------- 1. Live hotels (OSM Overpass, keyless) + flights (key-gated) ----------
def live_hotels_osm(dest, radius_m=10000, limit=12):
    q = f'[out:json][timeout:20];node["tourism"~"hotel|guest_house|hostel"](around:{radius_m},{dest["lat"]},{dest["lng"]});out body {limit * 2};'
    url = "https://overpass-api.de/api/interpreter?data=" + urllib.parse.quote(q)
    try:
        d = _get_json(url, timeout=30)
        rows = []
        for el in d.get("elements", []):
            t = el.get("tags", {})
            if not t.get("name"):
                continue
            rows.append({
                "name": t["name"], "lat": el["lat"], "lng": el["lon"],
                "website": t.get("website") or t.get("url"), "phone": t.get("phone") or t.get("contact:phone"),
                "stars": t.get("stars"), "internet": t.get("internet_access"),
                "distance_from_destination_center_km": round(haversine((dest["lat"], dest["lng"]), (el["lat"], el["lon"])), 2),
                "price": None, "price_note": "OSM POI listing - no price data; check the hotel website / booking partner for live rates."})
            if len(rows) >= limit:
                break
        return {"source": "OpenStreetMap / Overpass (live POI data)", "is_estimated": False, "fetched_at": _now(),
                "destination": dest["name"], "hotels": rows,
                "note": "Real hotels mapped in OpenStreetMap near the destination centre. Prices are NOT in OSM - use booking links for live rates."}
    except Exception as e:
        return {"source": "unavailable", "is_estimated": True, "fetched_at": _now(), "destination": dest["name"], "hotels": [],
                "note": f"Overpass lookup failed ({type(e).__name__}). Use the estimated hotel list in Hotel Finder (labelled estimates)."}

def live_flights(origin_city, dest, date_str=None):
    """Amadeus (sandbox/prod with keys) -> SerpApi (with key) -> labelled estimate + search link."""
    cid, sec = os.getenv("AMADEUS_CLIENT_ID", ""), os.getenv("AMADEUS_CLIENT_SECRET", "")
    codes = {"Delhi": "DEL", "Mumbai": "BOM", "Bengaluru": "BLR", "Chennai": "MAA", "Hyderabad": "HYD", "Kolkata": "CCU",
             "Ahmedabad": "AMD", "Pune": "PNQ", "Jaipur": "JAI", "Goa": "GOI", "Paris": "CDG", "Dubai": "DXB", "Kyoto": "UKY"}
    o_code, d_code = codes.get(origin_city), codes.get(dest["name"].split(" ")[0])
    if cid and sec and o_code and d_code:
        try:
            base = os.getenv("AMADEUS_BASE", "https://test.api.amadeus.com")
            tok_req = urllib.request.Request(base + "/v1/security/oauth2/token",
                data=urllib.parse.urlencode({"grant_type": "client_credentials", "client_id": cid, "client_secret": sec}).encode(),
                headers={"Content-Type": "application/x-www-form-urlencoded"})
            with urllib.request.urlopen(tok_req, timeout=15) as r:
                token = json.load(r)["access_token"]
            dep_date = date_str or (datetime.now(timezone.utc).date() + timedelta(days=7)).isoformat()
            qs = urllib.parse.urlencode({"originLocationCode": o_code, "destinationLocationCode": d_code,
                                          "departureDate": dep_date, "adults": 1, "max": 5})
            d = _get_json(base + "/v2/shopping/flight-offers?" + qs, timeout=20,
                          headers={"Authorization": f"Bearer {token}", "User-Agent": "TravelGenieAI/1.0"})
            offers = []
            for o in d.get("data", [])[:5]:
                offers.append({"price_total": o["price"]["total"], "currency": o["price"]["currency"],
                               "validating_airline": (o.get("validatingAirlineCodes") or [None])[0],
                               "duration": o["itineraries"][0]["duration"] if o.get("itineraries") else None})
            return {"source": "Amadeus Flight Offers (live API)", "is_estimated": False, "fetched_at": _now(),
                    "origin": origin_city, "destination": dest["name"], "departure_date": dep_date, "offers": offers}
        except Exception as e:
            return {"source": "Amadeus failed - estimate fallback", "is_estimated": True, "fetched_at": _now(),
                    "note": f"{type(e).__name__}: {e}", "estimate": _flight_estimate(origin_city, dest)}
    serp = os.getenv("SERPAPI_KEY", "")
    if serp and o_code and d_code:
        try:
            qs = urllib.parse.urlencode({"engine": "google_flights", "departure_id": o_code, "arrival_id": d_code,
                                          "type": "2", "api_key": serp,
                                          "departure_date": date_str or (datetime.now(timezone.utc).date() + timedelta(days=7)).isoformat()})
            d = _get_json("https://serpapi.com/search.json?" + qs, timeout=20)
            offers = [{"price": f.get("price"), "airline": f.get("airline"), "duration_min": f.get("duration")} for f in (d.get("best_flights") or [])[:5]]
            return {"source": "SerpApi Google Flights (live API)", "is_estimated": False, "fetched_at": _now(),
                    "origin": origin_city, "destination": dest["name"], "offers": offers}
        except Exception as e:
            return {"source": "SerpApi failed - estimate fallback", "is_estimated": True, "fetched_at": _now(),
                    "note": f"{type(e).__name__}: {e}", "estimate": _flight_estimate(origin_city, dest)}
    return {"source": "Distance-based estimate (set AMADEUS_CLIENT_ID/SECRET or SERPAPI_KEY in backend .env for live fares)",
            "is_estimated": True, "fetched_at": _now(), "origin": origin_city, "destination": dest["name"],
            "estimate": _flight_estimate(origin_city, dest),
            "note": "No live flight-pricing key is configured on this server, so no fare is presented as live. Use the Google Flights booking link for real prices."}

def _flight_estimate(origin_city, dest):
    opts = transport_options(origin_city, dest)
    fl = next((o for o in opts if o["mode"] == "Flight"), None)
    return fl

# ---------- 6. Booking deep links ----------
AIRPORTS = {"Delhi": "DEL", "Mumbai": "BOM", "Bengaluru": "BLR", "Chennai": "MAA", "Hyderabad": "HYD", "Kolkata": "CCU",
            "Jaipur": "JAI", "Goa": "GOI", "Manali": "SLV", "Paris": "CDG", "Dubai": "DXB", "Bali": "DPS", "Maldives": "MLE"}

def booking_links(origin_city, dest, hotel_name=None, checkin=None, adults=2):
    dest_name = dest["name"]
    q = lambda s: urllib.parse.quote_plus(s)
    links = [
        {"provider": "Booking.com (hotels)", "url": f"https://www.booking.com/searchresults.en.html?ss={q(dest_name + (' ' + hotel_name if hotel_name else ''))}",
         "note": "Live prices & availability on Booking.com"},
        {"provider": "Google Hotels", "url": f"https://www.google.com/travel/hotels?q={q(dest_name + ' hotels' + (' ' + hotel_name if hotel_name else ''))}",
         "note": "Compare live hotel prices on Google Travel"},
        {"provider": "Google Flights", "url": f"https://www.google.com/travel/flights?q={q(f'flights from {origin_city} to {dest_name}')}",
         "note": "Live flight prices on Google Flights"},
    ]
    oc, dc = AIRPORTS.get(origin_city), AIRPORTS.get(dest_name.split(" ")[0])
    if oc and dc:
        links.append({"provider": "MakeMyTrip (flights)", "url": f"https://www.makemytrip.com/flight/search?tripType=O&origin={oc}&destination={dc}&departureDate={checkin or ''}",
                      "note": "Live fares on MakeMyTrip (exact dates set there)"})
        links.append({"provider": "Skyscanner (flights)", "url": f"https://www.skyscanner.co.in/transport/flights/{oc.lower()}/{dc.lower()}/",
                      "note": "Live fares on Skyscanner"})
    return {"destination": dest_name, "origin": origin_city, "hotel": hotel_name, "links": links,
            "fetched_at": _now(), "note": "Partner search links open the provider site with your trip pre-filled; book & pay there. TravelGenie does not take payment."}

# ---------- 3. Calendar (.ics) ----------
def build_ics(trip):
    req, res = trip["request"], trip["result"]
    try:
        start = datetime.strptime(req.get("start_date") or "2026-12-28", "%Y-%m-%d").date()
    except Exception:
        start = datetime.now(timezone.utc).date()
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//TravelGenie AI//EN", "CALSCALE:GREGORIAN"]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for d in res.get("itinerary", []):
        day_date = start + timedelta(days=int(d["day"]) - 1)
        for slot, hour in (("Morning", 9), ("Afternoon", 13), ("Evening", 17)):
            acts = (d.get("slots") or {}).get(slot) or []
            if not acts:
                continue
            dt = day_date.strftime("%Y%m%d") + f"T{hour:02d}0000"
            summary = f"{slot}: " + ", ".join(a["name"] for a in acts)
            lines += ["BEGIN:VEVENT", f"UID:tg-{trip['_id']}-d{d['day']}-{slot}@travelgenie.ai", f"DTSTAMP:{stamp}",
                      f"DTSTART:{dt}", f"DTEND:{day_date.strftime('%Y%m%d')}T{hour+3:02d}0000",
                      f"SUMMARY:{summary.replace(',', ' ')}", f"LOCATION:{res['destination']['name']}", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines)

# ---------- 4. Background jobs + email ----------
def send_email(to_addr, subject, body):
    host = os.getenv("SMTP_HOST", "")
    if not host:
        return {"status": "queued_no_smtp", "reason": "SMTP_HOST not configured on server - email recorded in-app only (set SMTP_* env vars to send real mail)."}
    try:
        msg = EmailMessage(); msg["Subject"] = subject
        msg["From"] = os.getenv("SMTP_FROM", os.getenv("SMTP_USER", "alerts@travelgenie.local"))
        msg["To"] = to_addr; msg.set_content(body)
        with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587")), timeout=15) as s:
            s.starttls()
            if os.getenv("SMTP_USER"):
                s.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASS", ""))
            s.send_message(msg)
        return {"status": "sent", "to": to_addr}
    except Exception as e:
        return {"status": "failed", "reason": f"{type(e).__name__}: {e}"}

def run_background_checks(db):
    """One pass: re-check watchers vs estimates, queue emails on change/target. Returns summary."""
    summary = {"checked_watchers": 0, "alerts": [], "emails": []}
    alert_to = os.getenv("ALERT_EMAIL", "")
    for w in db.find("watchers"):
        summary["checked_watchers"] += 1
        dest = next((d for d in DESTINATIONS if d["id"] == w["destination_id"]), None)
        if not dest:
            continue
        if w["item_type"] == "hotel":
            h = next((x for x in hotels_for(dest) if x["name"] == w["item_name"]), hotels_for(dest)[0])
            current = h["price_per_night_inr"]
        else:
            o = next((x for x in transport_options("Delhi", dest) if x["mode"] == w["item_name"]), transport_options("Delhi", dest)[0])
            current = o["price_per_person_inr"]
        delta = current - w["baseline_price_inr"]
        target_hit = bool(w.get("target_price_inr") and current <= w["target_price_inr"])
        if delta != 0 or target_hit:
            text = (f"🎯 Target reached for {w['item_name']}: ₹{current:,} ≤ ₹{w['target_price_inr']:,}" if target_hit
                    else f"Price changed for {w['item_name']}: ₹{w['baseline_price_inr']:,} → ₹{current:,} ({'down' if delta<0 else 'up'} ₹{abs(delta):,})")
            summary["alerts"].append({"watcher_id": w["_id"], "message": text, "at": _now()})
            if alert_to:
                r = send_email(alert_to, "TravelGenie price alert", text)
                db.insert("email_log", {"to": alert_to, "subject": "TravelGenie price alert", "body": text, "result": r, "at": _now()})
                summary["emails"].append(r)
    return summary

_jobs_thread = None
def start_jobs_thread(db, interval_sec=None):
    global _jobs_thread
    if _jobs_thread and _jobs_thread.is_alive():
        return _jobs_thread
    interval = int(interval_sec or os.getenv("JOB_INTERVAL_SEC", "900"))
    def loop():
        while True:
            time.sleep(interval)
            try:
                run_background_checks(db)
            except Exception as e:
                print("background job error:", e)
    _jobs_thread = threading.Thread(target=loop, daemon=True, name="travelgenie-jobs")
    _jobs_thread.start()
    return _jobs_thread
