from math import comb

# Cho sẵn: TraceRow.from_dict (harness/contracts.py) kiểm schema, kiểu và token
# của một dòng trace. paired_bootstrap_ci (harness/stats.py) cố định cách lấy mẫu.
from harness.contracts import TraceRow
from harness.stats import paired_bootstrap_ci


class EvidenceError(ValueError):
    pass


def check_integrity(base: list[dict], cand: list[dict], lock: dict) -> None:
    """Nhận hai trace val và khóa tương ứng, trả None khi bằng chứng hợp lệ.

    lock có tasks (map task_id sang sha256, protected, family), lock_hash,
    base_hash, cand_hash, evaluator_hash, budget_hash. Mọi vi phạm sau, và mọi
    dòng làm TraceRow.from_dict ném lỗi, đều gây EvidenceError:

    1. Mỗi nhánh có đúng tập task_id của lock, không thiếu, trùng hoặc thừa.
    2. split là "val", version là "v0" ở base và "v1" ở cand.
    3. config_hash bằng base_hash hoặc cand_hash theo nhánh; task_hash, family,
       protected khớp mục tác vụ; evaluator_hash, budget_hash, lock_hash khớp.
    4. usage.call_ids là list gồm 1 đến 3 phần tử khác nhau.
    5. Cả hai nhánh cùng một bộ (mode, model, seed, run_id).
    6. pair_order: sắp task_id, cặp thứ i (từ 0) dùng hai số 2i và 2i+1. i chẵn
       thì v0 nhận 2i, i lẻ thì v1 nhận 2i. Ví dụ task a: v0=0, v1=1; task b:
       v1=2, v0=3.

    Ví dụ 39 trong 40 task_id là lỗi, CLI ghi ERROR và thoát 2.

    Xem docs/GUIDE.md § CP4, docs/CONTRACTS.md § Bằng chứng gate.
    """
    try:
        tasks = lock["tasks"]
        if not tasks:
            raise EvidenceError("Khóa không có tác vụ val")
        orders = {task_id: i for i, task_id in enumerate(sorted(tasks))}
        runs = set()
        for branch, (version, rows, hash_key) in enumerate(
            (("v0", base, "base_hash"), ("v1", cand, "cand_hash"))
        ):
            seen = set()
            for row in rows:
                trace = TraceRow.from_dict(row)
                task_id = trace.task_id
                if task_id in seen or task_id not in tasks:
                    raise EvidenceError(f"Tác vụ trùng hoặc ngoài khóa: {task_id}")
                seen.add(task_id)
                task = tasks[task_id]
                i = orders[task_id]
                expected = {
                    "split": "val", "version": version, "config_hash": lock[hash_key],
                    "task_hash": task["sha256"], "family": task["family"],
                    "protected": task["protected"], "evaluator_hash": lock["evaluator_hash"],
                    "budget_hash": lock["budget_hash"], "lock_hash": lock["lock_hash"],
                    "pair_order": 2 * i + (branch ^ (i % 2)),
                }
                for field, value in expected.items():
                    if type(row[field]) is not type(value) or row[field] != value:
                        raise EvidenceError(f"{version}/{task_id}: sai {field}")
                calls = trace.usage.get("call_ids")
                if (not isinstance(calls, list) or not 1 <= len(calls) <= 3
                    or any(not isinstance(call, str) or not call for call in calls)
                    or len(set(calls)) != len(calls)):
                    raise EvidenceError(f"{version}/{task_id}: call_ids không hợp lệ")
                runs.add((trace.mode, trace.model, trace.seed, trace.run_id))
            if seen != tasks.keys():
                raise EvidenceError(f"{version}: thiếu tác vụ trong khóa")
        if len(runs) != 1:
            raise EvidenceError("Hai nhánh phải cùng mode, model, seed và run_id")
    except EvidenceError:
        raise
    except (KeyError, TypeError, ValueError) as exc:
        raise EvidenceError(f"Trace hoặc khóa sai hợp đồng: {exc}") from exc


def paired_table(base, cand, protected: set[str]) -> dict:
    """Nhận hai trace đã kiểm và tập ID protected, trả bảng kết quả ghép cặp.

    Khóa kết quả gồm n11, b, c, n00, c_protected và flips. Ghép theo task_id
    dù thứ tự list khác nhau. Không có cặp đổi kết quả thì flips rỗng.
    Ví dụ 2 cặp từ trượt thành đạt và 1 cặp protected từ đạt thành trượt
    cho b=2, c=1, c_protected=1. Bằng chứng lỗi thuộc check_integrity.

    Xem docs/STATS.md § Bảng ghép cặp.
    """
    candidates = {row["task_id"]: row for row in cand}
    counts = dict(n11=0, b=0, c=0, n00=0, c_protected=0, flips=[])
    for row in sorted(base, key=lambda row: row["task_id"]):
        task_id = row["task_id"]
        old, new = row["passed"], candidates[task_id]["passed"]
        cell = {(True, True): "n11", (False, True): "b",
                (True, False): "c", (False, False): "n00"}[old, new]
        counts[cell] += 1
        is_protected = task_id in protected
        if cell == "c" and is_protected:
            counts["c_protected"] += 1
        if old != new:
            counts["flips"].append({"task_id": task_id, "family": row["family"],
                                    "v0": old, "v1": new, "protected": is_protected})
    return counts


def mcnemar_exact(b: int, c: int) -> float:
    """Nhận số nguyên không âm b, c và trả xác suất McNemar exact hai phía.

    Giá trị nằm trong [0, 1]. Không có cặp bất đồng thì p=1. Đầu vào ngoài
    miền gây ValueError. Ví dụ b=10, c=4 cho p xấp xỉ 0,1796.

    Xem docs/STATS.md § McNemar exact.
    """
    if any(type(value) is not int or value < 0 for value in (b, c)):
        raise ValueError("b và c phải là số nguyên không âm")
    total = b + c
    return min(1.0, 2 * sum(comb(total, i) for i in range(min(b, c) + 1)) / (1 << total))


def decide(stats: dict, prereg: dict) -> tuple[str, list[str]]:
    """Nhận thống kê val hợp lệ và ngưỡng khóa, trả quyết định cùng lý do.

    ACCEPT khi thỏa mọi ngưỡng gate, danh sách lý do khi đó rỗng hoặc chứa
    ghi chú. REJECT trả đúng một chuỗi tiếng Việt cho mỗi ngưỡng bị vi phạm,
    chỉ áp alpha nếu require_significance bật. Giá trị bằng
    ngưỡng được chấp nhận. Ví dụ gain=3 với min_net_gain=4 cho REJECT,
    CLI thoát 1. EvidenceError và ERROR thuộc bước kiểm bằng chứng.

    Xem docs/BENCHMARK.md § Ngưỡng, docs/CONTRACTS.md § Bằng chứng gate.
    """
    checks = [
        (stats["b"] - stats["c"] >= prereg["min_net_gain"], "Mức tăng ròng thấp hơn ngưỡng"),
        (stats["c"] <= prereg["max_broken"], "Số tác vụ hồi quy vượt ngưỡng"),
        (stats["c_protected"] <= prereg["max_protected_broken"], "Số hồi quy protected vượt ngưỡng"),
        (stats["token_increase_pct"] <= prereg["max_token_increase_pct"], "Mức tăng token vượt ngưỡng"),
        (stats["critical"] <= prereg["max_critical"], "Số lỗi nghiêm trọng vượt ngưỡng"),
    ]
    if prereg["require_significance"]:
        checks.append((stats["p_value"] <= prereg["alpha"], "Giá trị p vượt ngưỡng alpha"))
    reasons = [reason for passed, reason in checks if not passed]
    return ("REJECT" if reasons else "ACCEPT"), reasons
