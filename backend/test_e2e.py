import urllib.request, json, time
B='http://127.0.0.1:8027'
def get(p):
    with urllib.request.urlopen(B+p, timeout=60) as r: return json.load(r)
def post(p,obj):
    req=urllib.request.Request(B+p, data=json.dumps(obj).encode(), headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=120) as r: return json.load(r)
print(get('/api/health'))
plan=post('/api/trips/plan', {'origin':'Delhi','days':4,'travellers':2,'budget':80000,'traveller_type':'family','interests':['heritage','culture'],'start_date':'2026-12-20','hotel_category':'mid'})
print('TRIP', plan['trip_id'][:8], plan['destination']['name'], plan['selected_transport']['mode'], plan['selected_hotel']['name'])
print('BALANCED', plan['budget_plans']['plans']['Balanced Travel Plan']['total_inr'], plan['budget_plans']['plans']['Balanced Travel Plan']['budget_utilisation_pct'])
print('3PLANS', {k:v['total_inr'] for k,v in plan['budget_plans']['plans'].items()})
print('DAYS', [(d['day'], [a['name'] for a in d['all_attractions']]) for d in plan['itinerary']])
print('ASTAR', plan['search_analysis']['astar']['cost_km'], 'HILL', plan['search_analysis']['hill_climbing']['cost_km'], 'BEAM', plan['search_analysis']['beam']['cost_km'])
print('PLANNER_SS_FOUND', plan['planner_analysis']['state_space']['found'], plan['planner_analysis']['partial_order']['order'])
print('RISK', plan['risk_analysis']['overall_success_probability'], plan['risk_analysis']['risk_level'], 'pgmpy', plan['risk_analysis']['pgmpy']['pgmpy_available'])
print('LEARN', plan['learning_analysis']['predicted_profile'], plan['learning_analysis']['decision_tree']['cv_accuracy'], plan['learning_analysis']['decision_tree']['knn_cv_accuracy'])
print('KB', post('/api/kb/query',{'question':'Which destinations are suitable for family travel?'})['answer'][:4])
print('KB_HOTEL', post('/api/kb/query',{'question':'Which hotels are near Hawa Mahal?'})['answer'])
print('BAYES', post('/api/bayesian/infer',{'evidence':{'SeasonGood':True,'TransportReliable':True,'PriceVolatile':False,'BudgetFlexibility':True}})['overall_success_probability'])
print('SEARCH', post('/api/search/run',{'destination_id':'jaipur'})['comparison']['astar']['algorithm'])
print('CHAT', post('/api/chat',{'message':'beach holiday in India'})['rag_context'][0]['title'])
print('STATS', get('/api/dashboard/stats'))
print('TRIPS_LISTED', len(get('/api/trips')))
with urllib.request.urlopen(B+'/api/reports/'+plan['trip_id']+'/pdf', timeout=60) as r:
    data=r.read(); print('PDF_BYTES', len(data), data[:5])
email=f'tester{int(time.time())}@x.com'
print('AUTH', post('/api/auth/register',{'name':'Tester','email':email,'password':'secret123'})['user']['email'])
print('FEEDBACK', post(f"/api/trips/{plan['trip_id']}/feedback",{'trip_id':plan['trip_id'],'rating':5,'comment':'great'}))
print('ALL_OK')
