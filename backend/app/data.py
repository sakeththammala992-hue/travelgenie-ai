"""Knowledge sources: destination frames, origins, hotels, attractions.
Transport/hotel prices are ESTIMATES generated from distance & tier formulas
(labelled is_estimated=True) - not live availability/pricing."""
import math

ORIGINS = {
    "Delhi": (28.6139, 77.2090), "Mumbai": (19.0760, 72.8777),
    "Bengaluru": (12.9716, 77.5946), "Chennai": (13.0827, 80.2707),
    "Hyderabad": (17.3850, 78.4867), "Kolkata": (22.5726, 88.3639),
    "Ahmedabad": (23.0225, 72.5714), "Pune": (18.5204, 73.8567),
}

def haversine(a, b):
    R = 6371.0
    lat1, lon1, lat2, lon2 = map(math.radians, [a[0], a[1], b[0], b[1]])
    dlat, dlon = lat2 - lat1, lon2 - lon1
    h = math.sin(dlat/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2
    return 2 * R * math.asin(math.sqrt(h))

# id, name, country, lat, lng, categories, suitable_for, best_months, popularity(0-100),
# base_hotel_mid (per night INR), food_day (INR), attractions: name, lat,lng, hours_needed, ticket INR, open, tags, adventure_score
DESTINATIONS = [
 dict(id="jaipur", name="Jaipur", country="India", lat=26.9124, lng=75.7873, tier="mid",
   categories=["heritage","culture","shopping"], suitable_for=["family","couples","history","budget"],
   best_months=[10,11,12,1,2,3], popularity=88, base_hotel=2800, food_day=1500, temp=27,
   description="The Pink City - forts, palaces, bazaars and Rajasthani heritage.",
   attractions=[
     ("Amber Fort",26.9855,75.8513,3.0,100,"09:00","heritage"),("Hawa Mahal",26.9239,75.8267,1.0,50,"09:30","heritage"),
     ("City Palace",26.9257,75.8284,2.0,300,"09:30","heritage"),("Jantar Mantar",26.9249,75.8245,1.0,50,"09:00","science"),
     ("Nahargarh Fort",26.9374,75.8159,2.0,50,"09:30","viewpoint"),("Johari Bazaar",26.9228,75.8280,1.5,0,"10:00","shopping"),
     ("Jal Mahal",26.9530,75.8467,0.5,0,"09:00","viewpoint"),("Albert Hall Museum",26.9116,75.8201,1.5,40,"09:00","museum")]),
 dict(id="manali", name="Manali", country="India", lat=32.2396, lng=77.1887, tier="mid",
   categories=["mountains","adventure","nature"], suitable_for=["adventure","couples","friends","nature"],
   best_months=[3,4,5,6,10,11], popularity=90, base_hotel=3000, food_day=1400, temp=14,
   description="Himalayan adventure hub - snow, rafting, trekking and pine valleys.",
   attractions=[
     ("Rohtang Pass",32.4036,77.2423,4.0,500,"08:00","adventure"),("Solang Valley",32.3160,77.1625,3.0,800,"09:00","adventure"),
     ("Hidimba Temple",32.2455,77.1896,1.0,0,"08:00","heritage"),("Old Manali Cafes",32.2520,77.1850,2.0,1200,"09:00","food"),
     ("Jogini Falls",32.2140,77.1990,2.0,0,"08:30","nature"),("Manu Temple",32.2510,77.1860,0.5,0,"08:00","heritage"),
     ("Beas River Rafting",32.2800,77.1800,2.0,1500,"09:00","adventure"),("Mall Road",32.2396,77.1887,1.5,800,"10:00","shopping")]),
 dict(id="goa", name="Goa", country="India", lat=15.2993, lng=74.1240, tier="mid",
   categories=["beach","nightlife","culture"], suitable_for=["friends","couples","beach","family"],
   best_months=[11,12,1,2,3], popularity=94, base_hotel=3500, food_day=1800, temp=29,
   description="Sun, sand, Portuguese heritage, beaches and vibrant nightlife.",
   attractions=[
     ("Baga Beach",15.5550,73.7510,3.0,0,"09:00","beach"),("Calangute Beach",15.5440,73.7530,2.0,0,"09:00","beach"),
     ("Basilica of Bom Jesus",15.5009,73.9116,1.0,0,"09:00","heritage"),("Fort Aguada",15.4920,73.7740,1.5,0,"09:30","heritage"),
     ("Dudhsagar Falls",15.3144,74.0230,3.0,400,"08:00","nature"),("Anjuna Flea Market",15.5730,73.7430,2.0,0,"10:00","shopping"),
     ("Palolem Beach",15.0090,74.0230,3.0,0,"09:00","beach"),("Chapora Fort",15.6070,73.7380,1.5,0,"09:00","viewpoint")]),
 dict(id="alleppey", name="Alleppey (Alappuzha)", country="India", lat=9.4981, lng=76.3388, tier="mid",
   categories=["backwaters","nature","relaxation"], suitable_for=["family","couples","nature","relaxation"],
   best_months=[10,11,12,1,2,3], popularity=86, base_hotel=4000, food_day=1400, temp=28,
   description="Kerala backwaters, houseboats, canals and lush green serenity.",
   attractions=[
     ("Houseboat Cruise",9.4981,76.3388,6.0,8000,"09:00","nature"),("Alleppey Beach",9.4820,76.3250,2.0,0,"09:00","beach"),
     ("Krishnapuram Palace",9.1330,76.4600,1.5,20,"09:00","heritage"),("Pathiramanal Island",9.6210,76.3970,2.0,200,"08:30","nature"),
     ("Marari Beach",9.3750,76.3050,2.5,0,"09:00","beach"),("Revi Karunakaran Museum",9.4930,76.3500,1.0,100,"09:30","museum"),
     ("Vembanad Lake Sunset",9.5600,76.3700,1.5,300,"16:00","viewpoint"),("Kayaking Canal Trail",9.4800,76.3400,2.0,1200,"08:00","adventure")]),
 dict(id="ladakh", name="Leh-Ladakh", country="India", lat=34.1526, lng=77.5771, tier="premium",
   categories=["mountains","adventure","nature"], suitable_for=["adventure","friends","nature"],
   best_months=[5,6,7,8,9], popularity=92, base_hotel=4500, food_day=1600, temp=12,
   description="High-altitude desert, monasteries, Pangong Lake and extreme adventure.",
   attractions=[
     ("Pangong Lake",33.9800,78.5000,4.0,0,"08:00","nature"),("Thiksey Monastery",34.0580,77.6800,1.5,30,"08:00","heritage"),
     ("Magnetic Hill",34.2040,77.3310,1.0,0,"09:00","adventure"),("Nubra Valley",34.5000,77.5500,4.0,0,"08:00","nature"),
     ("Shanti Stupa",34.1750,77.5760,1.0,0,"08:00","heritage"),("Khardung La",34.2700,77.6000,2.0,0,"08:00","adventure"),
     ("Leh Palace",34.1660,77.5860,1.0,50,"09:00","heritage"),("Hemis Monastery",33.9100,77.7230,1.5,20,"08:00","heritage")]),
 dict(id="paris", name="Paris", country="France", lat=48.8566, lng=2.3522, tier="premium",
   categories=["culture","romance","heritage","shopping"], suitable_for=["couples","family","culture","luxury"],
   best_months=[4,5,6,9,10], popularity=98, base_hotel=14000, food_day=6000, temp=16,
   description="The City of Light - Eiffel Tower, art, fashion and romance.",
   attractions=[
     ("Eiffel Tower",48.8584,2.2945,2.5,2800,"09:00","heritage"),("Louvre Museum",48.8606,2.3376,4.0,2200,"09:00","museum"),
     ("Notre-Dame Cathedral",48.8530,2.3499,1.5,0,"08:30","heritage"),("Montmartre & Sacre-Coeur",48.8867,2.3431,2.0,0,"09:00","viewpoint"),
     ("Seine River Cruise",48.8560,2.3522,1.5,1500,"10:00","nature"),("Champs-Elysees",48.8698,2.3075,2.0,0,"10:00","shopping"),
     ("Musee d'Orsay",48.8600,2.3266,3.0,1600,"09:30","museum"),("Luxembourg Gardens",48.8462,2.3372,1.5,0,"08:00","nature")]),
 dict(id="bali", name="Bali", country="Indonesia", lat=-8.4095, lng=115.1889, tier="mid",
   categories=["beach","nature","culture","wellness"], suitable_for=["couples","friends","relaxation","beach"],
   best_months=[4,5,6,7,8,9], popularity=95, base_hotel=5000, food_day=2000, temp=29,
   description="Island of Gods - temples, rice terraces, beaches and wellness retreats.",
   attractions=[
     ("Uluwatu Temple",-8.8291,115.0849,2.0,600,"09:00","heritage"),("Tegallalang Rice Terrace",-8.4310,115.2790,2.0,200,"08:00","nature"),
     ("Kuta Beach",-8.7184,115.1695,2.5,0,"09:00","beach"),("Tanah Lot Temple",-8.6213,115.0868,1.5,500,"09:00","heritage"),
     ("Ubud Monkey Forest",-8.5195,115.2590,1.5,400,"08:30","nature"),("Mount Batur Sunrise Trek",-8.2420,115.3750,5.0,3500,"03:00","adventure"),
     ("Seminyak Beach",-8.6920,115.1610,2.0,0,"09:00","beach"),("Tirta Empul Temple",-8.4150,115.3150,1.5,300,"08:00","heritage")]),
 dict(id="dubai", name="Dubai", country="UAE", lat=25.2048, lng=55.2708, tier="premium",
   categories=["luxury","shopping","city","adventure"], suitable_for=["family","luxury","friends","shopping"],
   best_months=[11,12,1,2,3], popularity=93, base_hotel=11000, food_day=5500, temp=30,
   description="Futuristic skyline, desert safaris, mega malls and luxury experiences.",
   attractions=[
     ("Burj Khalifa",25.1972,55.2744,2.0,3500,"10:00","viewpoint"),("Dubai Mall",25.1951,55.2796,3.0,0,"10:00","shopping"),
     ("Desert Safari",25.1500,55.3500,5.0,4500,"15:00","adventure"),("Palm Jumeirah",25.1180,55.1390,2.0,0,"09:00","beach"),
     ("Dubai Creek Abra",25.2660,55.3000,1.0,100,"16:00","culture"),("Jumeirah Beach",25.2290,55.2710,2.0,0,"09:00","beach"),
     ("Museum of the Future",25.2210,55.3160,1.5,1500,"10:00","museum"),("Miracle Garden",25.0600,55.2440,2.0,2000,"09:00","nature")]),
 dict(id="kyoto", name="Kyoto", country="Japan", lat=35.0116, lng=135.7681, tier="premium",
   categories=["culture","heritage","nature"], suitable_for=["couples","culture","family"],
   best_months=[3,4,5,10,11], popularity=91, base_hotel=9500, food_day=5000, temp=18,
   description="Ancient temples, cherry blossoms, bamboo groves and Japanese tradition.",
   attractions=[
     ("Fushimi Inari Shrine",34.9671,135.7727,2.5,0,"08:00","heritage"),("Arashiyama Bamboo Grove",35.0094,135.6668,2.0,0,"08:00","nature"),
     ("Kinkaku-ji Temple",35.0394,135.7292,1.5,400,"09:00","heritage"),("Gion District",35.0037,135.7748,2.0,0,"17:00","culture"),
     ("Kiyomizu-dera",34.9949,135.7850,1.5,400,"08:30","heritage"),("Philosophers Path",35.0269,135.7953,1.5,0,"08:00","nature"),
     ("Nishiki Market",35.0050,135.7630,1.5,1500,"10:00","food"),("Sagano Scenic Railway",35.0200,135.7050,1.0,1000,"09:00","adventure")]),
 dict(id="udaipur", name="Udaipur", country="India", lat=24.5854, lng=73.7125, tier="mid",
   categories=["heritage","romance","culture"], suitable_for=["couples","family","history"],
   best_months=[10,11,12,1,2,3], popularity=84, base_hotel=3200, food_day=1400, temp=26,
   description="City of Lakes - palaces, boat rides and romantic sunset views.",
   attractions=[
     ("City Palace",24.5760,73.6840,2.5,300,"09:30","heritage"),("Lake Pichola Boat Ride",24.5750,73.6800,1.5,800,"09:00","nature"),
     ("Jagdish Temple",24.5800,73.6810,0.5,0,"08:00","heritage"),("Monsoon Palace",24.5910,73.6600,1.5,80,"09:00","viewpoint"),
     ("Saheliyon ki Bari",24.6010,73.6830,1.0,20,"09:00","nature"),("Fateh Sagar Lake",24.6000,73.6700,1.5,0,"09:00","nature"),
     ("Bagore Ki Haveli",24.5780,73.6830,1.0,100,"18:00","culture"),("Old City Bazaars",24.5820,73.6860,2.0,0,"10:00","shopping")]),
 dict(id="maldives", name="Maldives (Male)", country="Maldives", lat=4.1755, lng=73.5093, tier="luxury",
   categories=["beach","luxury","relaxation"], suitable_for=["couples","luxury","relaxation","beach"],
   best_months=[11,12,1,2,3,4], popularity=96, base_hotel=22000, food_day=8000, temp=30,
   description="Overwater villas, turquoise lagoons and ultimate island luxury.",
   attractions=[
     ("Overwater Villa Stay",4.3000,73.5100,8.0,30000,"09:00","beach"),("Male Fish Market",4.1770,73.5100,1.0,500,"08:00","culture"),
     ("Hulhumale Beach",4.2200,73.5400,2.5,0,"09:00","beach"),("Snorkelling Reef Trip",4.2500,73.5200,3.0,6000,"09:00","adventure"),
     ("National Museum",4.1730,73.5090,1.0,200,"09:00","museum"),("Sunset Dolphin Cruise",4.2000,73.5000,2.0,4000,"17:00","nature"),
     ("Sandbank Picnic",4.2800,73.5300,2.0,3000,"10:00","beach"),("Local Island Tour",4.2400,73.5150,2.0,2000,"09:00","culture")]),
 dict(id="rishikesh", name="Rishikesh", country="India", lat=30.0869, lng=78.2676, tier="budget",
   categories=["adventure","wellness","nature"], suitable_for=["adventure","friends","wellness"],
   best_months=[3,4,5,9,10,11], popularity=85, base_hotel=1800, food_day=1000, temp=24,
   description="Yoga capital, Ganga rafting, cliff jumping and spiritual retreats.",
   attractions=[
     ("Ganga Rafting",30.1300,78.2600,3.0,1800,"09:00","adventure"),("Laxman Jhula",30.1270,78.3170,1.0,0,"08:00","heritage"),
     ("Triveni Ghat Aarti",30.1000,78.2900,1.0,0,"18:00","culture"),("Beatles Ashram",30.1100,78.3000,1.5,600,"08:30","culture"),
     ("Cliff Jumping",30.1450,78.2500,2.0,1200,"10:00","adventure"),("Neelkanth Mahadev",30.0500,78.4200,2.0,0,"08:00","heritage"),
     ("Ganga Beach Cafe Trail",30.1150,78.3050,2.0,800,"09:00","food"),("Bungee Jumping",30.1600,78.2800,1.0,3500,"10:00","adventure")]),
]

TIER_MULT = {"budget":0.55, "mid":1.0, "premium":1.9, "luxury":3.4}
HOTEL_NAMES = {
 "budget":["Backpacker Nest","Traveller's Den Hostel","Budget Comfort Inn","Youth Stay Lodge"],
 "mid":["Grand Orchid Hotel","Comfort Heights","LakeView Residency","City Central Hotel"],
 "premium":["Royal Palm Resort","The Heritage Suites","Skyline Grand Hotel","Azure Bay Resort"],
 "luxury":["Palatial Luxury Resort","Five-Star Signature Hotel","Private Villa Retreat","Imperial Grand"]}

def hotels_for(dest, tier_pref=None):
    out=[]
    tiers = ["budget","mid","premium","luxury"] if not tier_pref else [tier_pref]
    for t in tiers:
        base = dest["base_hotel"] * TIER_MULT[t]
        rating = {"budget":3.4,"mid":4.1,"premium":4.6,"luxury":4.9}[t]
        for i,name in enumerate(HOTEL_NAMES[t]):
            price = round(base * (0.85 + i*0.12) / 10)*10
            out.append(dict(id=f"{dest['id']}-{t}-{i}", destination_id=dest["id"], destination=dest["name"],
                name=name, category=t, price_per_night_inr=price, rating=round(rating+ (i%3)*0.1,1),
                distance_to_center_km=round(0.6+i*1.4,1),
                amenities=["Free WiFi","Breakfast","AC","Parking"][:2+ (i%3)] + (["Pool","Spa"] if t in("premium","luxury") else []),
                lat=dest["lat"]+ (i-1.5)*0.02, lng=dest["lng"]+(i-1.5)*0.02,
                is_estimated=True, note="Estimated/sample price - not live availability"))
    return out

def transport_options(origin_city, dest):
    o = ORIGINS.get(origin_city) or next((v for k, v in ORIGINS.items() if k.lower() == (origin_city or "").lower()), None) or ORIGINS["Delhi"]
    d = haversine(o, (dest["lat"], dest["lng"]))
    opts=[]
    # flight: base 3000 + 4.5/km, 750 km/h + 1.5h overhead
    if d > 120:
        opts.append(dict(mode="Flight", price_per_person_inr=int(3200 + d*4.2), duration_hours=round(d/750+1.5,1),
            speed_kmh=750, departure="06:30 / 11:00 / 18:45 (sample)", arrival="vs schedule airline", comfort=5,
            co2_kg=int(d*0.15), is_estimated=True))
    if d > 80:
        opts.append(dict(mode="Train", price_per_person_inr=int(600 + d*1.1), duration_hours=round(d/65+1,1),
            speed_kmh=65, departure="Overnight / morning departures (sample)", arrival="Central station", comfort=3,
            co2_kg=int(d*0.04), is_estimated=True))
    opts.append(dict(mode="Bus", price_per_person_inr=int(350 + d*1.6), duration_hours=round(d/45+0.5,1),
        speed_kmh=45, departure="Frequent day/night buses (sample)", arrival="Bus terminal", comfort=2,
        co2_kg=int(d*0.06), is_estimated=True))
    opts.append(dict(mode="Private Car / Cab", price_per_person_inr=int(1800 + d*9), duration_hours=round(d/55,1),
        speed_kmh=55, departure="Door-to-door, on demand", arrival="Hotel drop", comfort=4,
        co2_kg=int(d*0.12), is_estimated=True, per_vehicle=True))
    for o2 in opts: o2["distance_km"]=round(d,1)
    return sorted(opts, key=lambda x:x["price_per_person_inr"])
