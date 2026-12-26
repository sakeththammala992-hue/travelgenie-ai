import urllib.request, json, time, mimetypes, uuid
B='http://127.0.0.1:8027'
def req(method,p,obj=None,raw=None,headers=None):
    data=raw if raw is not None else (json.dumps(obj).encode() if obj is not None else None)
    r=urllib.request.Request(B+p,data=data,method=method,headers=headers or ({'Content-Type':'application/json'} if obj is not None else {}))
    with urllib.request.urlopen(r,timeout=90) as resp:
        b=resp.read(); return json.loads(b) if b else {}
def post(p,o): return req('POST',p,o)
def get(p): return req('GET',p)

print('HEALTH', get('/api/health')['status'])
# NL parse example from spec
nl=post('/api/planner/autonomous',{"text":"I want to travel from Hyderabad to Goa for 5 days with 3 friends. Our total budget is ₹40,000. We prefer beaches, adventure activities, affordable hotels, and good restaurants."})
print('NL needs_info', nl.get('needs_info'), 'dest', nl.get('destination',{}).get('name'), 'parsed', {k:nl['parsed'][k] for k in ('origin','days','travellers','budget','hotel_category') if k in nl.get('parsed',{})})
print('NL budget_v2', {k:v['total_inr'] for k,v in nl.get('budget_v2',{}).items() if isinstance(v,dict) and 'total_inr' in v})
print('NL weather', nl.get('weather',{}).get('source'), nl.get('weather',{}).get('is_estimated'))
print('NL agents', len(nl.get('agent_activity',[])), 'conflicts', nl.get('itinerary_conflicts'))
trip_id=nl['trip_id']
# missing info
miss=post('/api/planner/autonomous',{"text":"I want to travel somewhere nice"})
print('MISSING', miss.get('needs_info'), miss.get('follow_up_questions'))
# companion
for q in ['What should I visit tomorrow?','How much budget is remaining?','Which restaurant is near my hotel?','What should I pack?','What if it rains?','Suggest places within ₹1000']:
    print('COMPANION', q, '->', post('/api/companion/ask',{"message":q,"trip_id":trip_id})['answer'][:110])
# budget adjust (force over)
adj=post('/api/budget/adjust',{"trip_id":trip_id,"target_budget":20000})
print('ADJUST within', adj['within_budget'], 'over', adj['over_by_inr'], adj['suggestions'][:2])
# alerts
print('ALERTS', [(a['type'],a['severity']) for a in get(f'/api/alerts?trip_id={trip_id}')['alerts']])
# weather + currency (live APIs)
w=get('/api/weather?destination_id=goa'); print('WEATHER_API', w.get('source'), w.get('is_estimated'), w.get('current_temperature_c'))
c=get('/api/currency/convert?amount=100&frm=USD&to=INR'); print('CURRENCY', c.get('source'), c.get('result'))
# preferences/memory
post('/api/preferences',{"user_id":"demo@travelgenie.ai","preferences":{"hotel_category":"budget","preferred_transport":"Train","interests":["beach","food"]}})
print('PREFS', get('/api/preferences/demo@travelgenie.ai')['preferences'])
# group flow
g=post('/api/groups',{"name":"Goa Trip","owner_id":"demo@travelgenie.ai"}); gid=g['_id']
m1=post(f'/api/groups/{gid}/members',{"name":"Asha"}); m2=post(f'/api/groups/{gid}/members',{"name":"Ravi"})
post(f'/api/groups/{gid}/preferences',{"member_id":m1['id'],"interests":["beach","adventure"],"budget_share_inr":10000})
post(f'/api/groups/{gid}/preferences',{"member_id":m2['id'],"interests":["food","heritage"],"budget_share_inr":30000})
post(f'/api/groups/{gid}/votes',{"member_id":m1['id'],"item_type":"destination","item_id":"goa","vote":1})
ex=post(f'/api/groups/{gid}/expenses',{"title":"Hotel advance","amount_inr":9000,"paid_by":m1['name'],"split_among":[m1['name'],m2['name']]})
gg=get(f'/api/groups/{gid}'); print('GROUP tally', gg['vote_tally'], 'settlement', gg['settlement'], 'conflicts', len(gg['conflicts']))
# expenses + reviews
post('/api/expenses',{"trip_id":trip_id,"category":"Food","amount_inr":1200,"note":"Lunch"})
print('EXPENSES', get(f'/api/expenses?trip_id={trip_id}')['total_tracked_inr'])
post('/api/reviews',{"destination_id":"goa","rating":5,"comment":"Great beaches","hotel_name":"LakeView"})
print('REVIEWS', get('/api/reviews?destination_id=goa')['average_rating'])
# document upload (txt) + ask
boundary='----tg'+uuid.uuid4().hex
body=(f'--{boundary}\r\nContent-Disposition: form-data; name="owner_id"\r\n\r\ndemo@travelgenie.ai\r\n--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="ticket.txt"\r\nContent-Type: text/plain\r\n\r\nFlight HYD to GOA on 2026-12-28 at 07:30. Booking PNR ABC123. Hotel LakeView check-in 12:00.\r\n--{boundary}--\r\n').encode()
up=req('POST','/api/documents/upload',raw=body,headers={'Content-Type':f'multipart/form-data; boundary={boundary}'})
print('DOC UPLOAD', up.get('filename'), up.get('chars_extracted'))
print('DOC ASK', post(f"/api/documents/{up['_id']}/ask",{"question":"What is the flight time and PNR?"})['chunks'][:1])
# replan with tighter budget
rp=post(f'/api/trips/{trip_id}/replan',{"changes":{"budget":30000,"days":3}})
print('REPLAN', rp['replan_analysis']['changed_requirements'], rp['destination']['name'], rp['budget_plans']['plans']['Balanced Travel Plan']['total_inr'])
# regression: normal plan still works + v2 fields
plan=post('/api/trips/plan',{"origin":"Delhi","days":4,"travellers":2,"budget":80000,"traveller_type":"family","interests":["heritage"],"start_date":"2026-12-20"})
print('REGRESSION plan', plan['destination']['name'], 'v2' in str(plan.get('budget_v2')), plan['budget_v2']['Balanced Plan']['total_inr'], len(plan['agent_activity']))
print('ALL_V2_OK')
