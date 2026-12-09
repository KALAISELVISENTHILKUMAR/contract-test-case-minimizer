"""Weighted set cover for synthetic CI scenario evidence."""
from dataclasses import dataclass
from fractions import Fraction
from math import ceil


@dataclass(frozen=True)
class Case:
    name: str
    cost: int
    covers: frozenset


def require(condition, message):
    if not condition:
        raise ValueError(message)


def names(value, label):
    require(isinstance(value, list) and all(isinstance(v, str) and v for v in value),
            f"{label} must be a list of nonempty strings")
    require(len(value) == len(set(value)), f"{label} cannot have duplicates")
    return set(value)


def parse(raw):
    require(isinstance(raw, dict) and raw.keys() == {"critical", "cases"}, "expected critical and cases")
    goals = names(raw["critical"], "critical")
    require(goals, "at least one critical scenario is required")
    require(isinstance(raw["cases"], list), "cases must be a list")
    cases = {}
    for row in raw["cases"]:
        require(isinstance(row, dict) and row.keys() == {"name", "runtime_ms", "covers"},
                "each case requires name, runtime_ms, covers")
        name, cost = row["name"], row["runtime_ms"]
        require(isinstance(name, str) and name and name not in cases, "case names must be nonempty and unique")
        require(type(cost) is int and cost > 0, "runtime_ms must be a positive integer")
        cases[name] = Case(name, cost, frozenset(names(row["covers"], "covers") & goals))
    return goals, cases


def greedy(goals, cases):
    todo, chosen = set(goals), []
    while todo:
        candidates = [c for c in cases.values() if c.covers & todo]
        best = min(candidates, key=lambda c: (Fraction(c.cost, len(c.covers & todo)), c.cost, c.name))
        chosen.append(best.name)
        todo -= best.covers
    return tuple(sorted(chosen))


def exact(goals, cases):
    bits = {goal: 1 << index for index, goal in enumerate(sorted(goals))}
    # states maps coverage mask to best (cost, case count, sorted selected case names).
    states = {0: (0, 0, ())}
    for c in sorted(cases.values(), key=lambda case: case.name):
        if c.covers:
            mask = sum(bits[g] for g in c.covers)
            for previous, (cost, count, picked) in tuple(states.items()):
                expanded = previous | mask
                choice = (cost + c.cost, count+1, (*picked, c.name))
                if expanded not in states or choice < states[expanded]:
                    states[expanded] = choice
    return states[(1 << len(bits)) - 1][2]


def optimize(raw, mode):
    goals, cases = parse(raw)
    unavailable = goals - set().union(*(case.covers for case in cases.values()))
    if unavailable:
        return {"status":"impossible", "missing": sorted(unavailable), "selection": None}
    # The first bound is the most expensive cheapest witness. The second relies on
    # no selected case being cheaper per (possible) covered goal than best_ratio.
    min_price = {goal: None for goal in goals}
    useful = [case for case in cases.values() if case.covers]
    for case in useful:
        for goal in case.covers:
            if min_price[goal] is None or case.cost < min_price[goal]:
                min_price[goal] = case.cost
    ratio = min(Fraction(case.cost, len(case.covers)) for case in useful)
    lower_bound = max(max(min_price.values()), ceil(ratio*len(goals)))

    def report(picked, optimal):
        return {"runtime_ms": sum(cases[name].cost for name in picked), "cases": picked,
                "proven_optimal": optimal,
                "witnesses": {g: [name for name in picked if g in cases[name].covers] for g in sorted(goals)}}

    result = {"status": "covered", "lower_bound_ms": lower_bound,
              "full_suite_runtime_ms": sum(case.cost for case in cases.values())}
    if mode in {"exact", "compare"}:
        require(len(goals) <= 15 and len(useful) <= 80, "exact mode allows ≤15 critical scenarios and ≤80 useful cases")
        result["exact"] = report(exact(goals, cases), True)
    if mode in {"greedy", "compare"}:
        picked = greedy(goals, cases)
        result["greedy"] = report(picked, sum(cases[name].cost for name in picked) == lower_bound)
    if mode == "compare":
        result["greedy_excess_ms"] = result["greedy"]["runtime_ms"] - result["exact"]["runtime_ms"]
    return result
