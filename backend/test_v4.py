import urllib.request, json
B='http://127.0.0.1:8027'
def get(p, raw=False):
    with urllib.request.urlopen(B+p, timeout=120) as r:
        b=r.read(); return b.decode() if raw else json.loads(b)
def post(p,o):
    req=urllib.request.Request(B+p,data=json.dumps(o).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=120) as r: return json.loads(r.read())

print('HEALTH', get('/api/health')['status'])
# 2 OSRM real route Delhi->Jaipur
route=get('/api/routes/route?points=28.6139,77.2090;26.9124,75.7873')
print('OSRM', route['source'][:30], route['distance_km'], route['duration_hours'], 'geom pts', len(route['geometry_latlng']))
# 1 live hotels (OSM) + flights (labelled)
lh=get('/api/live/hotels?destination_id=jaipur')
print('LIVE HOTELS', lh['source'][:40], 'count', len(lh['hotels']), lh['hotels'][0]['name'] if lh['hotels'] else '-')
lf=get('/api/live/flights?destination_id=goa&origin=Hyderabad')
print('LIVE FLIGHTS', lf['source'][:60], 'estimated', lf['is_estimated'])
lc=get('/api/live/check?destination_id=goa&origin=Hyderabad')
print('LIVE CHECK hotels', len(lc['hotels_live']['hotels']), 'booking links', len(lc['booking_links']['links']))
# 6 booking links
bl=get('/api/booking-links?destination_id=goa&origin=Hyderabad&hotel_name=Comfort%20Heights')
print('BOOKING LINKS', [(l['provider'], l['url'][:60]) for l in bl['links']])
# trip for calendar/share/jobs
plan=post('/api/trips/plan',{"origin":"Hyderabad","destination_id":"goa","days":3,"travellers":2,"budget":60000,"hotel_category":"mid","interests":["beach"],"start_date":"2026-12-28"})
tid=plan['trip_id']; print('TRIP', tid[:8], plan['destination']['name'])
ics=get(f'/api/trips/{tid}/calendar.ics', raw=True)
print('ICS', 'BEGIN:VCALENDAR' in ics, 'VEVENT count', ics.count('BEGIN:VEVENT'))
share=post(f'/api/trips/{tid}/share',{})
print('SHARE', share['share_path'])
pub=get(f"/api/share/{share['share_token']}")
print('SHARED VIEW', pub['destination']['name'], len(pub['itinerary']))
# 4 jobs
print('JOBS status before', {k:get('/api/jobs/status')[k] for k in ('thread_running','smtp_configured')})
jr=post('/api/jobs/run',{})
print('JOBS run checked', jr['checked_watchers'], 'alerts', len(jr['alerts']))
print('ALL_V4_OK')
