"""Live API test for 2026 guidelines (Modules I, II, IV, V + plan integration).
Run with server on port 8000:  python -m uvicorn app.main:app --port 8000  (then) python test_v5_guidelines.py"""
import urllib.request, urllib.error, json
B = 'http://127.0.0.1:8000'

def get(p):
    with urllib.request.urlopen(B + p, timeout=120) as r: return json.load(r)

def post(p, obj):
    req = urllib.request.Request(B + p, data=json.dumps(obj).encode(), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=180) as r: return json.load(r)

def post_err(p, obj):
    req = urllib.request.Request(B + p, data=json.dumps(obj).encode(), headers={'Content-Type': 'application/json'})
    try:
        post(p, obj); return None
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())

print('HEALTH', get('/api/health'))
print('ROOT_MODULES', sorted(get('/')['modules'].keys()))
print('MODULES_MAP', sorted(get('/api/modules')['modules'].keys()))

spec = get('/api/agent/spec')
print('I_SPEC peas=', sorted(spec['peas'].keys()), 'ethics=', len(spec['ethics_and_societal_considerations']))

un = post('/api/search/uninformed', {'origin_city': 'Pune', 'destination_city': 'Jaipur', 'dls_limit': 2})['comparison']
print('II UCS', un['ucs']['path'], un['ucs']['cost_inr'], '| BFS', un['bfs']['path'], un['bfs']['cost_inr'],
      '| DLS found/cutoff', un['dls']['found'], un['dls']['cutoff'], '| IDS path', un['ids']['path'])
assert un['ucs']['cost_inr'] < un['bfs']['cost_inr'] and un['dls']['cutoff'] and un['ids']['found']
err = post_err('/api/search/uninformed', {'origin_city': 'Atlantis', 'destination_city': 'Jaipur'})
print('II unknown city ->', err[0], '(expect 400)'); assert err and err[0] == 400

REQ = {'origin': 'Delhi', 'destination_id': 'jaipur', 'days': 4, 'travellers': 2, 'budget': 80000,
       'start_date': '2026-12-20', 'preferred_transport': 'Flight', 'hotel_category': 'mid',
       'traveller_type': 'family', 'interests': ['heritage', 'culture']}
for label, budget in [('easy', 80000), ('tight', 45000), ('impossible', 15000)]:
    d = post('/api/decision/run', dict(REQ, budget=budget))
    c, g = d['csp'], d['game']
    print(f'IV {label} budget={budget} feasible={c["feasible"]} solution={c.get("solution")} backtracks={c["backtracks"]} '
          f'shortfall={c.get("shortfall_inr")} | robust={g["robust_choice_minimax"]} same={g["same_answer"]} leavesAB={g["leaves_evaluated_alpha_beta"]}/{g["leaves_evaluated_minimax"]}')
assert post('/api/decision/run', dict(REQ, budget=45000))['csp']['backtracks'] >= 1
assert post('/api/decision/run', dict(REQ, budget=15000))['csp']['feasible'] is False

inf = post('/api/inference/run', dict(REQ, query='TopRecommendation(?d)'))
print('V top=', inf['top_recommendations'], 'BC proved=', inf['backward_chaining']['proved'],
      'subst=', inf['backward_chaining']['proof_tree'].get('substitution'))
assert inf['backward_chaining']['proved'] and 'Jaipur' in inf['top_recommendations']
bad = post('/api/inference/run', dict(REQ, query='SuitableFor(Manali, family)'))
print('V false goal proved (expect False):', bad['backward_chaining']['proved']); assert bad['backward_chaining']['proved'] is False
err = post_err('/api/inference/run', dict(REQ, query='TopRecommendation'))
print('V malformed query ->', err[0], '(expect 400)'); assert err and err[0] == 400

sr = post('/api/search/run', {'destination_id': 'jaipur'})
print('III A* cost', sr['comparison']['astar']['cost_km'], '| II-on-graph UCS cost', sr['module_II_on_same_graph']['ucs']['cost_inr'])

plan = post('/api/trips/plan', REQ)
print('PLAN dest', plan['destination']['name'], '| II', plan['uninformed_search']['comparison']['ucs']['path'],
      '| IV-CSP', plan['csp_analysis']['feasible'], plan['csp_analysis']['solution'],
      '| IV-game', plan['game_analysis']['robust_choice_alpha_beta'],
      '| V-top', plan['inference_analysis']['top_recommendations'][:3],
      '| I-perf within_budget', plan['agent_performance']['within_budget'], 'days<=8.5h', plan['agent_performance']['itinerary_days_within_8_5h'])
for key in ('uninformed_search', 'csp_analysis', 'game_analysis', 'inference_analysis', 'agent_performance'):
    assert key in plan, key
spec2 = get('/api/agent/spec?trip_id=' + plan['trip_id'])
print('I spec-for-trip utilisation', spec2['performance_for_trip']['budget_utilisation_pct'])
print('ALL_V5_GUIDELINES_OK')
