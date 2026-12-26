"""MODULE VI - Knowledge Representation & Reasoning.
Frames + semantic network ontology over destinations/attractions/hotels/transport."""
from ..data import DESTINATIONS, haversine, hotels_for

class TravelKB:
    def __init__(self):
        self.frames={}  # id -> frame dict (slots)
        self.relations=[]  # (subject, relation, object)
        for d in DESTINATIONS:
            self.frames[d["id"]]=dict(type="Destination", **{k:d[k] for k in ("name","country","lat","lng","categories","suitable_for","best_months","popularity","tier","description")},
                attractions=[{"name":a[0],"lat":a[1],"lng":a[2],"duration_hours":a[3],"ticket_cost_inr":a[4],"opens":a[5],"tag":a[6]} for a in d["attractions"]])
            for s in d["suitable_for"]: self.relations.append((d["id"],"suitableFor",s))
            for c in d["categories"]: self.relations.append((d["id"],"category",c))
            for a in d["attractions"]: self.relations.append((d["id"],"hasAttraction",a[0]))
            for h in hotels_for(d): self.relations.append((d["id"],"hasHotelSample",h["name"]+"|"+h["category"]))
        self.relations += [("Flight","transportModeFor","distance>120km"),("Train","transportModeFor","distance>80km"),
                           ("Bus","transportModeFor","short-distance"),("PrivateCar","transportModeFor","door-to-door")]

    def destinations_suitable_for(self, who):
        return [f["name"] for f in self.frames.values() if who in f["suitable_for"]]

    def adventure_attractions(self, dest_id=None):
        out=[]
        for f in self.frames.values():
            if dest_id and f["name"]!=dest_id and dest_id not in f["name"]: continue
            for a in f["attractions"]:
                if a["tag"] in ("adventure",): out.append(dict(destination=f["name"], **a))
        return out

    def hotels_near_attraction(self, attraction_name, within_km=5):
        for f in self.frames.values():
            for a in f["attractions"]:
                if attraction_name.lower() in a["name"].lower():
                    near=[]
                    for h in hotels_for(next(d for d in DESTINATIONS if d["name"]==f["name"])):
                        d=haversine((h["lat"],h["lng"]),(a["lat"],a["lng"]))
                        if d<=within_km: near.append(dict(hotel=h["name"],category=h["category"],distance_km=round(d,2),price=h["price_per_night_inr"]))
                    return dict(attraction=a["name"], destination=f["name"], hotels=sorted(near,key=lambda x:x["distance_km"]))
        return dict(error="Attraction not found in KB")

    def destinations_within_budget(self, budget_per_person, days=3):
        """Rule: est = hotel_mid*days + food*days + 4000 transport proxy + tickets/day*days <= budget_pp"""
        out=[]
        for d in DESTINATIONS:
            est=d["base_hotel"]*days + d["food_day"]*days + 6000 + 1200*days
            if est<=budget_per_person: out.append(dict(name=d["name"], estimated_per_person_inr=est))
        return sorted(out,key=lambda x:x["estimated_per_person_inr"])

    def query(self, question):
        q=question.lower(); reasoning=[]
        if "family" in q:
            r=self.destinations_suitable_for("family"); reasoning.append("Rule: Destination.suitableFor contains 'family' -> match frames")
            return dict(question=question, kb_type="Frame slots: suitable_for", reasoning=reasoning, answer=r)
        if "adventure" in q and "attraction" in q:
            r=self.adventure_attractions(); reasoning.append("Rule: hasAttraction.tag == 'adventure'")
            return dict(question=question, reasoning=reasoning, answer=r)
        if "hotel" in q and "near" in q:
            # crude name extraction: try every attraction name
            for f in self.frames.values():
                for a in f["attractions"]:
                    if a["name"].lower() in q:
                        return dict(question=question, reasoning=["Rule: haversine(hotel, attraction) <= 5km using KB coordinates"], answer=self.hotels_near_attraction(a["name"]))
            return dict(question=question, reasoning=["No attraction name recognised"], answer="Name an attraction e.g. 'hotels near Amber Fort'")
        if "budget" in q:
            return dict(question=question, reasoning=["Rule: estimated total (hotel+food+transport proxy+tickets) <= stated per-person budget"], answer=self.destinations_within_budget(60000))
        # generic semantic search
        hits=[f["name"] for f in self.frames.values() if any(w in (f["name"]+" "+" ".join(f["categories"])+" "+" ".join(f["suitable_for"])).lower() for w in q.split() if len(w)>3)]
        return dict(question=question, reasoning=["Semantic relations: category/suitableFor/hasAttraction matching query terms"], answer=hits or [f["name"] for f in self.frames.values()])

KB = TravelKB()
