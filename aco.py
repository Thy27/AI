import math
import random
import time
from decimal import Decimal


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


def _to_finite_float(value, field):
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field} phải là một số hợp lệ.")
    if not math.isfinite(number):
        raise ValueError(f"{field} phải là số hữu hạn.")
    return number


def _to_int(value, field):
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field} phải là số nguyên.")


def _merge_params(params):
    p = dict(DEFAULT_PARAMS)
    if params:
        p.update(params)
    for key in ("n_ants", "n_iterations"):
        p[key] = _to_int(p[key], key)
        if p[key] < 1:
            raise ValueError(f"{key} phải từ 1 trở lên.")
    for key in ("alpha", "beta", "rho", "q", "tau0", "tau_min"):
        p[key] = _to_finite_float(p[key], key)
    if not 0 <= p["rho"] <= 1:
        raise ValueError("rho phải nằm trong [0, 1].")
    for key in ("alpha", "beta", "q"):
        if p[key] < 0:
            raise ValueError(f"{key} không được âm.")
    for key in ("tau0", "tau_min"):
        if p[key] <= 0:
            raise ValueError(f"{key} phải lớn hơn 0.")
    return p


def _normalize_items(items):
    result = []
    for i, item in enumerate(items):
        try:
            if len(item) != 3:
                raise ValueError
            name, raw_weight, raw_value = item
        except (TypeError, ValueError):
            raise ValueError(f"Vật phẩm thứ {i + 1} phải có dạng (tên, khối lượng, giá trị).")
        name = str(name)
        weight = _to_finite_float(raw_weight, f"Khối lượng của '{name}'")
        value = _to_finite_float(raw_value, f"Giá trị của '{name}'")
        if weight <= 0:
            raise ValueError(f"Khối lượng của '{name}' phải lớn hơn 0.")
        if value < 0:
            raise ValueError(f"Giá trị của '{name}' không được âm.")
        result.append((name, weight, value))
    return result


def _to_units(numbers):
    parts = [Decimal(repr(x)).as_tuple() for x in numbers]
    scale = max([0] + [-p.exponent for p in parts])
    units = [
        (-1 if p.sign else 1) * int("".join(map(str, p.digits))) * 10 ** (p.exponent + scale)
        for p in parts
    ]
    return units, scale


def _pick(available, scores, rng):
    w = [scores[j] for j in available]
    if sum(w) <= 0:
        return rng.choice(available)
    return rng.choices(available, weights=w)[0]


def _build_solution(weights, values, scores, capacity, rng):
    remaining = capacity
    available = [i for i in range(len(weights)) if weights[i] <= remaining]
    chosen = []
    total_value = 0.0
    while available:
        i = _pick(available, scores, rng)
        chosen.append(i)
        remaining -= weights[i]
        total_value += values[i]
        available = [j for j in available if j != i and weights[j] <= remaining]
    return chosen, total_value


def _scores(tau, log_eta, alpha, beta):
    logs = [alpha * math.log(t) + beta * le for t, le in zip(tau, log_eta)]
    top = max(logs)
    return [math.exp(x - top) for x in logs]


def solve(items, capacity, params=None):
    start = time.perf_counter()
    items = _normalize_items(items)
    capacity = _to_finite_float(capacity, "capacity")
    if capacity < 0:
        raise ValueError("Sức chứa không được âm.")
    p = _merge_params(params)
    n = len(items)

    if n == 0:
        return {
            "best_solution": [],
            "selected_items": [],
            "total_value": 0.0,
            "total_weight": 0.0,
            "runtime": float(time.perf_counter() - start),
            "history": [],
        }

    rng = random.Random(p["seed"])
    values = [item[2] for item in items]
    units, scale = _to_units([item[1] for item in items] + [capacity])
    weights, capacity_units = units[:-1], units[-1]
    log_eta = [math.log(max(v, 1e-9) / w) for w, v in zip(weights, values)]
    tau = [p["tau0"]] * n
    total_all = sum(values) or 1.0

    best_set, best_value = [], 0.0
    history = []

    for iteration in range(p["n_iterations"]):
        scores = _scores(tau, log_eta, p["alpha"], p["beta"])
        iter_best_set, iter_best_value = [], 0.0
        sum_values = 0.0

        for _ in range(p["n_ants"]):
            chosen, value = _build_solution(weights, values, scores, capacity_units, rng)
            sum_values += value
            if value > iter_best_value:
                iter_best_set, iter_best_value = chosen, value
            if value > best_value:
                best_set, best_value = chosen, value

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
        "total_value": float(sum(x["value"] for x in selected_items)),
        "total_weight": sum(weights[i] for i in best_set) / 10 ** scale,
        "runtime": float(time.perf_counter() - start),
        "history": history,
    }
