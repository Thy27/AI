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
    if not 0 <= mutation_rate <= 1:
        raise ValueError("mutation_rate phải nằm trong [0, 1].")
    result = list(chromosome)
    for i in range(len(result)):
        if rng.random() < mutation_rate:
            result[i] = 1 - result[i]
    return result


_crossover = crossover
_mutate = bit_flip_mutation


if __name__ == "__main__":
    rng = random.Random(42)
    a, b = [1, 1, 1, 1, 1, 1], [0, 0, 0, 0, 0, 0]
    for m in CROSSOVER_METHODS:
        print(f"{m:10s}", *crossover(a, b, m, rng))
    print("mutation  ", bit_flip_mutation(a, 0.3, rng))
