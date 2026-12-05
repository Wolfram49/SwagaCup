"""V4 stage 1: deterministic, role/task/model-specific routing.

Measures manager-accepted evidence, not model claims of runtime success.
No forced rotation. Unknown backends receive a modest prior; models that
repeatedly fail become less attractive. Persist bounded observations in state.
"""
import math
import statistics

LIMIT = 40
REWARD = {"failed": 0.0, "unavailable": 0.0, "partial": 0.20,
          "candidate": 0.45, "plan": 0.50, "reviewed": 0.80, "accepted": 1.0}


def key(name, models):
    return name + "|" + str(models.get(name, "") or "<cli-default>")


def record_outcome(state, name, task, role, models, elapsed, outcome):
    if outcome not in REWARD:
        raise ValueError("Unknown routing outcome")
    table = state.setdefault("routing", {})
    rows = table.setdefault(key(name, models), [])
    rows.append({"task": task, "role": role, "seconds": max(1., float(elapsed)),
                 "outcome": outcome})
    del rows[:-LIMIT]


def _score(rows, task, role):
    same_role = [r for r in rows if r.get("role") == role]
    if not same_role:
        return 0.30
    same_task = [r for r in same_role if r.get("task") == task]
    selected = same_task if len(same_task) >= 2 else same_role
    # Recency weights and a weak neutral prior avoid overfitting one trial.
    weights = [0.88 ** (len(selected) - i - 1) for i in range(len(selected))]
    quality = (0.60 + sum(w * REWARD.get(r.get("outcome"), 0.)
                           for w, r in zip(weights, selected))) / (2 + sum(weights))
    successes = [max(1., float(r["seconds"])) for r in selected
                 if r.get("outcome") in ("candidate", "accepted", "reviewed", "plan")]
    # Speed adjustment is bounded: rapid failures must not be rewarded.
    speed = max(0.65, min(1.35, math.sqrt(900 / statistics.median(successes)))) if successes else 1.
    return quality * speed


def select_agent(eligible, routing, task, role, models):
    if not eligible:
        raise ValueError("No eligible agents")
    # Codex is only a cold-start tie breaker, based on this project's known
    # successful history, not a claim that its current model is always best.
    names = list(dict.fromkeys(eligible))
    ranking = [(n, _score(routing.get(key(n, models), []), task, role)) for n in names]
    ranking.sort(key=lambda row: (-row[1], row[0] != "Codex", names.index(row[0])))
    return ranking[0][0], ranking
