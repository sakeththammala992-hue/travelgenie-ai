"""MODULE VIII - Uncertainty: Bayesian Network (exact enumeration + sampling).
DAG:
 SeasonGood -> WeatherGood
 WeatherGood -> DelayRisk ; TransportReliable -> DelayRisk
 WeatherGood -> DestinationSuitability ; PriceVolatile -> OverrunRisk ; BudgetFlexibility -> OverrunRisk
 DelayRisk, OverrunRisk, WeatherGood, DestinationSuitability -> OverallSuccess
CPTs are stated assumptions (shown in API/UI), estimated from typical travel variability.
If pgmpy installed we also build the same model there for cross-check."""
import itertools, random

VARS=["SeasonGood","WeatherGood","TransportReliable","PriceVolatile","BudgetFlexibility","DelayRisk","DestinationSuitability","OverrunRisk","OverallSuccess"]
PARENTS={
 "SeasonGood":[], "WeatherGood":["SeasonGood"], "TransportReliable":[], "PriceVolatile":[], "BudgetFlexibility":[],
 "DelayRisk":["WeatherGood","TransportReliable"],
 "DestinationSuitability":["WeatherGood"],
 "OverrunRisk":["PriceVolatile","BudgetFlexibility"],
 "OverallSuccess":["DestinationSuitability","DelayRisk","OverrunRisk"]}
# P(var=True | parents tuple in PARENTS order)
CPT={
 "SeasonGood":{():0.65},
 "WeatherGood":{(True,):0.82,(False,):0.25},
 "TransportReliable":{():0.75},
 "PriceVolatile":{():0.35},
 "BudgetFlexibility":{():0.60},
 "DelayRisk":{(True,True):0.08,(True,False):0.35,(False,True):0.30,(False,False):0.70},
 "DestinationSuitability":{(True,):0.85,(False,):0.30},
 "OverrunRisk":{(True,True):0.25,(True,False):0.65,(False,True):0.05,(False,False):0.35},
 "OverallSuccess":{(True,True,True):0.05,(True,True,False):0.30,(True,False,True):0.55,(True,False,False):0.80,
                   (False,True,True):0.02,(False,True,False):0.10,(False,False,True):0.15,(False,False,False):0.45},
}
ASSUMPTIONS=["SeasonGood depends on travel month vs destination best_months (derived, not guessed in code path).",
 "CPT values are transparent illustrative priors for demonstration; replace with historical weather/delay data for production.",
 "Inference: exact enumeration over 2^9 assignments + forward sampling cross-check (approximate inference)."]

def _prob(var,val,assign):
    p=CPT[var][tuple(assign[par] for par in PARENTS[var])]
    return p if val else 1-p

def joint(assign):
    pr=1.0
    for v in VARS: pr*=_prob(v,assign[v],assign)
    return pr

def exact_inference(evidence):
    """evidence dict var->bool. Returns P for every var."""
    out={}
    for var in VARS:
        num=den=0.0
        for vals in itertools.product([True,False],repeat=len(VARS)):
            a=dict(zip(VARS,vals))
            if any(a[k]!=v for k,v in evidence.items()): continue
            j=joint(a); den+=j
            if a[var]: num+=j
        out[var]=round(num/den,4) if den else None
    return out

def sample_inference(evidence,n=4000,seed=42):
    random.seed(seed); counts={v:0 for v in VARS}; kept=0; tries=0
    topo=["SeasonGood","WeatherGood","TransportReliable","PriceVolatile","BudgetFlexibility","DelayRisk","DestinationSuitability","OverrunRisk","OverallSuccess"]
    while kept<n and tries<n*60:
        tries+=1; a={}
        for v in topo:
            p=CPT[v][tuple(a[par] for par in PARENTS[v])]
            a[v]=random.random()<p
        if any(a[k]!=v for k,v in evidence.items()): continue
        kept+=1
        for v in VARS: counts[v]+= 1 if a[v] else 0
    return {v:round(counts[v]/kept,4) if kept else None for v in VARS} | {"samples_kept":kept}

def pgmpy_model_info():
    try:
        from pgmpy.models import DiscreteBayesianNetwork
        from pgmpy.estimators import MaximumLikelihoodEstimator  # noqa
        edges=[(p,v) for v,ps in PARENTS.items() for p in ps]
        m=DiscreteBayesianNetwork(edges)
        # CPDs
        from pgmpy.factors.discrete import TabularCPD
        cpds=[]
        for v in VARS:
            ps=PARENTS[v]
            if not ps:
                cpds.append(TabularCPD(v,2,[[1-CPT[v][() ]],[CPT[v][() ]]]))
            else:
                # column per parent combo (2^n), values P(True)
                vals=[]
                for combo in itertools.product([False,True],repeat=len(ps)):
                    # CPT keys use tuple order as in PARENTS
                    vals.append(CPT[v][combo])
                cpds.append(TabularCPD(v,2,[[1-x for x in vals],vals],evidence=ps,evidence_card=[2]*len(ps)))
        m.add_cpds(*cpds); m.check_model()
        return dict(pgmpy_available=True, model_valid=True, nodes=VARS, edges=edges)
    except Exception as e:
        return dict(pgmpy_available=False, note=f"pgmpy not installed/used: {type(e).__name__}: {e}. Pure-Python exact enumeration used instead (identical CPTs).")

def risk_report(evidence):
    exact=exact_inference(evidence); approx=sample_inference(evidence)
    succ=exact["OverallSuccess"]; delay=exact["DelayRisk"]; over=exact["OverrunRisk"]
    recs=[]
    if delay>0.35: recs.append("High delay risk: prefer Flight/Train over road, add buffer day, travel early morning.")
    if over>0.35: recs.append("High overrun risk: lock budget plan (train + mid hotel), keep 15% contingency, avoid flexible-price dates.")
    if exact["WeatherGood"]<0.5: recs.append("Poor weather outlook: swap outdoor-heavy days for indoor alternatives (museums, cafes, workshops).")
    if not recs: recs.append("Risk profile favourable: proceed with Balanced plan; retain small contingency.")
    recs.append("Backup: keep one alternative attraction per day (flagged in itinerary).")
    level="HIGH" if succ<0.45 else ("MEDIUM" if succ<0.65 else "LOW")
    return dict(evidence=evidence, exact_posterior=exact, approximate_sampling=approx,
                overall_success_probability=succ, delay_risk=delay, overrun_risk=over, risk_level=level,
                assumptions=ASSUMPTIONS, cpts={k:{str(kk):vv for kk,vv in v.items()} for k,v in CPT.items()},
                parents=PARENTS, recommendations=recs, pgmpy=pgmpy_model_info())

def default_evidence(month, best_months, transport_mode, budget_per_person):
    return {
      "SeasonGood": month in best_months if month else True,
      "TransportReliable": transport_mode in ("Flight","Train"),
      "PriceVolatile": budget_per_person < 25000,
      "BudgetFlexibility": budget_per_person >= 20000,
    }
