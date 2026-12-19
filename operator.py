"""
ga_operators.py - Các toán tử di truyền (crossover, mutation) cho GA Knapsack 0/1.

Quy ước dữ liệu (đồng bộ với ga.py và module ACO/so sánh):
  - Nhiễm sắc thể: List[int], mỗi gene là 0 hoặc 1; gene i ứng với vật phẩm thứ i.
  - Bộ sinh số ngẫu nhiên: random.Random do ga.solve() tạo từ params["seed"]
    và truyền vào, nhờ đó cùng seed => cùng kết quả.
  - Tên phương pháp crossover: "one_point", "two_point", "uniform"
    (trùng với params["crossover"] của ga.py).
  - Các hàm KHÔNG sửa nhiễm sắc thể đầu vào, luôn trả về danh sách mới.
  - Thứ tự gọi rng giữ nguyên như bản cài đặt trong ga.py, nên thay thế
    trực tiếp mà không đổi kết quả khi dùng cùng seed.
"""

from __future__ import annotations

import random
from typing import Callable, Dict, List, Sequence, Tuple

Chromosome = List[int]
CrossoverFn = Callable[[Sequence[int], Sequence[int], random.Random],
                       Tuple[Chromosome, Chromosome]]

CROSSOVER_METHODS = ("one_point", "two_point", "uniform")


def _check_parents(parent1: Sequence[int], parent2: Sequence[int]) -> int:
    if len(parent1) != len(parent2):
        raise ValueError("Hai cha mẹ phải có cùng độ dài nhiễm sắc thể.")
    return len(parent1)


def one_point_crossover(
    parent1: Sequence[int],
    parent2: Sequence[int],
    rng: random.Random,
) -> Tuple[Chromosome, Chromosome]:
    """Lai 1 điểm: chọn điểm cắt trong [1, n-1], hoán đổi phần đuôi."""
    n = _check_parents(parent1, parent2)
    if n < 2:
        return list(parent1), list(parent2)
    point = rng.randint(1, n - 1)
    child1 = list(parent1[:point]) + list(parent2[point:])
    child2 = list(parent2[:point]) + list(parent1[point:])
    return child1, child2


def two_point_crossover(
    parent1: Sequence[int],
    parent2: Sequence[int],
    rng: random.Random,
) -> Tuple[Chromosome, Chromosome]:
    """Lai 2 điểm: hoán đổi đoạn giữa [p1, p2). Nếu n < 3 thì lai 1 điểm."""
    n = _check_parents(parent1, parent2)
    if n < 3:
        return one_point_crossover(parent1, parent2, rng)
    p1, p2 = sorted(rng.sample(range(1, n), 2))
    child1 = list(parent1[:p1]) + list(parent2[p1:p2]) + list(parent1[p2:])
    child2 = list(parent2[:p1]) + list(parent1[p1:p2]) + list(parent2[p2:])
    return child1, child2


def uniform_crossover(
    parent1: Sequence[int],
    parent2: Sequence[int],
    rng: random.Random,
) -> Tuple[Chromosome, Chromosome]:
    """Lai đều: mỗi gene giữ nguyên hoặc hoán đổi với xác suất 0.5."""
    n = _check_parents(parent1, parent2)
    if n < 2:
        return list(parent1), list(parent2)
    child1: Chromosome = []
    child2: Chromosome = []
    for gene1, gene2 in zip(parent1, parent2):
        if rng.random() < 0.5:
            child1.append(gene1)
            child2.append(gene2)
        else:
            child1.append(gene2)
            child2.append(gene1)
    return child1, child2


_CROSSOVER_TABLE: Dict[str, CrossoverFn] = {
    "one_point": one_point_crossover,
    "two_point": two_point_crossover,
    "uniform": uniform_crossover,
}


def crossover(
    parent1: Sequence[int],
    parent2: Sequence[int],
    method: str,
    rng: random.Random,
) -> Tuple[Chromosome, Chromosome]:
    """Hàm điều phối: chọn toán tử lai theo tên (cùng chữ ký với ga._crossover)."""
    try:
        fn = _CROSSOVER_TABLE[method]
    except KeyError:
        raise ValueError(
            "crossover phải là 'one_point', 'two_point' hoặc 'uniform'."
        ) from None
    return fn(parent1, parent2, rng)


def bit_flip_mutation(
    chromosome: Sequence[int],
    mutation_rate: float,
    rng: random.Random,
) -> Chromosome:
    """Đột biến lật bit: mỗi gene bị đảo (0<->1) với xác suất mutation_rate."""
    if not 0 <= mutation_rate <= 1:
        raise ValueError("mutation_rate phải nằm trong [0, 1].")
    result = list(chromosome)
    for i in range(len(result)):
        if rng.random() < mutation_rate:
            result[i] = 1 - result[i]
    return result


# Bí danh để thay thế trực tiếp các hàm cũ trong ga.py.
_crossover = crossover
_mutate = bit_flip_mutation


if __name__ == "__main__":
    rng = random.Random(42)
    a, b = [1, 1, 1, 1, 1, 1], [0, 0, 0, 0, 0, 0]
    for m in CROSSOVER_METHODS:
        print(f"{m:10s}", *crossover(a, b, m, rng))
    print("mutation  ", bit_flip_mutation(a, 0.3, rng))

