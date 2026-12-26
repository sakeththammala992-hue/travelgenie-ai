"""MODULE IX - Learning Agents: Inductive, Decision Tree (+Entropy), Instance-Based (kNN), RL (Q-learning bandit)."""
import math, random
from collections import Counter

def entropy(labels):
    n=len(labels); 
    if n==0: return 0.0
    return -sum((c/n)*math.log2(c/n) for c in Counter(labels).values())

def info_gain(labels, feature_values):
    n=len(labels); groups={}
    for l,v in zip(labels,feature_values): groups.setdefault(v,[]).append(l)
    remainder=sum(len(g)/n*entropy(g) for g in groups.values())
    return entropy(labels)-remainder

FEATURES=["budget_per_person","days","travellers","interest_adventure","interest_beach","interest_heritage","interest_luxury","family"]
def encode(req):
    interests=set(x.lower() for x in req.get("interests",[]))
    return [req.get("budget",100000)//max(1,req.get("travellers",1)), req.get("days",3), req.get("travellers",1),
            1 if "adventure" in interests else 0, 1 if "beach" in interests else 0,
            1 if "heritage" in interests or "culture" in interests else 0,
            1 if "luxury" in interests else 0, 1 if req.get("traveller_type")=="family" else 0]

# Synthetic historical preferences (seed data, clearly generated; real feedback appended at runtime)
def seed_dataset():
    random.seed(7); rows=[]
    profiles=[("Budget Explorer",8000,3,2,[0,0,0,0,0]),("Adventure Seeker",30000,5,3,[1,0,0,0,0]),
              ("Beach Relaxer",25000,4,2,[0,1,0,0,0]),("Heritage Traveller",35000,4,2,[0,0,1,0,0]),
              ("Luxury Traveller",120000,5,2,[0,0,0,1,0]),("Family Vacationer",60000,6,4,[0,0,0,0,1])]
    for label,bpp,days,trav,flags in profiles:
        for _ in range(12):
            rows.append(dict(budget_per_person=int(bpp*random.uniform(.8,1.25)),days=max(2,days+random.choice([-1,0,0,1])),
                travellers=trav,interest_adventure=flags[0],interest_beach=flags[1],interest_heritage=flags[2],
                interest_luxury=flags[3],family=flags[4],label=label, source="synthetic_seed"))
    return rows

def train_decision_tree(extra_rows=None):
    data=seed_dataset()+(extra_rows or [])
    X=[[r[f] for f in FEATURES] for r in data]; y=[r["label"] for r in data]
    gains={f:round(info_gain(y,[r[f] if f in("interest_adventure","interest_beach","interest_heritage","interest_luxury","family") else ("high" if r[f]>=30000 else "low") for r in data]),4) for f in FEATURES}
    try:
        from sklearn.tree import DecisionTreeClassifier, export_text
        from sklearn.model_selection import cross_val_score, train_test_split
        from sklearn.neighbors import KNeighborsClassifier
        clf=DecisionTreeClassifier(max_depth=4,random_state=42)
        scores=cross_val_score(clf,X,y,cv=5)
        clf.fit(X,y); knn=KNeighborsClassifier(3); kscores=cross_val_score(knn,X,y,cv=5); knn.fit(X,y)
        rules=export_text(clf,feature_names=FEATURES,max_depth=3)
        return dict(model="DecisionTreeClassifier (sklearn)", cv_accuracy=round(float(scores.mean()),4),
                    knn_cv_accuracy=round(float(kscores.mean()),4), entropy_root=round(entropy(y),4),
                    information_gain_top=sorted(gains.items(),key=lambda x:-x[1])[:3], tree_rules=rules,
                    n_train=len(data), _clf=clf, _knn=knn, _data=data)
    except Exception as e:
        return dict(model="fallback (sklearn unavailable)", note=str(e), entropy_root=round(entropy(y),4), n_train=len(data))

def knn_recommend(req, extra_rows=None, destinations=None):
    """Instance-based: find most similar past travellers, recommend destinations they liked / would fit."""
    data=seed_dataset()+(extra_rows or [])
    q=encode(req)
    def dist(r):
        rv=[r[f] for f in FEATURES]
        return math.sqrt(sum(((a-b)/(50000 if i==0 else 3))**2 for i,(a,b) in enumerate(zip(q,rv))))
    nearest=sorted(data,key=dist)[:5]
    labels=Counter(r["label"] for r in nearest)
    return dict(method="kNN (k=5) instance-based learning", query_vector=q,
                nearest_neighbours=[dict(label=r["label"],distance=round(dist(r),3),source=r.get("source","seed")) for r in nearest],
                dominant_profile=labels.most_common(1)[0][0] if labels else None, profile_votes=dict(labels))

def q_learning_bandit(episodes=600):
    """Contextual bandit intro to RL: state=traveller profile, action=destination archetype, reward=satisfaction."""
    actions=["Beach","Mountains","Heritage City","Luxury Island","Adventure Hills"]
    profile_rewards={"Adventure Seeker":{"Adventure Hills":0.9,"Mountains":0.8,"Beach":0.4},
                     "Beach Relaxer":{"Beach":0.95,"Luxury Island":0.7},
                     "Luxury Traveller":{"Luxury Island":0.95,"Heritage City":0.6},
                     "Family Vacationer":{"Heritage City":0.85,"Beach":0.8},
                     "Heritage Traveller":{"Heritage City":0.95,"Mountains":0.5}}
    Q={s:{a:0.0 for a in actions} for s in profile_rewards}; alpha,gamma,eps=0.2,0.0,0.2
    random.seed(3)
    for ep in range(episodes):
        s=random.choice(list(profile_rewards)); 
        a=random.choice(actions) if random.random()<eps else max(Q[s],key=Q[s].get)
        r=profile_rewards[s].get(a,0.25)+random.uniform(-.05,.05)
        Q[s][a]+=alpha*(r-Q[s][a])  # bandit: gamma=0 (no next state)
    policy={s:max(v,key=v.get) for s,v in Q.items()}
    return dict(method="Tabular Q-learning (contextual bandit, gamma=0)", episodes=episodes, alpha=alpha, epsilon=eps,
                Q_table={s:{a:round(v,3) for a,v in q.items()} for s,q in Q.items()}, learned_policy=policy)

def learn(req, feedback_rows=None):
    dt=train_decision_tree(feedback_rows)
    clf=dt.pop("_clf",None); knn_m=dt.pop("_knn",None); data=dt.pop("_data",None)
    pred=None
    if clf is not None:
        try: pred=str(clf.predict([encode(req)])[0])
        except Exception: pass
    return dict(decision_tree=dt, predicted_profile=pred,
                knn=knn_recommend(req,feedback_rows),
                inductive_rules=["IF budget_pp>=~80000 AND luxury interest THEN Luxury Traveller (tree split)",
                                 "IF adventure flag THEN Adventure Seeker","IF family flag AND days>=5 THEN Family Vacationer"],
                reinforcement=q_learning_bandit(),
                note="Seed dataset is synthetic for demonstration; user feedback (ratings on saved trips) is appended and retrains models.")
