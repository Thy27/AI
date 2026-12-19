import csv
import os
import random


DATASET_SIZES = {"nho": 10, "vua": 50, "lon": 200}
DATASET_SEEDS = {"nho": 1, "vua": 2, "lon": 3}


def generate_items(n, min_weight=1, max_weight=30, min_value=10, max_value=100, seed=None):
    rng = random.Random(seed)
    return [
        (f"Món {i + 1}", rng.randint(min_weight, max_weight), rng.randint(min_value, max_value))
        for i in range(n)
    ]


def generate_dataset(n, capacity_ratio=0.4, seed=None, **kwargs):
    items = generate_items(n, seed=seed, **kwargs)
    capacity = max(1, int(sum(w for _, w, _ in items) * capacity_ratio))
    return items, capacity


def make_test_datasets():
    return {
        name: generate_dataset(size, seed=DATASET_SEEDS[name])
        for name, size in DATASET_SIZES.items()
    }


def save_csv(path, items, capacity):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["suc_chua", capacity])
        writer.writerow(["ten", "khoi_luong", "gia_tri"])
        for name, weight, value in items:
            writer.writerow([name, weight, value])


def _to_number(text, decimal_comma=False):
    text = text.strip()
    if decimal_comma:
        text = text.replace(",", ".")
    x = float(text)
    if x != x or x in (float("inf"), float("-inf")):
        raise ValueError(text)
    return int(x) if x.is_integer() else x


def load_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        content = f.read()

    lines = content.splitlines()
    first = next((line for line in lines if line.strip()), "")
    delimiter = ";" if len(next(csv.reader([first], delimiter=";"), [])) >= 2 else ","
    decimal_comma = delimiter == ";"
    items = []
    capacity = None

    for line_no, row in enumerate(csv.reader(lines, delimiter=delimiter), 1):
        row = [c.strip() for c in row]
        if not any(row):
            continue
        key = row[0].lower()
        if key == "suc_chua":
            try:
                capacity = _to_number(row[1], decimal_comma)
            except (ValueError, IndexError):
                raise ValueError(f"Dòng {line_no}: sức chứa phải là số")
            if capacity < 0:
                raise ValueError(f"Dòng {line_no}: sức chứa phải >= 0")
            continue
        if key == "ten":
            continue
        if len(row) < 3:
            raise ValueError(f"Dòng {line_no}: cần đủ 3 cột tên, khối lượng, giá trị")
        try:
            weight = _to_number(row[1], decimal_comma)
            value = _to_number(row[2], decimal_comma)
        except ValueError:
            raise ValueError(f"Dòng {line_no}: khối lượng và giá trị phải là số")
        if weight <= 0 or value < 0:
            raise ValueError(f"Dòng {line_no}: khối lượng phải > 0, giá trị phải >= 0")
        items.append((row[0], weight, value))

    return items, capacity


if __name__ == "__main__":
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
    os.makedirs(folder, exist_ok=True)
    for name, (items, capacity) in make_test_datasets().items():
        path = os.path.join(folder, f"data_{name}.csv")
        save_csv(path, items, capacity)
