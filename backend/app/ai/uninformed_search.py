"""MODULE II - Uninformed Search: Uniform Cost Search, BFS, Depth-Limited
Search and Iterative Deepening Search.

Two state spaces are demonstrated with the SAME generic algorithms:
 (a) a city route graph - 'which sequence of legs gets me from origin to
     destination?' Edge weight = estimated cheapest fare for that leg
     (train-proxy formula 600 + 1.1/km, the same formula data.py uses for
     Train, so Module II costs are consistent with the rest of the app).
     Distances are labelled KB/sample values.
 (b) the attraction graph from Module III, so the lecturer can compare
     uninformed UCS (priority = path cost g only, no heuristic) against
     A* (priority = g + h) on identical nodes/edges - the classic
     'does the heuristic save expansions?' demonstration.

UCS is optimal when edge costs are positive (they are fares/distance),
which is exactly why it is used for the TRANSPORT choice: we need the
provably cheapest route, and search here is small (<= 16 cities).
"""
import heapq
from collections import deque
from ..data import haversine

# ---- (a) City graph: sample road distances (km), labelled estimates ----
CITY_EDGES_KM = [
    ("Delhi", "Jaipur", 281), ("Delhi", "Agra", 233), ("Delhi", "Udaipur", 662),
    ("Delhi", "Manali", 540), ("Delhi", "Mumbai", 1414), ("Delhi", "Hyderabad", 1571),
    ("Delhi", "Kolkata", 1505), ("Delhi", "Ahmedabad", 941), ("Delhi", "Goa", 1885),
    ("Jaipur", "Agra", 240), ("Jaipur", "Udaipur", 395), ("Jaipur", "Ahmedabad", 660),
    ("Agra", "Udaipur", 630), ("Mumbai", "Goa", 590), ("Mumbai", "Pune", 150),
    ("Mumbai", "Hyderabad", 712), ("Mumbai", "Ahmedabad", 531), ("Mumbai", "Udaipur", 760),
    ("Pune", "Goa", 450), ("Pune", "Hyderabad", 560), ("Pune", "Bengaluru", 847),
    ("Hyderabad", "Bengaluru", 574), ("Hyderabad", "Chennai", 630), ("Hyderabad", "Goa", 700),
    ("Hyderabad", "Ahmedabad", 700),
    ("Bengaluru", "Chennai", 350), ("Bengaluru", "Kochi", 560), ("Bengaluru", "Goa", 560),
    ("Chennai", "Kochi", 690), ("Ahmedabad", "Udaipur", 257), ("Ahmedabad", "Goa", 900),
    ("Kolkata", "Chennai", 1670), ("Kolkata", "Hyderabad", 1500), ("Goa", "Kochi", 750),
    # NOTE: no direct Hyderabad-Jaipur leg in this sample graph (no direct train
    # assumed) - so Hyderabad->Jaipur must route via a hub. That makes the
    # UCS-vs-BFS contrast real: BFS finds a 2-hop route via Delhi first,
    # UCS finds the cheaper 2-hop route via Ahmedabad after exploring more.
]

def train_proxy_fare(dist_km):
    """Cheapest-mode (Train) proxy used across the app - keeps modules consistent."""
    return int(600 + dist_km * 1.1)


def build_city_graph():
    g = {}
    for a, b, km in CITY_EDGES_KM:
        cost = train_proxy_fare(km)
        g.setdefault(a, {})[b] = cost
        g.setdefault(b, {})[a] = cost
    return g


CITY_GRAPH = build_city_graph()
CITIES = sorted(CITY_GRAPH.keys())


# ---- Generic uninformed algorithms (work on any weighted graph) ----
def uniform_cost_search(graph, start, goal):
    """Priority = path cost g ONLY (no heuristic). Optimal for positive costs."""
    frontier = [(0, start, [start])]
    visited = {}          # node -> best known g (closed set)
    explored, trace = [], []
    while frontier:
        g, node, path = heapq.heappop(frontier)
        if node in visited and visited[node] <= g:
            continue
        visited[node] = g
        explored.append(node)
        trace.append({"node": node, "g_cost": g, "path": path})
        if node == goal:
            return {"algorithm": "Uniform Cost Search (Module II)", "optimal": True,
                    "priority_used": "priority = g (path cost) only - no heuristic",
                    "path": path, "cost_inr": int(g), "hops": len(path) - 1,
                    "nodes_explored": len(explored), "explored_order": explored, "trace": trace}
        for nb, cost in sorted(graph.get(node, {}).items(), key=lambda kv: kv[1]):
            heapq.heappush(frontier, (g + cost, nb, path + [nb]))
    return {"algorithm": "Uniform Cost Search (Module II)", "found": False, "path": [],
            "nodes_explored": len(explored), "explored_order": explored, "trace": trace}


def breadth_first_search(graph, start, goal):
    """FIFO queue, priority = fewest hops (edge costs ignored)."""
    q = deque([[start]])
    seen, explored, trace = {start}, [], []
    while q:
        path = q.popleft()
        node = path[-1]
        explored.append(node)
        cost = sum(graph[path[i]][path[i + 1]] for i in range(len(path) - 1))
        trace.append({"node": node, "depth_hops": len(path) - 1, "path_cost_inr": int(cost), "path": path})
        if node == goal:
            return {"algorithm": "Breadth-First Search (Module II)", "optimal": False,
                    "priority_used": "queue ordered by hops (depth); edge costs ignored",
                    "path": path, "cost_inr": int(cost), "hops": len(path) - 1,
                    "nodes_explored": len(explored), "explored_order": explored, "trace": trace}
        for nb in sorted(graph.get(node, {})):
            if nb not in seen:
                seen.add(nb)
                q.append(path + [nb])
    return {"algorithm": "Breadth-First Search (Module II)", "found": False, "path": [],
            "nodes_explored": len(explored), "explored_order": explored, "trace": trace}


def depth_limited_search(graph, start, goal, limit):
    """DFS cut off at `limit` edges. Returns found / cutoff (goal may be deeper)."""
    explored, trace = [], []
    result = {"cutoff": False}

    def dfs(node, path, depth):
        explored.append(node)
        cost = sum(graph[path[i]][path[i + 1]] for i in range(len(path) - 1))
        trace.append({"node": node, "depth": depth, "path_cost_inr": int(cost), "path": path})
        if node == goal:
            result.update(found=True, path=list(path), cost_inr=int(cost))
            return True
        if depth >= limit:
            result["cutoff"] = True
            return False
        for nb in sorted(graph.get(node, {}), key=lambda n: graph[node][n]):
            if nb in path:
                continue
            if dfs(nb, path + [nb], depth + 1):
                return True
        return False

    dfs(start, [start], 0)
    return {"algorithm": f"Depth-Limited Search (limit={limit}) (Module II)",
            "found": bool(result.get("found")), "cutoff": bool(result.get("cutoff")) and not result.get("found"),
            "path": result.get("path", []), "cost_inr": result.get("cost_inr"),
            "hops": len(result.get("path", [])) - 1 if result.get("found") else None,
            "nodes_explored": len(explored), "explored_order": explored, "trace": trace,
            "note": "cutoff=True with found=False means the goal lies deeper than the limit - try a larger limit or IDS (which retries with increasing limits)."}


def iterative_deepening_search(graph, start, goal, max_depth=6):
    attempts = []
    for limit in range(0, max_depth + 1):
        r = depth_limited_search(graph, start, goal, limit)
        attempts.append({"limit": limit, "found": r["found"], "nodes_explored": r["nodes_explored"]})
        if r["found"]:
            return {"algorithm": "Iterative Deepening Search (Module II)", **{k: r[k] for k in
                    ("found", "path", "cost_inr", "hops", "explored_order")},
                    "depths_tried": attempts, "total_nodes_explored": sum(a["nodes_explored"] for a in attempts)}
    return {"algorithm": "Iterative Deepening Search (Module II)", "found": False, "path": [],
            "depths_tried": attempts}


def compare_uninformed(graph, start, goal, dls_limit=3):
    """Run all Module-II methods on one (start, goal) pair."""
    return {
        "ucs": uniform_cost_search(graph, start, goal),
        "bfs": breadth_first_search(graph, start, goal),
        "dls": depth_limited_search(graph, start, goal, dls_limit),
        "ids": iterative_deepening_search(graph, start, goal, max_depth=max(dls_limit + 2, 4)),
    }


def city_route_analysis(origin, destination):
    """Module II on the city graph, with an honest optimality comparison."""
    if origin not in CITY_GRAPH or destination not in CITY_GRAPH:
        return {"module": "II - Uninformed Search", "found": False,
                "error": f"Unknown city. Known cities: {CITIES}",
                "known_cities": CITIES}
    comp = compare_uninformed(CITY_GRAPH, origin, destination, dls_limit=2)
    return {
        "module": "II - Uninformed Search (UCS / BFS / DLS / IDS)",
        "graph": "City route graph (KB sample distances; edge cost = train-proxy fare 600 + 1.1/km, is_estimated)",
        "origin": origin, "destination": destination,
        "comparison": comp,
        "lesson": "UCS returns the cheapest fare (optimal, may use more hops). BFS returns fewest hops but can cost more. "
                  "DLS with a small limit can miss the goal entirely (cutoff) - IDS fixes that by deepening gradually. "
                  "Module III's A* then improves on UCS by adding a heuristic (see /api/search/run).",
    }
