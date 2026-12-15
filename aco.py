import random
import time


DEFAULT_PARAMS = {
    "n_ants": 20,
    "n_iterations": 100,
    "alpha": 1.0,
    "beta": 2.0,
    "rho": 0.1,
    "q": 1.0,
    "tau0": 1.0,
    "tau_min": 0.01,
    "seed": None,
}


def _merge_params(params):
    p = dict(DEFAULT_PARAMS)
    if params:
        p.update(params)
    p["n_ants"] = max(1, int(p["n_ants"]))
    p["n_iterations"] = max(1, int(p["n_iterations"]))
    p["rho"] = min(max(float(p["rho"]), 0.0), 1.0)
    return p


def _build_solution(weights, values, scores, capacity, rng):
    remaining = capacity
    available = [i for i in range(len(weights)) if weights[i] <= remaining]
    chosen = []
    total_value = 0
    while available:
        i = rng.choices(available, weights=[scores[j] for j in available])[0]
        chosen.append(i)
        remaining -= weights[i]
        total_value += values[i]
        available = [j for j in available if j != i and weights[j] <= remaining]
    return chosen, total_value, capacity - remaining


def solve(items, capacity, params=None):
    p = _merge_params(params)
    rng = random.Random(p["seed"])
    n = len(items)
    weights = [item[1] for item in items]
    values = [item[2] for item in items]
    eta = [max(v, 1e-9) / max(w, 1e-9) for w, v in zip(weights, values)]
    tau = [p["tau0"]] * n
    total_all = sum(values) or 1

    best_set, best_value, best_weight = [], 0, 0
    history = {"best": [], "avg": []}
    start = time.perf_counter()

    for _ in range(p["n_iterations"]):
        scores = [(tau[i] ** p["alpha"]) * (eta[i] ** p["beta"]) for i in range(n)]
        iter_best_set, iter_best_value = [], 0
        sum_values = 0

        for _ in range(p["n_ants"]):
            chosen, value, weight = _build_solution(weights, values, scores, capacity, rng)
            sum_values += value
            if value > iter_best_value:
                iter_best_set, iter_best_value = chosen, value
            if value > best_value:
                best_set, best_value, best_weight = chosen, value, weight

        for i in range(n):
            tau[i] = max(p["tau_min"], tau[i] * (1 - p["rho"]))
        for i in iter_best_set:
            tau[i] += p["q"] * iter_best_value / total_all
        for i in best_set:
            tau[i] += p["q"] * best_value / total_all

        history["best"].append(best_value)
        history["avg"].append(sum_values / p["n_ants"])

    elapsed = time.perf_counter() - start
    solution = [0] * n
    for i in best_set:
        solution[i] = 1

    return {
        "solution": solution,
        "value": best_value,
        "weight": best_weight,
        "time": elapsed,
        "history": history,
    }
