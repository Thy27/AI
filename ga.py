"""
ga.py - Genetic Algorithm (GA) for the 0/1 Knapsack Problem.

Cài đặt GA bằng Python thuần, không dùng thư viện GA có sẵn.
Giao diện tích hợp: solve(items, capacity, params=None)
"""

from __future__ import annotations

import math
import random
import time
from typing import Any, Dict, List, Sequence, Tuple, Union

Item = Union[Tuple[str, float, float], Dict[str, Any]]
NormalizedItem = Tuple[str, float, float]


def _to_finite_float(value: Any, field: str) -> float:
    """Chuyển dữ liệu sang float và từ chối NaN/vô cực."""
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} phải là một số hợp lệ.") from exc
    if not math.isfinite(number):
        raise ValueError(f"{field} phải là số hữu hạn.")
    return number


def _read_item(item: Item, index: int) -> NormalizedItem:
    """Chuẩn hóa một vật phẩm thành (name, weight, value)."""
    if isinstance(item, dict):
        if "weight" not in item or "value" not in item:
            raise ValueError(
                f"Vật phẩm thứ {index + 1} phải có khóa 'weight' và 'value'."
            )
        name = str(item.get("name", f"Item {index + 1}"))
        weight = _to_finite_float(item["weight"], f"Khối lượng của '{name}'")
        value = _to_finite_float(item["value"], f"Giá trị của '{name}'")
    else:
        try:
            if len(item) != 3:
                raise ValueError
            name, raw_weight, raw_value = item
        except (TypeError, ValueError) as exc:
            raise ValueError(
                f"Vật phẩm thứ {index + 1} phải có dạng (tên, khối lượng, giá trị)."
            ) from exc
        name = str(name)
        weight = _to_finite_float(raw_weight, f"Khối lượng của '{name}'")
        value = _to_finite_float(raw_value, f"Giá trị của '{name}'")

    if weight < 0:
        raise ValueError(f"Khối lượng của '{name}' không được âm.")
    if value < 0:
        raise ValueError(f"Giá trị của '{name}' không được âm.")
    return name, weight, value


def _normalize_items(items: Sequence[Item]) -> List[NormalizedItem]:
    return [_read_item(item, i) for i, item in enumerate(items)]


def _totals(
    chromosome: Sequence[int],
    items: Sequence[NormalizedItem],
) -> Tuple[float, float]:
    total_weight = sum(bit * item[1] for bit, item in zip(chromosome, items))
    total_value = sum(bit * item[2] for bit, item in zip(chromosome, items))
    return total_weight, total_value


def _fitness(
    chromosome: Sequence[int],
    items: Sequence[NormalizedItem],
    capacity: float,
    penalty: float,
) -> float:
    weight, value = _totals(chromosome, items)
    if weight <= capacity:
        return value
    return value - penalty * (weight - capacity)


def _make_valid(
    chromosome: List[int],
    items: Sequence[NormalizedItem],
    capacity: float,
) -> List[int]:
    """
    Sửa cá thể vượt sức chứa bằng cách bỏ dần vật phẩm có value/weight thấp.
    Vật phẩm khối lượng 0 được giữ lại vì không làm tăng tải trọng.
    Đây là heuristic sửa tính khả thi, không bảo đảm tối ưu toàn cục.
    """
    result = chromosome[:]
    weight, _ = _totals(result, items)
    selected = [i for i, bit in enumerate(result) if bit == 1]
    selected.sort(
        key=lambda i: (
            items[i][2] / items[i][1] if items[i][1] > 0 else float("inf")
        )
    )

    for i in selected:
        if weight <= capacity:
            break
        result[i] = 0
        weight -= items[i][1]
    return result


def _roulette_selection(
    population: List[List[int]],
    fitnesses: List[float],
    rng: random.Random,
) -> List[int]:
    """Chọn theo roulette sau khi dịch fitness để trọng số không âm."""
    min_fit = min(fitnesses)
    shift = -min_fit + 1e-12 if min_fit < 0 else 0.0
    weights = [fit + shift for fit in fitnesses]

    if sum(weights) <= 1e-15:
        return rng.choice(population)[:]
    return rng.choices(population, weights=weights, k=1)[0][:]


def _tournament_selection(
    population: List[List[int]],
    fitnesses: List[float],
    tournament_size: int,
    rng: random.Random,
) -> List[int]:
    size = min(max(1, tournament_size), len(population))
    indices = rng.sample(range(len(population)), size)
    winner = max(indices, key=lambda i: fitnesses[i])
    return population[winner][:]


def _crossover(
    parent1: List[int],
    parent2: List[int],
    method: str,
    rng: random.Random,
) -> Tuple[List[int], List[int]]:
    n = len(parent1)
    if n < 2:
        return parent1[:], parent2[:]

    if method == "one_point":
        point = rng.randint(1, n - 1)
        child1 = parent1[:point] + parent2[point:]
        child2 = parent2[:point] + parent1[point:]
    elif method == "two_point":
        if n < 3:
            return _crossover(parent1, parent2, "one_point", rng)
        p1, p2 = sorted(rng.sample(range(1, n), 2))
        child1 = parent1[:p1] + parent2[p1:p2] + parent1[p2:]
        child2 = parent2[:p1] + parent1[p1:p2] + parent2[p2:]
    elif method == "uniform":
        child1, child2 = [], []
        for gene1, gene2 in zip(parent1, parent2):
            if rng.random() < 0.5:
                child1.append(gene1)
                child2.append(gene2)
            else:
                child1.append(gene2)
                child2.append(gene1)
    else:
        raise ValueError(
            "crossover phải là 'one_point', 'two_point' hoặc 'uniform'."
        )
    return child1, child2


def _mutate(
    chromosome: List[int],
    mutation_rate: float,
    rng: random.Random,
) -> List[int]:
    """Đột biến bit-flip: mỗi gene có xác suất mutation_rate bị đảo bit."""
    result = chromosome[:]
    for i in range(len(result)):
        if rng.random() < mutation_rate:
            result[i] = 1 - result[i]
    return result


def _validate_params(params: Dict[str, Any]) -> Dict[str, Any]:
    p = {
        "population_size": int(params.get("population_size", 50)),
        "generations": int(params.get("generations", 100)),
        "crossover_rate": _to_finite_float(params.get("crossover_rate", 0.8), "crossover_rate"),
        "mutation_rate": _to_finite_float(params.get("mutation_rate", 0.02), "mutation_rate"),
        "selection": str(params.get("selection", "tournament")).lower(),
        "tournament_size": int(params.get("tournament_size", 3)),
        "crossover": str(params.get("crossover", "one_point")).lower(),
        "elitism": bool(params.get("elitism", True)),
        "elite_size": int(params.get("elite_size", 1)),
        "penalty": _to_finite_float(params.get("penalty", 2.0), "penalty"),
        "seed": params.get("seed", None),
    }

    if p["population_size"] < 2:
        raise ValueError("population_size phải từ 2 trở lên.")
    if p["generations"] < 1:
        raise ValueError("generations phải từ 1 trở lên.")
    if not 0 <= p["crossover_rate"] <= 1:
        raise ValueError("crossover_rate phải nằm trong [0, 1].")
    if not 0 <= p["mutation_rate"] <= 1:
        raise ValueError("mutation_rate phải nằm trong [0, 1].")
    if p["tournament_size"] < 1:
        raise ValueError("tournament_size phải từ 1 trở lên.")
    if p["elite_size"] < 1:
        raise ValueError("elite_size phải từ 1 trở lên.")
    if p["penalty"] < 0:
        raise ValueError("penalty không được âm.")
    if p["selection"] not in ("roulette", "tournament"):
        raise ValueError("selection phải là 'roulette' hoặc 'tournament'.")
    if p["crossover"] not in ("one_point", "two_point", "uniform"):
        raise ValueError(
            "crossover phải là 'one_point', 'two_point' hoặc 'uniform'."
        )
    return p


def solve(
    items: Sequence[Item],
    capacity: float,
    params: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    """
    Giải Knapsack 0/1 bằng GA.

    history có đúng 'generations' phần tử. Mỗi phần tử mô tả quần thể
    đã được đánh giá ở thế hệ tương ứng; best_valid_value là giá trị
    nghiệm hợp lệ tốt nhất tích lũy đến thế hệ đó.
    """
    start_time = time.perf_counter()
    normalized_items = _normalize_items(items)
    capacity = _to_finite_float(capacity, "capacity")
    if capacity < 0:
        raise ValueError("Sức chứa không được âm.")

    p = _validate_params(dict(params or {}))
    n = len(normalized_items)

    if n == 0:
        return {
            "best_solution": [],
            "selected_items": [],
            "total_value": 0.0,
            "total_weight": 0.0,
            "runtime": float(time.perf_counter() - start_time),
            "history": [],
        }

    rng = random.Random(p["seed"])

    def random_chromosome() -> List[int]:
        chromosome = [rng.randint(0, 1) for _ in range(n)]
        return _make_valid(chromosome, normalized_items, capacity)

    population = [random_chromosome() for _ in range(p["population_size"])]
    population[0] = [0] * n  # Luôn có ít nhất một nghiệm hợp lệ.

    history: List[Dict[str, float]] = []
    best_valid = [0] * n
    best_valid_value = 0.0

    # Mỗi vòng đánh giá đúng một thế hệ. Không sinh thế hệ thừa sau vòng cuối.
    for generation in range(p["generations"]):
        fitnesses = [
            _fitness(ch, normalized_items, capacity, p["penalty"])
            for ch in population
        ]

        # Cập nhật nghiệm hợp lệ tốt nhất tích lũy.
        for chromosome in population:
            weight, value = _totals(chromosome, normalized_items)
            if weight <= capacity and value > best_valid_value:
                best_valid = chromosome[:]
                best_valid_value = value

        history.append({
            "generation": generation + 1,
            "best_fitness": float(max(fitnesses)),
            "average_fitness": float(sum(fitnesses) / len(fitnesses)),
            "best_valid_value": float(best_valid_value),
        })

        # Đã đánh giá đủ số thế hệ yêu cầu; không tạo quần thể không được ghi history.
        if generation == p["generations"] - 1:
            break

        next_population: List[List[int]] = []
        if p["elitism"]:
            count = min(p["elite_size"], p["population_size"])
            elite_indices = sorted(
                range(len(population)),
                key=lambda i: fitnesses[i],
                reverse=True,
            )[:count]
            next_population.extend(population[i][:] for i in elite_indices)

        while len(next_population) < p["population_size"]:
            if p["selection"] == "roulette":
                parent1 = _roulette_selection(population, fitnesses, rng)
                parent2 = _roulette_selection(population, fitnesses, rng)
            else:
                parent1 = _tournament_selection(
                    population, fitnesses, p["tournament_size"], rng
                )
                parent2 = _tournament_selection(
                    population, fitnesses, p["tournament_size"], rng
                )

            if rng.random() < p["crossover_rate"]:
                child1, child2 = _crossover(
                    parent1, parent2, p["crossover"], rng
                )
            else:
                child1, child2 = parent1[:], parent2[:]

            child1 = _make_valid(
                _mutate(child1, p["mutation_rate"], rng),
                normalized_items,
                capacity,
            )
            child2 = _make_valid(
                _mutate(child2, p["mutation_rate"], rng),
                normalized_items,
                capacity,
            )

            next_population.append(child1)
            if len(next_population) < p["population_size"]:
                next_population.append(child2)

        population = next_population

    total_weight, total_value = _totals(best_valid, normalized_items)
    selected_items = [
        {
            "index": i,
            "name": normalized_items[i][0],
            "weight": normalized_items[i][1],
            "value": normalized_items[i][2],
        }
        for i, bit in enumerate(best_valid)
        if bit == 1
    ]

    return {
        "best_solution": best_valid,
        "selected_items": selected_items,
        "total_value": float(total_value),
        "total_weight": float(total_weight),
        "runtime": float(time.perf_counter() - start_time),
        "history": history,
    }


if __name__ == "__main__":
    sample_items = [
        ("Laptop", 3, 8),
        ("Book", 1, 3),
        ("Camera", 2, 6),
        ("Headphones", 1, 4),
        ("Bottle", 2, 2),
        ("Tablet", 2, 5),
        ("Jacket", 3, 4),
        ("Power bank", 1, 3),
        ("Shoes", 2, 5),
        ("Watch", 1, 2),
    ]
    result = solve(
        sample_items,
        7,
        {
            "population_size": 60,
            "generations": 100,
            "selection": "tournament",
            "tournament_size": 3,
            "crossover": "two_point",
            "crossover_rate": 0.8,
            "mutation_rate": 0.02,
            "elitism": True,
            "elite_size": 1,
            "seed": 42,
        },
    )

    print("Nghiệm nhị phân:", result["best_solution"])
    print("Món được chọn:")
    for item in result["selected_items"]:
        print(
            f' - {item["name"]}: {item["weight"]} kg, '
            f'giá trị {item["value"]}'
        )
    print("Tổng khối lượng:", result["total_weight"])
    print("Tổng giá trị:", result["total_value"])
    print(f'Thời gian chạy: {result["runtime"]:.6f} giây')
