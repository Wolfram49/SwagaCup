"""Rank providers by task/role/model using bounded, persisted observations."""
import math
import statistics

REWARD = {'failed':0., 'unavailable':0., 'partial':.20, 'candidate':.45,
          'plan':.50, 'reviewed':.80, 'accepted':1.}
LIMIT=40

def key(name, models):
    return name+'|'+str(models.get(name) or '<cli-default>')

def record(state,name,task,role,models,seconds,outcome,turn=None):
    if outcome not in REWARD: raise ValueError('Unknown outcome')
    rows=state.setdefault('routing',{}).setdefault(key(name,models),[])
    row={'task':task,'role':role,'seconds':max(1.,float(seconds)), 'outcome':outcome,'turn':turn}
    # Upgrade the same development attempt when independently reviewed, not double-count it.
    if turn:
        for i, old in enumerate(rows):
            if old.get('turn')==turn and old.get('role')==role:
                rows[i]=row
                return
    rows.append(row)
    del rows[:-LIMIT]

def score(rows,task,role):
    recent=[r for r in rows if r.get('role')==role]
    if not recent:return .30
    same=[r for r in recent if r.get('task')==task]
    rows=same if len(same)>=2 else recent
    weights=[.88**(len(rows)-i-1) for i in range(len(rows))]
    quality=(.60+sum(w*REWARD.get(r.get('outcome'),0.) for w,r in zip(weights,rows)))/(2+sum(weights))
    successful=[r['seconds'] for r in rows if r.get('outcome') in ('accepted','candidate','reviewed','plan')]
    speed=max(.65,min(1.35,math.sqrt(900/statistics.median(successful)))) if successful else 1.
    return quality*speed

def rank(eligible,state,task,role,models):
    names=list(dict.fromkeys(eligible))
    rows=[(n,score(state.get('routing',{}).get(key(n,models),[]),task,role)) for n in names]
    return sorted(rows,key=lambda x:(-x[1],x[0]!='Codex',names.index(x[0])))

def pick(eligible,state,task,role,models):
    rows=rank(eligible,state,task,role,models)
    if not rows:raise ValueError('No eligible providers')
    return rows[0][0]
