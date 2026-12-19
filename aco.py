import math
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


def _is_number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _merge_params(params):
    p = dict(DEFAULT_PARAMS)
    if params:
        p.update(params)
    for key in ("n_ants", "n_iterations"):
        if isinstance(p[key], bool) or not isinstance(p[key], int) or p[key] < 1:
            raise ValueError(f"{key} phải là số nguyên >= 1")
    for key in ("alpha", "beta", "rho", "q", "tau0", "tau_min"):
        if not _is_number(p[key]):
            raise ValueError(f"{key} phải là số")
    if not 0 <= p["rho"] <= 1:
        raise ValueError("rho phải nằm trong [0, 1]")
    for key in ("alpha", "beta", "q"):
        if p[key] < 0:
            raise ValueError(f"{key} phải >= 0")
    for key in ("tau0", "tau_min"):
        if p[key] <= 0:
            raise ValueError(f"{key} phải > 0")
    return p


def _check_data(items, capacity):
    if not _is_number(capacity) or capacity < 0:
        raise ValueError("capacity phải là số >= 0")
    for i, item in enumerate(items):
        if len(item) != 3:
            raise ValueError(f"Món thứ {i + 1} phải có đúng 3 phần tử (tên, khối lượng, giá trị)")
        _, weight, value = item
        if not _is_number(weight) or weight <= 0:
            raise ValueError(f"Món thứ {i + 1}: khối lượng phải là số > 0")
        if not _is_number(value) or value < 0:
            raise ValueError(f"Món thứ {i + 1}: giá trị phải là số >= 0")


def _pick(available, scores, rng):
    w = [scores[j] for j in available]
    if sum(w) <= 0:
        return rng.choice(available)
    return rng.choices(available, weights=w)[0]


def _build_solution(weights, values, scores, capacity, rng):
    remaining = capacity
    available = [i for i in range(len(weights)) if weights[i] <= remaining]
    chosen = []
    total_value = 0
    while available:
        i = _pick(available, scores, rng)
        chosen.append(i)
        remaining -= weights[i]
        total_value += values[i]
        available = [j for j in available if j != i and weights[j] <= remaining]
    return chosen, total_value, capacity - remaining


def _scores(tau, log_eta, alpha, beta):
    logs = [alpha * math.log(t) + beta * le for t, le in zip(tau, log_eta)]
    if not logs:
        return []
    top = max(logs)
    return [math.exp(x - top) for x in logs]


def solve(items, capacity, params=None):
    p = _merge_params(params)
    _check_data(items, capacity)
    rng = random.Random(p["seed"])
    n = len(items)
    weights = [item[1] for item in items]
    values = [item[2] for item in items]
    log_eta = [math.log(max(v, 1e-9) / w) for w, v in zip(weights, values)]
    tau = [p["tau0"]] * n
    total_all = sum(values) or 1

    best_set, best_value, best_weight = [], 0, 0
    history = []
    start = time.perf_counter()

    for iteration in range(p["n_iterations"]):
        scores = _scores(tau, log_eta, p["alpha"], p["beta"])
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

        history.append({
            "generation": iteration + 1,
            "best_fitness": float(iter_best_value),
            "average_fitness": float(sum_values / p["n_ants"]),
            "best_valid_value": float(best_value),
        })

    elapsed = time.perf_counter() - start
    solution = [0] * n
    for i in best_set:
        solution[i] = 1
    selected_items = [
        {"index": i, "name": items[i][0], "weight": items[i][1], "value": items[i][2]}
        for i, bit in enumerate(solution) if bit == 1
    ]

    return {
        "best_solution": solution,
        "selected_items": selected_items,
        "total_value": best_value,
        "total_weight": best_weight,
        "runtime": elapsed,
        "history": history,
    }
