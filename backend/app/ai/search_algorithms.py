"""MODULE III - Informed Search Strategies.
A* , Best-First Search, Hill-Climbing, Beam Search over attraction graph.
Graph node = attraction/hotel; edge weight = haversine distance (km).
Heuristic = straight-line distance (+ preference penalty)."""
import heapq, math, random
from ..data import haversine

def build_graph(points):
    """points: list of dicts id,name,lat,lng"""
    g={p["id"]:{} for p in points}
    for i,a in enumerate(points):
        for b in points[i+1:]:
            d=haversine((a["lat"],a["lng"]),(b["lat"],b["lng"]))
            g[a["id"]][b["id"]]=g[b["id"]][a["id"]]=round(d,2)
    return g

def _h(graph, node, goal, coords):
    if coords and node in coords and goal in coords:
        return haversine(coords[node], coords[goal])
    return 0

def astar_search(graph, start, goal, coords=None, trace_limit=40):
    open_heap=[( _h(graph,start,goal,coords), 0, start, [start])]
    visited={}; explored=[]; traces=[]
    while open_heap:
        f,g,node,path=heapq.heappop(open_heap)
        if node in visited and visited[node]<=g: continue
        visited[node]=g; explored.append(node)
        h=_h(graph,node,goal,coords)
        traces.append(dict(node=node,g=round(g,2),h=round(h,2),f=round(f,2),path=path))
        if node==goal:
            return dict(algorithm="A* Search", path=path, cost_km=round(g,2), heuristic_final=round(h,2),
                        nodes_explored=len(explored), explored=explored, trace=traces[:trace_limit])
        for nb,cost in graph.get(node,{}).items():
            ng=g+cost; nf=ng+_h(graph,nb,goal,coords)
            heapq.heappush(open_heap,(nf,ng,nb,path+[nb]))
    return dict(algorithm="A* Search", path=[], cost_km=None, nodes_explored=len(explored), explored=explored, trace=traces)

def best_first_search(graph, start, goal, coords=None, trace_limit=40):
    # priority = heuristic only (greedy best-first)
    heap=[(_h(graph,start,goal,coords), start, [start], 0)]
    seen=set(); explored=[]; traces=[]
    while heap:
        h,node,path,g=heapq.heappop(heap)
        if node in seen: continue
        seen.add(node); explored.append(node)
        traces.append(dict(node=node,h=round(h,2),g=round(g,2),path=path))
        if node==goal:
            return dict(algorithm="Best-First (Greedy) Search", path=path, cost_km=round(g,2),
                        nodes_explored=len(explored), explored=explored, trace=traces[:trace_limit],
                        note="Greedy by heuristic only - may be suboptimal vs A*")
        for nb,c in graph.get(node,{}).items():
            heapq.heappush(heap,(_h(graph,nb,goal,coords), nb, path+[nb], g+c))
    return dict(algorithm="Best-First (Greedy) Search", path=[], cost_km=None, nodes_explored=len(explored), explored=explored, trace=traces)

def tour_cost(order, graph, start=None):
    seq=([start] if start else [])+list(order)
    return sum(graph[seq[i]].get(seq[i+1],999) for i in range(len(seq)-1))

def hill_climbing_tour(graph, nodes, start=None, max_iter=200):
    """Optimise visit order (TSP-path) by pairwise-swap hill climbing. Minimise distance."""
    order=list(nodes); best=tour_cost(order,graph,start); traces=[dict(iteration=0,cost_km=round(best,2),order=list(order))]
    improved=True; it=0
    while improved and it<max_iter:
        improved=False; it+=1
        for i in range(len(order)):
            for j in range(i+1,len(order)):
                cand=list(order); cand[i],cand[j]=cand[j],cand[i]
                c=tour_cost(cand,graph,start)
                if c<best-1e-9:
                    order,best,improved=cand,c,True; traces.append(dict(iteration=it,cost_km=round(best,2),order=list(order)))
                    break
            if improved: break
    return dict(algorithm="Hill-Climbing Search", order=order, cost_km=round(best,2), iterations=it,
                trace=traces, local_optimum=True)

def beam_search_tour(graph, nodes, start, beam_width=3):
    """Beam search building tour prefix-by-prefix, cost = travelled + heuristic to nearest unvisited."""
    beam=[[start]]; traces=[dict(step=0,beam=[list(b) for b in beam])]
    remaining=set(nodes)-{start}
    # state = path; expand by adding any unvisited node
    states=[[start]]
    visited_all=set()
    for step in range(len(nodes)-1):
        cand=[]
        for path in states:
            for nxt in nodes:
                if nxt in path: continue
                npth=path+[nxt]
                cost=tour_cost(npth[1:],graph,start=path[0] if False else None)  # internal cost
                # proper cost along path
                c=sum(graph[npth[k]].get(npth[k+1],999) for k in range(len(npth)-1))
                cand.append((c,npth))
        cand.sort(key=lambda x:x[0])
        states=[p for _,p in cand[:beam_width]]
        traces.append(dict(step=step+1, candidates=[(round(c,2),p) for c,p in cand[:beam_width*2]], beam=[list(s) for s in states]))
        if not states: break
    best=min(states, key=lambda p: tour_cost(p[1:],graph,start=p[0])) if states else []
    return dict(algorithm=f"Beam Search (width={beam_width})", order=best[1:] if best else [],
                cost_km=round(tour_cost(best[1:],graph,start=best[0]),2) if best else None, trace=traces)

def compare_all(graph, start, goal, tour_nodes, coords=None):
    return dict(
        astar=astar_search(graph,start,goal,coords),
        best_first=best_first_search(graph,start,goal,coords),
        hill_climbing=hill_climbing_tour(graph,tour_nodes,start=start),
        beam=beam_search_tour(graph,[start]+list(tour_nodes),start,beam_width=3))
