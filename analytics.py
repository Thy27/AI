


from __future__ import annotations

import csv
import hashlib
import json
import math
import statistics
import time
from datetime import datetime
from pathlib import Path

HISTORY_FILE = Path(__file__).resolve().parent / 'history' / 'lich_su_chay.jsonl'


def reference_dp(items, capacity, max_cells=2_000_000, max_capacity=30_000):

    if not math.isfinite(float(capacity)) or capacity < 0:
        return {'status': 'skipped', 'reason': 'Suc chua khong hop le.'}
    number = round(float(capacity))
    if not math.isclose(capacity, number, abs_tol=1e-9):
        return {'status': 'skipped', 'reason': 'DP yeu cau suc chua nguyen; khong lam tron tu dong.'}
    weights = []
    for i, (_, weight, value) in enumerate(items):
        if not all(math.isfinite(float(x)) for x in (weight, value)) or weight <= 0 or value < 0:
            return {'status': 'skipped', 'reason': f'Vat pham {i + 1} co khoi luong / gia tri khong hop le.'}
        int_weight = round(weight)
        if not math.isclose(weight, int_weight, abs_tol=1e-9):
            return {'status': 'skipped', 'reason': 'DP yeu cau khoi luong nguyen; khong lam tron tu dong.'}
        weights.append(int(int_weight))
    cap = int(number)
    if cap > max_capacity or len(items) * (cap + 1) > max_cells:
        return {'status': 'skipped', 'reason': 'Vuot gioi han tai nguyen DP (n × W hoac W qua lon).'}
    tic = time.perf_counter()
    dp = [0.0] * (cap + 1)
    for (_, _, value), weight in zip(items, weights):
        if weight > cap:
            continue
        for c in range(cap, weight - 1, -1):
            candidate = dp[c - weight] + value
            if candidate > dp[c]:
                dp[c] = candidate
    return {'status': 'ok', 'value': dp[cap], 'runtime': time.perf_counter() - tic}


def quality_percent(value, optimum):
    if optimum is None:
        return None
    if optimum == 0:
        return 100.0 if value == 0 else 0.0
    return max(0.0, min(100.0, 100.0 * value / optimum))


def summarize_runs(rows, optimum=None):

    values = [float(r['total_value']) for r in rows]
    runtimes = [float(r['runtime']) for r in rows]
    if not values:
        return None
    out = {
        'count': len(values),
        'mean_value': statistics.fmean(values),
        'min_value': min(values),
        'max_value': max(values),
        'std_value': statistics.pstdev(values),
        'mean_runtime': statistics.fmean(runtimes),
        'min_runtime': min(runtimes),
        'max_runtime': max(runtimes),
    }
    if optimum is not None:
        out['mean_quality'] = quality_percent(out['mean_value'], optimum)
        out['optimal_hits'] = sum(math.isclose(v, optimum, rel_tol=0, abs_tol=1e-8) for v in values)
    return out


def dataset_key(items, capacity):
    payload = json.dumps({'items': items, 'capacity': capacity}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()[:12]


def make_record(algorithm, result, items, capacity, seed, params, kind, dp_value=None):
    return {
        'timestamp': datetime.now().astimezone().isoformat(timespec='seconds'),
        'kind': kind,
        'algorithm': algorithm,
        'dataset_key': dataset_key(items, capacity),
        'item_count': len(items),
        'capacity': capacity,
        'seed': seed,
        'total_value': result['total_value'],
        'total_weight': result['total_weight'],
        'selected_count': sum(result['best_solution']),
        'runtime': result['runtime'],
        'optimum_dp': dp_value,
        'quality_percent': quality_percent(result['total_value'], dp_value),
        'parameters': params,
    }


def append_history(records, path=HISTORY_FILE):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a', encoding='utf-8') as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False, allow_nan=False) + '\n')


def read_history(path=HISTORY_FILE):
    path = Path(path)
    if not path.is_file():
        return []
    records = []
    with path.open(encoding='utf-8') as stream:
        for raw in stream:
            if raw.strip():
                try:
                    records.append(json.loads(raw))
                except (ValueError, TypeError):
                    continue
    return records


def write_history_csv(path, records):
    keys = ['timestamp', 'kind', 'algorithm', 'dataset_key', 'item_count', 'capacity',
            'seed', 'total_value', 'total_weight', 'selected_count', 'runtime',
            'optimum_dp', 'quality_percent', 'parameters']
    with open(path, 'w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=keys, extrasaction='ignore')
        writer.writeheader()
        for item in records:
            row = dict(item)
            row['parameters'] = json.dumps(row.get('parameters', {}), ensure_ascii=False)
            writer.writerow(row)
