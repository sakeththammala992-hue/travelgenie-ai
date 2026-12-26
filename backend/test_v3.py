import urllib.request, json, uuid, time
B='http://127.0.0.1:8027'
def req(method,p,obj=None,raw=None,headers=None):
    data=raw if raw is not None else (json.dumps(obj).encode() if obj is not None else None)
    r=urllib.request.Request(B+p,data=data,method=method,headers=headers or ({'Content-Type':'application/json'} if obj is not None else {}))
    with urllib.request.urlopen(r,timeout=120) as resp: return json.loads(resp.read())
def post(p,o): return req('POST',p,o)
def get(p): return req('GET',p)

# base trip
plan=post('/api/trips/plan',{"origin":"Hyderabad","destination_id":"goa","days":5,"travellers":4,"budget":40000,"hotel_category":"budget","interests":["beach","adventure"],"traveller_type":"friends","start_date":"2026-12-28"})
tid=plan['trip_id']; print('BASE', plan['destination']['name'], plan['budget_plans']['plans']['Balanced Travel Plan']['total_inr'])
# 1 simulate budget cut + fewer days (not saved)
sim=post('/api/simulate',{"trip_id":tid,"changes":{"budget":30000,"days":3}})
print('SIMULATE simulated',sim['simulated'],'saved',sim['saved'],'delta',sim['budget_delta_inr'],'new_bal',sim['budget_plans']['plans']['Balanced Travel Plan']['total_inr'])
# 2 compare 3 plans
comp=post('/api/plans/compare',{"origin":"Hyderabad","destination_id":"goa","days":5,"travellers":4,"budget":120000})
print('COMPARE', [(p['plan'],p['total_inr'],p['transport'],p['within_budget']) for p in comp['plans']])
# 3 auto-replan weather + budget
ar=post(f'/api/trips/{tid}/auto-replan',{"trigger":"weather"}); print('AUTOREPLAN weather', ar['replan']['changes'][:1], 'new trip', ar['trip_id'][:8])
arb=post(f'/api/trips/{tid}/auto-replan',{"trigger":"budget"}); print('AUTOREPLAN budget', arb['replan']['changes'])
# 4 solver accessibility
sol=post('/api/solver/solve',{"destination_id":"goa","days":3,"travellers":2,"budget":60000,"accessibility":True,"max_hours":6})
print('SOLVER feasible', sol['feasible'], 'excluded', sol['excluded_attractions'], 'tickets', sol['estimated_ticket_total_inr'])
# 5 packing + readiness
pk=post('/api/packing',{"destination_id":"goa","days":5,"activity_tags":["beach","adventure"]}); print('PACKING items', len(pk['items']), pk['sections'])
rd=get('/api/readiness?destination_id=paris'); print('READINESS paris intl', rd['international'], len(rd['checklist']))
# 6 eco + events
eco=get('/api/eco?destination_id=goa&origin=Hyderabad'); print('ECO greenest', eco['greenest']['mode'], eco['greenest']['co2_per_person_kg'],'kg')
ev=get('/api/events?destination_id=goa'); print('EVENTS goa', [e['name'] for e in ev['events']])
# 7 scam check
sc=post('/api/risk/check-offer',{"text":"Guaranteed 100% off luxury trip! Pay now via gift cards within 10 minutes, share OTP to confirm","claimed_price_inr":299,"destination_id":"goa"})
print('SCAM', sc['score'], sc['level'], [h['indicator'] for h in sc['indicators']][:3])
# 8 emergency + location consent
em=get('/api/safety/emergency?destination_id=goa'); print('EMERGENCY', em['numbers'])
try:
    req('POST','/api/safety/location',{"user_id":"demo@travelgenie.ai","lat":15.5,"lng":73.8,"consent":False}); print('LOCATION no-consent NOT blocked!')
except Exception as e: print('LOCATION no-consent blocked:', str(e)[:60])
loc=post('/api/safety/location',{"user_id":"demo@travelgenie.ai","lat":15.5,"lng":73.8,"consent":True}); print('LOCATION consented stored', bool(loc.get('_id')))
# 9 price watcher + observation
w=post('/api/watchers',{"item_type":"hotel","destination_id":"goa","item_name":"Comfort Heights","target_price_inr":999999})
print('WATCHER baseline', w['baseline_price_inr'])
chk=post(f"/api/watchers/{w['_id']}/check",{}); print('WATCH check delta', chk['delta_inr'], chk['source'])
obs=post(f"/api/watchers/{w['_id']}/check",{"price_inr":1500,"note":"saw on site"}); print('WATCH observation', obs['current_inr'], obs['alert'])
# 10 journal + bookings
j=post('/api/journal',{"trip_id":tid,"title":"Day 1 arrival","notes":"Great sunset","mood":"happy"}); print('JOURNAL', bool(j.get('_id')), len(get('/api/journal')))
bk=post('/api/bookings',{"trip_id":tid,"booking_type":"Hotel","provider":"Example Hotels (user-entered)","reference":"BK-123","amount_inr":5000,"cancellation_deadline":"2026-12-26","refund_policy":"Free cancellation before deadline (user-provided)"})
print('BOOKING', bk['reference'], bk['status'])
upd=req('PATCH',f"/api/bookings/{bk['_id']}",{"status":"confirmed"}); print('BOOKING patched', upd['status'])
# 11 receipt scan: build a text PDF receipt with reportlab
from reportlab.pdfgen import canvas
import io
buf=io.BytesIO(); c=canvas.Canvas(buf); c.drawString(40,800,"Curlies Beach Restaurant"); c.drawString(40,780,"Date: 2026-12-28"); c.drawString(40,760,"Food - Seafood platter 800"); c.drawString(40,740,"Total: 1240.00"); c.showPage(); c.save()
pdf=buf.getvalue()
boundary='----tg'+uuid.uuid4().hex
body=(f'--{boundary}\r\nContent-Disposition: form-data; name="trip_id"\r\n\r\n{tid}\r\n--{boundary}\r\nContent-Disposition: form-data; name="auto_save"\r\n\r\ntrue\r\n--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="receipt.pdf"\r\nContent-Type: application/pdf\r\n\r\n').encode()+pdf+(f'\r\n--{boundary}--\r\n').encode()
scan=req('POST','/api/receipts/scan',raw=body,headers={'Content-Type':f'multipart/form-data; boundary={boundary}'})
print('RECEIPT scan', scan.get('method'), scan.get('parsed'), 'saved', bool(scan.get('saved_expense')))
# 12 expense intelligence + adaptive
print('EXP_INTEL', get(f'/api/expenses/intelligence?trip_id={tid}')['total_tracked_inr'])
print('ADAPTIVE', get('/api/adaptive/profile')['recommendations'][:1])
print('ALL_V3_OK')
